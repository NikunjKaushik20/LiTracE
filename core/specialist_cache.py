"""On-disk cache for specialist panels, keyed by normalized topic string.

Pre-populated (see scripts/build_specialist_cache.py) for the handful of
topics rehearsed ahead of a demo, so those specific runs use a reviewed,
reproducible panel instead of fresh LLM output every time. Any topic not in
the cache — including whatever a judge types live — falls through to
`agents.specialist.generate_specialists` and gets cached afterward too.
"""
import json
from pathlib import Path

from .schemas import SpecialistPersona

CACHE_PATH = Path(__file__).resolve().parent / "specialist_cache.json"


def _normalize(topic: str) -> str:
    return " ".join(topic.strip().lower().split())


def _read_all() -> dict:
    if not CACHE_PATH.exists():
        return {}
    try:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def load_cached(topic: str) -> list[SpecialistPersona] | None:
    data = _read_all()
    entry = data.get(_normalize(topic))
    if entry is None:
        return None
    return [SpecialistPersona.model_validate(p) for p in entry]


def save_cached(topic: str, specialists: list[SpecialistPersona]) -> None:
    data = _read_all()
    data[_normalize(topic)] = [s.model_dump(mode="json") for s in specialists]
    CACHE_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
