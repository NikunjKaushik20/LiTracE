"""Orchestrates the full pipeline: direction -> research -> (paper | study) output."""
from core.concurrency import parallel_map
from core.config import settings
from core.schemas import PipelineRun, ResearchDirection

from . import citation_formatter, confidence, consensus_shift, contradiction, editor
from . import extraction, method_designer, report_compiler, search, writer


def run_research_core(topic: str, direction: ResearchDirection) -> PipelineRun:
    """Stage 1, shared by both modes: retrieve, extract, score, cross-check."""
    print(f"[pipeline] searching literature for: {direction.title}")
    papers = search.search_literature(direction)
    print(f"[pipeline] retrieved {len(papers)} papers, extracting findings...")

    findings, paper_notes = extraction.extract_all(papers)
    print(f"[pipeline] extracted {len(findings)} findings, scoring confidence...")

    confidence_scores = confidence.score_findings(findings)
    print("[pipeline] checking for cross-paper contradictions...")

    contradictions = contradiction.detect_contradictions(findings)
    print(f"[pipeline] found {len(contradictions)} contradiction(s), checking consensus shifts...")

    shifts = [
        s for s in parallel_map(consensus_shift.detect_consensus_shift, confidence_scores, max_workers=6)
        if s is not None
    ]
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


def run_study_mode(topic: str, direction: ResearchDirection) -> PipelineRun:
    run = run_research_core(topic, direction)
    run.report_markdown = report_compiler.compile_report(run)
    return run


def run_paper_mode(topic: str, direction: ResearchDirection) -> PipelineRun:
    run = run_research_core(topic, direction)
    run.mode = "paper"

    print("[pipeline] designing methodology...")
    method = method_designer.design_method(direction, run.findings)
    print("[pipeline] drafting paper sections...")
    sections = writer.draft_paper(topic, direction, run.papers, run.findings, run.contradictions, method, run.paper_notes)
    print("[pipeline] running anti-hallucination / traceability check...")
    traceability = editor.check_traceability(sections, run.findings)

    run.paper_sections = sections
    run.report_markdown = editor.assemble_paper(
        title=f"{direction.title}: {topic}",
        sections=sections,
        bibliography=run.bibliography,
        traceability=traceability,
    )
    return run


def save_run(run: PipelineRun) -> str:
    safe_topic = "".join(c if c.isalnum() or c in " -_" else "" for c in run.topic).strip().replace(" ", "_")[:60]
    filename = f"{safe_topic or 'output'}_{run.mode}.md"
    path = settings.output_path / filename
    path.write_text(run.report_markdown or "(no output generated)", encoding="utf-8")
    return str(path)
