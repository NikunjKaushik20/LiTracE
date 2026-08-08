"""Paper mode: propose a concrete methodology/approach for the chosen direction.

This is the paper's actual contribution — not a summary of what others did,
but a proposed approach informed by the gaps/strengths visible in the
retrieved literature.
"""
from core.llm_client import structured_completion
from core.schemas import Finding, ProposedMethod, ResearchDirection


def design_method(direction: ResearchDirection, findings: list[Finding]) -> ProposedMethod:
    findings_summary = "\n".join(f"- {f.statement}" for f in findings[:30]) or "(no findings retrieved)"

    return structured_completion(
        system=(
            "You propose a concrete methodology/approach for a research paper on the "
            "given direction, informed by the existing findings listed. The approach "
            "should be specific enough to describe in a paper's 'Proposed Approach' "
            "section — not a vague restatement of the direction. Ground the rationale "
            "in a real gap or limitation visible in the listed findings."
        ),
        user=(
            f"Direction: {direction.title}\n{direction.description}\n\n"
            f"Weaknesses to address: {'; '.join(direction.weaknesses)}\n\n"
            f"Existing findings in the literature:\n{findings_summary}\n\n"
            "Propose a concrete methodology/approach."
        ),
        response_model=ProposedMethod,
        temperature=0.4,
    )
