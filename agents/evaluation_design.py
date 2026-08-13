"""Paper mode: propose an honest evaluation protocol for the proposed method.

Mirrors how a real researcher actually works after settling on an approach:
decide which baselines to compare against, which metrics/validation
convention the field uses, and whether an ablation study is warranted for
THIS method specifically — not every paper needs one, and defaulting to
"yes" is padding, not rigor. This step only proposes a protocol; it never
fabricates results, since none have been run. editor.assemble_paper renders
this directly from the structured fields (not LLM prose) as a "Proposed
Evaluation Protocol (not executed)" section, so it can never be mistaken for
real findings.
"""
from core.llm_client import structured_completion
from core.schemas import EvaluationDesign, ProposedMethod, ResearchDirection, SpecialistPersona


def design_evaluation(
    direction: ResearchDirection,
    method: ProposedMethod,
    specialists: list[SpecialistPersona] | None = None,
) -> EvaluationDesign:
    conventions = "; ".join(s.evaluation_conventions for s in (specialists or []) if s.evaluation_conventions)
    conventions_block = f"Field validation conventions: {conventions}" if conventions else ""

    return structured_completion(
        system=(
            "You design a rigorous, honest evaluation protocol for a proposed research "
            "method — baselines to compare against, metrics, experimental setup, and a "
            "validation approach appropriate to the field's own conventions.\n\n"
            "Critically: decide whether an ablation study is actually warranted for THIS "
            "method. An ablation is warranted when the method has multiple non-trivial "
            "components whose individual contribution to the result is not already "
            "obvious — not every method needs one, and proposing one for a single-"
            "mechanism method is padding, not rigor. Justify ablation_needed either way; "
            "do not default to yes."
        ),
        user=(
            f"Direction: {direction.title} — {direction.description}\n\n"
            f"Proposed method: {method.approach_name}\n{method.description}\n"
            f"Rationale: {method.rationale}\n\n"
            f"{conventions_block}\n\n"
            "Design the evaluation protocol."
        ),
        response_model=EvaluationDesign,
        temperature=0.3,
    )
