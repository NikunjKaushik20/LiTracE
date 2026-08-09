"""Pre-generates and caches specialist panels for the demo's rehearsed topics.

Run once before a demo (or whenever DEMO_TOPICS changes):
    python scripts/build_specialist_cache.py

Prints each generated panel so it can be reviewed before trusting it live —
the whole point of caching is a reviewed, reproducible panel, not just
"whatever the LLM said the first time." Re-run to regenerate; it overwrites
the cache entry for each topic.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents import specialist  # noqa: E402
from core.specialist_cache import save_cached  # noqa: E402

DEMO_TOPICS = [
    "Bayesian confidence bounds for Sybil-resistant agent reputation scoring",
    "gut microbiome influence on immune response to vaccination",
    "topological qubit error correction in superconducting quantum computers",
    "algorithmic pricing collusion in online marketplaces",
    "soil carbon sequestration through regenerative agriculture practices",
]


def main() -> None:
    for topic in DEMO_TOPICS:
        print(f"\n=== {topic} ===")
        panel = specialist.generate_specialists(topic)
        save_cached(topic, panel)
        for s in panel:
            print(f"  - {s.title}")
    print(f"\nCached {len(DEMO_TOPICS)} topic(s) to core/specialist_cache.json")


if __name__ == "__main__":
    main()
