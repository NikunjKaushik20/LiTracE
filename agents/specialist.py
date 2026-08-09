"""Subject-specialist personas: ground direction proposal and search-query
generation in domain-appropriate framing, instead of one generic voice for
every topic.

This is a direct fix for an observed bug: a real demo run on a
trust/reputation topic drifted into HCI/social-science trust-perception
literature instead of the intended distributed-systems/reputation-systems
literature, because nothing was grounding the search queries in the right
subfield's vocabulary. A "PhD in Distributed Systems & Cryptographic Trust"
persona searches for EigenTrust and Sybil-resistance; a generic assistant
searches for "trust metrics" and gets XAI papers.

Two paths:
- `generate_specialists`: fully dynamic, works for any topic a judge might
  type live.
- `get_specialists`: checks a small on-disk cache first (see
  specialist_cache.py) for the handful of topics rehearsed ahead of a demo,
  so those runs are reproducible instead of subject to per-call LLM
  variance, then falls through to the dynamic path for everything else.
"""
from core.llm_client import structured_completion
from core.schemas import SpecialistPanel, SpecialistPersona
from core.specialist_cache import load_cached, save_cached


def generate_specialists(topic: str, n: int = 2) -> list[SpecialistPersona]:
    panel = structured_completion(
        system=(
            "You identify which real subject-matter specialists would be assembled to "
            "research a given topic properly. Each specialist should be a specific PhD-level "
            "expert in a subfield directly relevant to the topic — not a generic 'AI researcher' "
            "or 'scientist'. Be precise about the subfield (e.g. 'Distributed Systems & "
            "Cryptographic Trust', not just 'Computer Science'). key_terminology should be terms "
            "an actual expert would search for — this directly grounds literature search, so "
            "generic terms defeat the purpose."
        ),
        user=f"Topic: {topic}\n\nIdentify {n} specialist(s) who would research this properly.",
        response_model=SpecialistPanel,
        temperature=0.3,
    )
    return panel.specialists


def get_specialists(topic: str, n: int = 2) -> list[SpecialistPersona]:
    cached = load_cached(topic)
    if cached is not None:
        return cached
    specialists = generate_specialists(topic, n)
    save_cached(topic, specialists)  # cache dynamic results too — cheap, and rehearsable if reused
    return specialists


def persona_framing(specialists: list[SpecialistPersona]) -> str:
    """Renders the panel into prompt text other agents can drop into their system prompt."""
    if not specialists:
        return ""
    parts = []
    for s in specialists:
        parts.append(
            f"- {s.title}: {s.expertise_summary} "
            f"Key terminology: {', '.join(s.key_terminology)}. "
            f"Evaluation conventions in this field: {s.evaluation_conventions}"
        )
    return "You are advised by the following subject-matter specialists:\n" + "\n".join(parts)
