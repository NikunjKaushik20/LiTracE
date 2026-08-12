"""Paper mode: final consistency pass + assembly into a real paper document.

Anti-hallucination check: every claim ABOUT PRIOR WORK in the draft should
trace back to a retrieved finding. This only checks `related_work` — the
`proposed_approach`/`discussion` sections describe the paper's own new
method (from method_designer), which by definition won't appear in the
findings list. Checking those against findings produced a flood of false
"hallucination" flags on the paper's own contribution, which is exactly the
wrong thing to flag. This flags likely-ungrounded sentences about EXISTING
literature rather than silently rewriting the paper — a human (or the demo
presenter) should see the flags, not have them auto-erased.
"""
from pydantic import BaseModel

from core.llm_client import structured_completion
from core.schemas import BibliographyEntry, EvaluationDesign, Finding, PaperSections, PreliminaryExperiment


class _TraceabilityCheck(BaseModel):
    ungrounded_claims: list[str]
    assessment: str


def check_traceability(sections: PaperSections, findings: list[Finding]) -> _TraceabilityCheck:
    findings_block = "\n".join(f"- {f.statement}" for f in findings[:40]) or "(none)"

    return structured_completion(
        system=(
            "You fact-check a paper's Related Work section against a list of grounded "
            "findings. List any specific factual claims (statistics, named results, "
            "attributed statements) about EXISTING literature that are NOT supported by "
            "the findings list — these are candidate hallucinations. General framing/"
            "transition sentences don't count."
        ),
        user=f"Grounded findings:\n{findings_block}\n\nRelated Work section to check:\n{sections.related_work}",
        response_model=_TraceabilityCheck,
        temperature=0.0,
    )


def _render_evaluation_section(evaluation: EvaluationDesign, section_num: int) -> list[str]:
    """Rendered directly from structured fields, never via the LLM — an
    ablation/baseline plan is a protocol, not a claim, and must never read
    like a reported result."""
    lines = [
        f"## {section_num}. Evaluation Plan",
        "*This section specifies the intended evaluation design. No experiments "
        "have been executed as part of this automated run — no results are "
        "reported here.*",
        "",
        "**Baselines:** " + ("; ".join(evaluation.baselines) or "(none specified)"),
        "",
        "**Metrics:** " + ("; ".join(evaluation.metrics) or "(none specified)"),
        "",
        f"**Experimental setup:** {evaluation.experimental_setup}",
        "",
        f"**Validation approach:** {evaluation.validation_approach}",
        "",
    ]
    if evaluation.ablation_needed:
        lines.append(f"**Ablation study (warranted):** {evaluation.ablation_rationale}")
        lines.extend(f"- {step}" for step in evaluation.ablation_plan)
    else:
        lines.append(f"**Ablation study (not warranted for this method):** {evaluation.ablation_rationale}")
    lines.append("")
    return lines


def _render_experiment_section(experiment: PreliminaryExperiment, section_num: int) -> list[str]:
    """Only called when experiment.runnable — a method that can't be honestly
    prototyped (wet-lab, hardware, field data) produces no section here at
    all, rather than a fabricated placeholder."""
    lines = [f"## {section_num}. Preliminary Experiment (synthetic, illustrative)"]
    if experiment.metrics and experiment.figure_filename:
        lines += [
            "*This is a small, synthetic-data sanity check of the proposed method's core "
            "mechanism against a simple baseline — genuinely executed, but NOT the full "
            "evaluation described above, and not a validated result on real data.*",
            "",
            f"**Baseline:** {experiment.baseline_name or '(unspecified)'}",
            "",
            "**Metrics:**",
        ]
        lines += [f"- {k}: {v}" for k, v in experiment.metrics.items()]
        lines += ["", f"![Preliminary experiment figure]({experiment.figure_filename})", ""]
    else:
        lines += [
            "*A preliminary synthetic-data prototype was attempted but did not complete "
            f"successfully ({experiment.error or 'unknown error'}); no results are reported here.*",
            "",
        ]
    return lines


def assemble_paper(
    title: str,
    sections: PaperSections,
    bibliography: list[BibliographyEntry],
    traceability: _TraceabilityCheck,
    evaluation: EvaluationDesign | None = None,
    experiment: PreliminaryExperiment | None = None,
) -> str:
    parts = [
        f"# Research Proposal: {title}",
        "",
        "> **Status: pre-empirical research proposal.** No experiments have been "
        "executed and no results are reported anywhere in this document — Section 3 "
        "onward describe a proposed method and a planned evaluation, not validated "
        "findings. Citations were retrieved from Semantic Scholar/arXiv APIs; their "
        "*characterization* in Related Work is LLM-generated from abstracts and has "
        "not been independently verified — check any citation before relying on it.",
        "",
        "## Abstract",
        sections.abstract,
        "",
        "## 1. Introduction",
        sections.introduction,
        "",
        "## 2. Related Work",
        sections.related_work,
        "",
        "## 3. Proposed Approach",
        sections.proposed_approach,
        "",
    ]
    next_num = 4
    if evaluation is not None:
        parts.extend(_render_evaluation_section(evaluation, next_num))
        next_num += 1
    if experiment is not None and experiment.runnable:
        parts.extend(_render_experiment_section(experiment, next_num))
        next_num += 1

    parts.extend([
        f"## {next_num}. Discussion",
        sections.discussion,
        "",
        f"## {next_num + 1}. Conclusion",
        sections.conclusion,
        "",
        "## References",
    ])
    parts.extend(f"- {entry.inline_citation}" for entry in bibliography)

    if traceability.ungrounded_claims:
        parts.append("\n---\n**Editor's note (unresolved traceability flags):**")
        parts.extend(f"- {c}" for c in traceability.ungrounded_claims)

    return "\n".join(parts)
