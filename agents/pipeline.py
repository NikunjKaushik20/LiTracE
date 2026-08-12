"""Orchestrates the full pipeline: direction -> research -> (paper | study) output.

`on_event`, if given, is called with a structured event dict at each stage
boundary — this is what the API's SSE endpoint hooks into for live progress
(see api/app.py). The CLI (main.py) doesn't pass one, so it keeps working
via the `print()` calls exactly as before; this is additive, not a
replacement, so nothing about the existing CLI behavior changes.
"""
from typing import Callable, Optional

from core.concurrency import parallel_map
from core.config import settings
from core.schemas import PipelineRun, ResearchDirection

from . import citation_formatter, confidence, consensus_shift, contradiction, editor
from . import evaluation_design, experiment_runner, extraction, latex_export
from . import method_designer, report_compiler, search, specialist, writer

EventFn = Optional[Callable[[dict], None]]


def _emit(on_event: EventFn, stage: str, status: str, message: str, data: dict | None = None) -> None:
    print(f"[pipeline] {message}")
    if on_event:
        on_event({"stage": stage, "status": status, "message": message, "data": data or {}})


def _safe_topic(topic: str) -> str:
    return "".join(c if c.isalnum() or c in " -_" else "" for c in topic).strip().replace(" ", "_")[:60] or "output"


def run_research_core(topic: str, direction: ResearchDirection, on_event: EventFn = None) -> PipelineRun:
    """Stage 1, shared by both modes: retrieve, extract, score, cross-check."""
    _emit(on_event, "search", "started", f"searching literature for: {direction.title}")
    papers = search.search_literature(direction)
    _emit(on_event, "search", "completed", f"retrieved {len(papers)} papers", {"count": len(papers)})

    _emit(on_event, "extraction", "started", "extracting findings...")
    findings, paper_notes = extraction.extract_all(papers)
    _emit(on_event, "extraction", "completed", f"extracted {len(findings)} findings", {"count": len(findings)})

    _emit(on_event, "confidence", "started", "scoring confidence...")
    confidence_scores = confidence.score_findings(findings)
    _emit(on_event, "confidence", "completed", f"scored {len(confidence_scores)} findings", {"count": len(confidence_scores)})

    _emit(on_event, "contradiction", "started", "checking for cross-paper contradictions...")
    contradictions = contradiction.detect_contradictions(findings)
    _emit(
        on_event, "contradiction", "completed",
        f"found {len(contradictions)} contradiction(s)", {"count": len(contradictions)},
    )

    _emit(on_event, "consensus_shift", "started", "checking consensus shifts...")
    shifts = [
        s for s in parallel_map(consensus_shift.detect_consensus_shift, confidence_scores, max_workers=6)
        if s is not None
    ]
    shift_count = sum(1 for s in shifts if s.shift_detected)
    _emit(on_event, "consensus_shift", "completed", f"{shift_count} consensus shift(s) detected", {"count": shift_count})

    bibliography = citation_formatter.build_bibliography(papers)

    return PipelineRun(
        topic=topic,
        direction=direction,
        mode="study",
        papers=papers,
        findings=findings,
        paper_notes=paper_notes,
        confidence_scores=confidence_scores,
        contradictions=contradictions,
        consensus_shifts=shifts,
        bibliography=bibliography,
    )


def run_study_mode(topic: str, direction: ResearchDirection, on_event: EventFn = None) -> PipelineRun:
    run = run_research_core(topic, direction, on_event)
    _emit(on_event, "report", "started", "compiling report...")
    run.report_markdown = report_compiler.compile_report(run)
    _emit(on_event, "report", "completed", "report ready")
    return run


def run_paper_mode(topic: str, direction: ResearchDirection, on_event: EventFn = None) -> PipelineRun:
    run = run_research_core(topic, direction, on_event)
    run.mode = "paper"

    _emit(on_event, "method_design", "started", "designing methodology...")
    method = method_designer.design_method(direction, run.findings)
    _emit(on_event, "method_design", "completed", f"proposed: {method.approach_name}", {"approach_name": method.approach_name})

    _emit(on_event, "evaluation_design", "started", "designing evaluation protocol...")
    specialists = specialist.get_specialists(topic)
    evaluation = evaluation_design.design_evaluation(direction, method, specialists)
    _emit(
        on_event, "evaluation_design", "completed",
        f"ablation study {'planned' if evaluation.ablation_needed else 'not needed for this method'}",
        {"ablation_needed": evaluation.ablation_needed},
    )
    run.evaluation_design = evaluation

    tex_dir = settings.output_path / f"{_safe_topic(topic)}_latex"

    _emit(on_event, "experiment", "started", "checking whether a preliminary prototype can be run...")
    experiment = experiment_runner.run_preliminary_experiment(direction, method, tex_dir)
    run.preliminary_experiment = experiment
    if experiment.metrics:
        _emit(
            on_event, "experiment", "completed",
            "preliminary synthetic-data prototype executed", {"metrics": experiment.metrics},
        )
    elif experiment.runnable:
        _emit(on_event, "experiment", "completed", f"prototype attempted but did not produce usable results: {experiment.error}")
    else:
        _emit(on_event, "experiment", "completed", f"no synthetic prototype attempted: {experiment.rationale}")

    _emit(on_event, "writing", "started", "drafting paper sections...")
    sections = writer.draft_paper(topic, direction, run.papers, run.findings, run.contradictions, method, run.paper_notes)
    _emit(on_event, "writing", "completed", "draft complete")

    _emit(on_event, "editing", "started", "running anti-hallucination / traceability check...")
    traceability = editor.check_traceability(sections, run.findings)
    _emit(on_event, "editing", "completed", "traceability check complete", {"flags": len(traceability.ungrounded_claims)})

    run.paper_sections = sections
    run.report_markdown = editor.assemble_paper(
        title=f"{direction.title}: {topic}",
        sections=sections,
        bibliography=run.bibliography,
        traceability=traceability,
        evaluation=evaluation,
        experiment=experiment,
    )
    _emit(on_event, "report", "completed", "paper ready")

    _emit(on_event, "latex_export", "started", "rendering LaTeX/IEEEtran paper with figures...")
    try:
        tex_path, pdf_path = latex_export.export_latex(run, tex_dir)
        run.latex_tex_path = str(tex_path)
        run.latex_pdf_path = str(pdf_path) if pdf_path else None
        _emit(
            on_event, "latex_export", "completed",
            f"LaTeX exported ({'PDF compiled' if pdf_path else 'pdflatex unavailable — .tex only'})",
            {"tex_path": str(tex_path), "pdf_path": str(pdf_path) if pdf_path else None},
        )
    except Exception as e:
        # The markdown report above is already a complete, successful run —
        # a LaTeX/pdflatex hiccup shouldn't take that down with it.
        _emit(on_event, "latex_export", "error", f"LaTeX export failed: {e}")

    return run


def save_run(run: PipelineRun) -> str:
    filename = f"{_safe_topic(run.topic)}_{run.mode}.md"
    path = settings.output_path / filename
    path.write_text(run.report_markdown or "(no output generated)", encoding="utf-8")
    return str(path)
