"""Stage 0: propose candidate research directions with strengths/weaknesses.

Grounded in two things now, not one: a quick real literature scan (not pure
LLM guessing) — a light Semantic Scholar search on the raw topic gives real
signal about existing coverage before reasoning about feasibility — and a
subject-specialist panel (agents/specialist.py) whose domain vocabulary
grounds the search_queries this step produces. The vocabulary grounding is
what actually matters: a generic "trust metrics" query pulls XAI/HCI papers;
"Sybil-resistant reputation scoring" (what a distributed-systems specialist
would actually search) pulls the right ones. Verified against a real
regression — see specialist.py's docstring.
"""
from core.llm_client import structured_completion
from core.s2_client import search_papers
from core.schemas import DirectionProposal, SpecialistPersona

from . import specialist


def _landscape_snapshot(topic: str, limit: int = 8) -> str:
    try:
        papers = search_papers(topic, limit=limit)
    except Exception:
        return "No landscape scan available (search failed)."

    if not papers:
        return "No existing papers found for this exact topic phrasing — could indicate a novel angle or an overly narrow query."

    lines = []
    for p in papers:
        year = p.year or "?"
        cites = p.citation_count if p.citation_count is not None else "?"
        lines.append(f"- ({year}, {cites} citations) {p.title}")
    return "Existing literature snapshot:\n" + "\n".join(lines)


def propose_directions(topic: str, n_directions: int = 5) -> tuple[DirectionProposal, list[SpecialistPersona]]:
    specialists = specialist.get_specialists(topic)
    framing = specialist.persona_framing(specialists)
    landscape = _landscape_snapshot(topic)

    proposal = structured_completion(
        system=(
            "You are a research strategist. Given a topic and a snapshot of existing "
            "literature, propose distinct, concrete research directions. Each direction "
            "needs a real strengths/weaknesses analysis: strengths should reference why "
            "it's promising given the landscape (a gap, a recent shift, an underused "
            "method); weaknesses must be honest — feasibility, data availability, how "
            "crowded the space already is, or risk of the finding being unverifiable. "
            "Do not write generic praise; if a direction is weak, say so.\n\n"
            f"{framing}\n\n"
            "Critically: search_queries must use the specialists' own terminology, not "
            "generic paraphrases of the topic. A specialist searches with the specific "
            "vocabulary of their subfield, not a layperson's rewording."
        ).strip(),
        user=f"Topic: {topic}\n\n{landscape}\n\nPropose {n_directions} distinct research directions.",
        response_model=DirectionProposal,
        temperature=0.5,
    )
    return proposal, specialists
