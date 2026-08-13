"""Paper mode: an honestly-scoped attempt at ACTUALLY RUNNING something, not
just proposing an evaluation (see evaluation_design.py for the plan itself).
Two stages, openly conditional:

1. Decide whether this specific proposed method is the kind of thing a
   small, synthetic-data Python script can meaningfully illustrate as a fast
   sanity check. True for algorithmic/statistical/simulation-style methods
   (graph algorithms, scoring functions, Bayesian estimators); False for
   methods that fundamentally need real hardware, wet-lab work, human/animal
   subjects, or field data — a "gut microbiome" or "topological qubit error
   correction" method can't be honestly simulated by a toy script, and this
   stage does nothing rather than fabricate a chart for it.

2. If runnable: generate a short, constrained script (numpy/scipy/
   matplotlib/networkx/stdlib only) implementing a simplified version of the
   method against one baseline on invented synthetic data. Statically scan
   it for dangerous operations BEFORE ever executing it, run it with a
   timeout, and parse the JSON metrics + saved figure it produces. One
   self-healing retry (feeding the error back) if it fails. The resulting
   numbers are genuinely computed — but on synthetic, small-scale, invented
   data, not the real evaluation described in evaluation_design.py's output.
   Always rendered as "preliminary/illustrative," never as validation.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from pydantic import BaseModel, Field

from core.llm_client import structured_completion, text_completion
from core.schemas import PreliminaryExperiment, ProposedMethod, ResearchDirection


class _ExperimentPlan(BaseModel):
    runnable: bool = Field(
        description=(
            "Whether a small, synthetic-data Python script (numpy/scipy/matplotlib/"
            "networkx only) can meaningfully illustrate this method's core mechanism "
            "as a fast sanity check. False for methods that fundamentally require real "
            "hardware, wet-lab work, human/animal subjects, or field data that cannot "
            "be honestly simulated."
        )
    )
    rationale: str = Field(description="Why a prototype is or isn't appropriate for this specific method")
    baseline_name: str = Field(description="A simple, well-known baseline to compare against in the prototype. Empty string if not runnable.")


_FORBIDDEN_PATTERNS = [
    r"\bimport\s+os\b", r"\bimport\s+subprocess\b", r"\bimport\s+socket\b",
    r"\bimport\s+requests\b", r"\bimport\s+urllib\b", r"\bimport\s+shutil\b",
    r"\bimport\s+sys\b",
    r"\bos\.", r"\bsubprocess\.", r"\bsocket\.", r"\bshutil\.",
    r"\beval\s*\(", r"\bexec\s*\(", r"\b__import__\s*\(",
    r"\bopen\s*\([^)]*\.\.[^)]*\)",
]


def _decide_and_plan(direction: ResearchDirection, method: ProposedMethod) -> _ExperimentPlan:
    return structured_completion(
        system=(
            "You decide whether a proposed research method's core mechanism can be "
            "meaningfully illustrated by a SMALL, SYNTHETIC-DATA Python script as a fast "
            "sanity check — not a real evaluation, just a toy prototype. This is only "
            "appropriate for algorithmic, statistical, or simulation-style methods "
            "(graph algorithms, scoring functions, Bayesian estimators, ML-style "
            "procedures). It is NOT appropriate for methods that fundamentally require "
            "real hardware, wet-lab experiments, human/animal subjects, physical "
            "measurement, or field data — a biology, chemistry, or quantum-hardware "
            "method cannot be honestly simulated by a toy script, and you must say so "
            "rather than force a fabricated illustration."
        ),
        user=(
            f"Direction: {direction.title} — {direction.description}\n\n"
            f"Proposed method: {method.approach_name}\n{method.description}\nRationale: {method.rationale}"
        ),
        response_model=_ExperimentPlan,
        temperature=0.2,
    )


def _extract_code(text: str) -> str:
    match = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.DOTALL)
    return match.group(1).strip() if match else text.strip()


def _generate_script(
    direction: ResearchDirection,
    method: ProposedMethod,
    plan: _ExperimentPlan,
    prior_error: str | None = None,
) -> str:
    user = (
        f"Direction: {direction.title}\n"
        f"Proposed method: {method.approach_name}\n{method.description}\n"
        f"Baseline to compare against: {plan.baseline_name}\n"
    )
    if prior_error:
        user += f"\nThe previous attempt failed with this error — fix it:\n{prior_error}\n"

    raw = text_completion(
        system=(
            "Write a single, self-contained Python script that is a SMALL, SYNTHETIC-"
            "DATA prototype illustrating the proposed method's core mechanism against "
            "one simple baseline — a fast sanity check, not the real evaluation.\n\n"
            "Hard constraints:\n"
            "- Only import from: numpy, scipy (and its submodules), matplotlib.pyplot, "
            "networkx, math, random, json, statistics. No other imports, especially not "
            "os, subprocess, socket, requests, urllib, shutil, or sys.\n"
            "- Do not call eval, exec, or open() on any path other than the figure "
            "filename given below in the current directory.\n"
            "- Use a fixed random seed. Keep data small (hundreds of points/nodes, not "
            "thousands) so it runs in well under 20 seconds.\n"
            "- Implement a simplified version of the proposed method and the named "
            "baseline; compute 2-4 numeric metrics comparing them.\n"
            "- Save exactly one comparison plot with matplotlib to the exact filename "
            "'experiment_figure.png' in the current directory.\n"
            "- As the LAST line printed to stdout, print one JSON object (via "
            "print(json.dumps(...))) containing the numeric metrics — nothing after it. "
            "This object MUST BE FLAT: every key maps directly to a single number "
            "(int/float), never to a nested object, list, or string. Use "
            "descriptive flat keys instead, e.g. {\"proposed_precision_at_20\": 0.9, "
            "\"baseline_precision_at_20\": 0.7} — not {\"precision_at_20\": {\"proposed\": "
            "0.9, \"baseline\": 0.7}}.\n"
            "- Any comments/prints must stay honest that this is a small synthetic "
            "sanity check, not a validated result.\n\n"
            "Output ONLY the raw Python source code — no markdown fences, no prose."
        ),
        user=user,
        temperature=0.2,
    )
    return _extract_code(raw)


def _is_safe(code: str) -> bool:
    return not any(re.search(pattern, code) for pattern in _FORBIDDEN_PATTERNS)


def _execute(code: str, output_dir: Path) -> tuple[dict | None, str | None, str | None]:
    """Returns (metrics, stdout, error)."""
    script_path = output_dir / "experiment.py"
    script_path.write_text(code, encoding="utf-8")
    try:
        result = subprocess.run(
            [sys.executable, "experiment.py"],
            cwd=output_dir,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except subprocess.TimeoutExpired:
        return None, None, "Script timed out after 45 seconds."

    if result.returncode != 0:
        return None, result.stdout, (result.stderr or "Script exited with a non-zero status.")[-2000:]

    stdout = result.stdout.strip()
    last_line = stdout.splitlines()[-1] if stdout else ""
    try:
        metrics = json.loads(last_line)
    except (json.JSONDecodeError, IndexError):
        return None, stdout, "Script ran but its last stdout line wasn't valid JSON metrics."

    if not isinstance(metrics, dict) or not all(isinstance(v, (int, float)) for v in metrics.values()):
        return None, stdout, (
            "Script printed JSON but it wasn't a flat object of numbers (found a nested "
            "object, list, or string value) — every metric must map directly to a number."
        )

    figure_path = output_dir / "experiment_figure.png"
    if not figure_path.exists():
        return None, stdout, "Script ran but did not save experiment_figure.png."

    return metrics, stdout, None


def run_preliminary_experiment(
    direction: ResearchDirection, method: ProposedMethod, output_dir: Path
) -> PreliminaryExperiment:
    plan = _decide_and_plan(direction, method)
    if not plan.runnable:
        return PreliminaryExperiment(runnable=False, rationale=plan.rationale)

    output_dir.mkdir(parents=True, exist_ok=True)
    code = _generate_script(direction, method, plan)

    max_attempts = 3  # up to 2 self-healing retries, feeding the real error back each time
    for attempt in range(max_attempts):
        if not _is_safe(code):
            return PreliminaryExperiment(
                runnable=True,
                rationale=plan.rationale,
                baseline_name=plan.baseline_name,
                script=code,
                error="Generated script used a disallowed operation and was not executed.",
            )

        metrics, stdout, error = _execute(code, output_dir)
        if metrics is not None:
            return PreliminaryExperiment(
                runnable=True,
                rationale=plan.rationale,
                baseline_name=plan.baseline_name,
                script=code,
                metrics=metrics,
                figure_filename="experiment_figure.png",
                stdout=stdout[-3000:] if stdout else None,
            )

        if attempt < max_attempts - 1:
            code = _generate_script(direction, method, plan, prior_error=error)
        else:
            return PreliminaryExperiment(
                runnable=True,
                rationale=plan.rationale,
                baseline_name=plan.baseline_name,
                script=code,
                stdout=stdout,
                error=error,
            )
