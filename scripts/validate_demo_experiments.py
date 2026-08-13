"""Rehearsal/validation pass for the 5 official demo topics: for each, propose
a representative direction and method (using the real method_designer, not
hand-written), then run the preliminary-experiment conditional gate end to
end. This is a validation report, not a persistent cache — the point is
confidence that the conditional decision behaves correctly and predictably
across the demo topic set before presenting live, not to freeze the method
proposal itself (which stays fresh/dynamic on every real run, same as any
other topic).

Run once before a demo:
    python scripts/validate_demo_experiments.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents import experiment_runner, method_designer  # noqa: E402
from core.schemas import Finding, ResearchDirection  # noqa: E402

DEMO_TOPICS = [
    "Bayesian confidence bounds for Sybil-resistant agent reputation scoring",
    "gut microbiome influence on immune response to vaccination",
    "topological qubit error correction in superconducting quantum computers",
    "algorithmic pricing collusion in online marketplaces",
    "soil carbon sequestration through regenerative agriculture practices",
]


def main() -> None:
    results = []
    for topic in DEMO_TOPICS:
        print(f"\n=== {topic} ===")
        direction = ResearchDirection(
            title=topic,
            description=f"A representative research direction on: {topic}.",
            strengths=[], weaknesses=[], search_queries=[],
        )
        findings = [
            Finding(
                finding_id="f1", paper_id="p1",
                statement=f"Prior work establishes baseline approaches relevant to {topic}.",
                finding_type="method", quote="...",
            )
        ]
        method = method_designer.design_method(direction, findings)
        print(f"Proposed method: {method.approach_name}")

        experiment = experiment_runner.run_preliminary_experiment(
            direction, method, Path(f"output/_demo_validation/{topic[:40].replace(' ', '_')}")
        )
        status = "RUNNABLE + EXECUTED" if experiment.metrics else (
            "RUNNABLE but failed" if experiment.runnable else "CORRECTLY DECLINED"
        )
        print(f"Result: {status}")
        print(f"Rationale: {experiment.rationale[:200]}")
        if experiment.metrics:
            print(f"Metrics: {experiment.metrics}")
        results.append((topic, method.approach_name, status))

    print("\n\n=== SUMMARY ===")
    for topic, approach, status in results:
        print(f"[{status:22}] {topic[:55]:55} -> {approach}")


if __name__ == "__main__":
    main()
