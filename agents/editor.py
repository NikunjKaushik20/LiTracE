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
from core.schemas import BibliographyEntry, Finding, PaperSections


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


def assemble_paper(
    title: str,
    sections: PaperSections,
    bibliography: list[BibliographyEntry],
    traceability: _TraceabilityCheck,
) -> str:
    parts = [
        f"# {title}",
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
        "## 4. Discussion",
        sections.discussion,
        "",
        "## 5. Conclusion",
        sections.conclusion,
        "",
        "## References",
    ]
    parts.extend(f"- {entry.inline_citation}" for entry in bibliography)

    if traceability.ungrounded_claims:
        parts.append("\n---\n**Editor's note (unresolved traceability flags):**")
        parts.extend(f"- {c}" for c in traceability.ungrounded_claims)

    return "\n".join(parts)
