"""Paper mode: render the paper as double-column IEEEtran LaTeX with real
figures, in addition to the markdown report — a direct answer to "it's .tex
not .md ... having the relevant graphs and a double column formatting".

Two kinds of figures, both honest (no fabricated results):
- A TikZ pipeline diagram of the *proposed method's own structure*, derived
  from the already-written Proposed Approach text via one small structured
  LLM call. Describing a method's architecture is not a claimed result.
- Two data figures computed directly from this run's own real data (no LLM):
  the distribution of Bayesian LCB confidence labels across retrieved
  findings, and the publication-year spread of retrieved literature.

The .tex source is the actual deliverable; a missing/broken LaTeX toolchain
on some other machine should never break the pipeline, so pdflatex
compilation is attempted best-effort and silently skipped if unavailable.
"""
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from core.llm_client import structured_completion  # noqa: E402
from core.schemas import MethodArchitecture, Paper, PipelineRun, PreliminaryExperiment  # noqa: E402

PROJECT_NAME = "LiTracE"

_LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "^": r"\textasciicircum{}",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "%": r"\%",
}


def _escape_latex(text: str | None) -> str:
    if not text:
        return ""
    return "".join(_LATEX_ESCAPES.get(ch, ch) for ch in text)


def generate_method_architecture(proposed_approach_text: str) -> MethodArchitecture:
    return structured_completion(
        system=(
            "Break the given 'Proposed Approach' text from a research paper down into "
            "3-6 sequential pipeline stages, in the order data/computation actually flows "
            "through them. Each stage needs a short label (2-5 words) fit for a diagram "
            "box and a one-sentence description. This describes the method's own "
            "architecture — do not invent results or performance numbers."
        ),
        user=proposed_approach_text,
        response_model=MethodArchitecture,
        temperature=0.2,
    )


def render_architecture_tikz(architecture: MethodArchitecture) -> str:
    """Uses figure* (spans both columns) since a 3-6 stage chain of boxes
    routinely exceeds a single IEEEtran column's width; the conditional
    \\resizebox is a safety net for when even the full page width isn't
    enough (long labels, 6 stages) — it only shrinks, never stretches a
    diagram that already fits, so normal-sized diagrams render at their
    natural size."""
    stages = architecture.stages
    if not stages:
        return ""

    names = [f"stage{i}" for i in range(len(stages))]
    node_style = (
        "draw, rectangle, rounded corners, minimum width=1.9cm, minimum height=1.1cm, "
        "text width=1.7cm, align=center, fill=gray!10, font=\\scriptsize"
    )
    body = [r"\begin{tikzpicture}[node distance=0.4cm]"]
    for i, (name, stage) in enumerate(zip(names, stages)):
        label = _escape_latex(stage.name)
        if i == 0:
            body.append(f"\\node[{node_style}] ({name}) {{{label}}};")
        else:
            body.append(f"\\node[{node_style}, right=of {names[i - 1]}] ({name}) {{{label}}};")
    for i in range(len(stages) - 1):
        body.append(f"\\draw[->] ({names[i]}) -- ({names[i + 1]});")
    body.append(r"\end{tikzpicture}")

    lines = [
        r"\begin{figure*}[t]",
        r"\centering",
        r"\resizebox{\ifdim\width>\linewidth\linewidth\else\width\fi}{!}{%",
        *body,
        r"}",
        r"\caption{Proposed method pipeline.}",
        r"\label{fig:architecture}",
        r"\end{figure*}",
    ]
    return "\n".join(lines)


def render_confidence_chart(run: PipelineRun, out_dir: Path) -> str | None:
    if not run.confidence_scores:
        return None
    order = ["high", "moderate", "low", "insufficient-evidence"]
    counts = Counter(s.label for s in run.confidence_scores)
    labels = [l for l in order if l in counts] + sorted(l for l in counts if l not in order)
    values = [counts[l] for l in labels]

    fig, ax = plt.subplots(figsize=(3.3, 2.3))
    ax.bar(labels, values, color="#555555", edgecolor="black", linewidth=0.6)
    ax.set_ylabel("Findings")
    ax.set_xlabel("Confidence label")
    ax.tick_params(axis="x", rotation=20, labelsize=7)
    fig.tight_layout()
    path = out_dir / "fig_confidence_distribution.pdf"
    fig.savefig(path)
    plt.close(fig)
    return path.name


def render_year_histogram(run: PipelineRun, out_dir: Path) -> str | None:
    years = [p.year for p in run.papers if p.year]
    if len(years) < 3:
        return None
    fig, ax = plt.subplots(figsize=(3.3, 2.3))
    ax.hist(years, bins=min(10, len(set(years))), color="#555555", edgecolor="black", linewidth=0.6)
    ax.set_xlabel("Publication year")
    ax.set_ylabel("Papers")
    fig.tight_layout()
    path = out_dir / "fig_year_histogram.pdf"
    fig.savefig(path)
    plt.close(fig)
    return path.name


def _figure_block(filename: str, caption: str, label: str) -> str:
    return "\n".join([
        r"\begin{figure}[t]",
        r"\centering",
        f"\\includegraphics[width=0.95\\linewidth]{{{filename}}}",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        r"\end{figure}",
    ])


def _bibitem(paper: Paper) -> str:
    authors = ", ".join(paper.authors) if paper.authors else "Unknown"
    year = paper.year or "n.d."
    venue = f" {paper.venue}." if paper.venue else ""
    return f"{_escape_latex(authors)}, ``{_escape_latex(paper.title)},'' {year}.{_escape_latex(venue)}"


def _evaluation_block(run: PipelineRun) -> str:
    ev = run.evaluation_design
    if ev is None:
        return ""
    lines = [
        r"\section{Evaluation Plan}",
        r"\textit{This section specifies the intended evaluation design. No "
        r"experiments have been executed as part of this automated run --- no "
        r"results are reported here.}",
        "",
        r"\textbf{Baselines:} " + (_escape_latex("; ".join(ev.baselines)) or "(none specified)") + r"\\",
        r"\textbf{Metrics:} " + (_escape_latex("; ".join(ev.metrics)) or "(none specified)") + r"\\",
        r"\textbf{Experimental setup:} " + _escape_latex(ev.experimental_setup) + r"\\",
        r"\textbf{Validation approach:} " + _escape_latex(ev.validation_approach) + r"\\",
    ]
    if ev.ablation_needed:
        lines.append(r"\textbf{Ablation study (warranted):} " + _escape_latex(ev.ablation_rationale))
        lines.append(r"\begin{itemize}")
        lines.extend(f"\\item {_escape_latex(step)}" for step in ev.ablation_plan)
        lines.append(r"\end{itemize}")
    else:
        lines.append(
            r"\textbf{Ablation study (not warranted for this method):} " + _escape_latex(ev.ablation_rationale)
        )
    return "\n".join(lines)


def _experiment_block(run: PipelineRun) -> str:
    exp = run.preliminary_experiment
    if exp is None or not exp.runnable:
        return ""
    lines = [r"\section{Preliminary Experiment (Synthetic, Illustrative)}"]
    if exp.metrics and exp.figure_filename:
        lines += [
            r"\textit{This is a small, synthetic-data sanity check of the proposed "
            r"method's core mechanism against a simple baseline --- genuinely executed, "
            r"but NOT the full evaluation described above, and not a validated result "
            r"on real data.}",
            "",
            r"\textbf{Baseline:} " + _escape_latex(exp.baseline_name or "(unspecified)") + r"\\",
            r"\textbf{Metrics:}",
            r"\begin{itemize}",
        ]
        lines += [f"\\item {_escape_latex(k)}: {_escape_latex(str(v))}" for k, v in exp.metrics.items()]
        lines.append(r"\end{itemize}")
        lines.append(_figure_block(
            exp.figure_filename,
            "Preliminary synthetic-data sanity check (illustrative, not the full evaluation).",
            "fig:experiment",
        ))
        if exp.script:
            lines.append(
                r"\textit{Prototype source saved alongside this document as "
                r"\texttt{experiment.py} for anyone who wants to inspect it.}"
            )
    else:
        lines.append(
            r"\textit{A preliminary synthetic-data prototype was attempted but did not "
            r"complete successfully (" + _escape_latex(exp.error or "unknown error") + r"); "
            r"no results are reported here.}"
        )
    return "\n".join(lines)


def _try_compile(tex_path: Path) -> Path | None:
    if shutil.which("pdflatex") is None:
        return None
    try:
        for _ in range(2):
            subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
                cwd=tex_path.parent,
                capture_output=True,
                timeout=90,
                check=True,
            )
        pdf_path = tex_path.with_suffix(".pdf")
        return pdf_path if pdf_path.exists() else None
    except Exception:
        return None


def export_latex(run: PipelineRun, output_dir: Path) -> tuple[Path, Path | None]:
    """Returns (tex_path, pdf_path). pdf_path is None if pdflatex isn't
    available or the compile failed — the .tex file is written either way."""
    if run.paper_sections is None:
        raise ValueError("export_latex requires a paper-mode run (paper_sections is None)")

    output_dir.mkdir(parents=True, exist_ok=True)
    sections = run.paper_sections

    architecture = generate_method_architecture(sections.proposed_approach)
    architecture_tikz = render_architecture_tikz(architecture)

    confidence_fig = render_confidence_chart(run, output_dir)
    year_fig = render_year_histogram(run, output_dir)
    figure_blocks = []
    if confidence_fig:
        figure_blocks.append(_figure_block(
            confidence_fig,
            "Distribution of Bayesian LCB confidence labels across all retrieved findings.",
            "fig:confidence",
        ))
    if year_fig:
        figure_blocks.append(_figure_block(
            year_fig, "Publication-year distribution of retrieved literature.", "fig:years",
        ))

    paper_by_id = {p.paper_id: p for p in run.papers}
    bibitems = [
        f"\\bibitem{{{entry.bibtex_key}}} {_bibitem(paper_by_id[entry.paper_id])}"
        for entry in run.bibliography
        if entry.paper_id in paper_by_id
    ]
    # thebibliography errors ("missing \item") if it contains zero \bibitem
    # entries — omit the section entirely rather than emit a broken environment.
    bib_lines = [r"\begin{thebibliography}{99}", *bibitems, r"\end{thebibliography}"] if bibitems else []

    title = _escape_latex(run.direction.title)
    topic = _escape_latex(run.topic)

    tex = "\n".join([
        r"\documentclass[conference]{IEEEtran}",
        r"\usepackage{graphicx}",
        r"\usepackage{tikz}",
        r"\usetikzlibrary{positioning}",
        r"\usepackage{cite}",
        r"\usepackage[hidelinks]{hyperref}",
        r"\begin{document}",
        f"\\title{{Research Proposal: {title}}}",
        r"\author{\IEEEauthorblockN{Generated by " + PROJECT_NAME + r"}"
        r"\IEEEauthorblockA{AI-assisted research proposal --- pre-empirical, unvalidated\\Topic: "
        f"{topic}}}}}",
        r"\maketitle",
        r"\begin{center}",
        r"\fbox{\begin{minipage}{0.92\linewidth}",
        r"\small\textbf{Status: pre-empirical research proposal.} No experiments have "
        r"been executed and no results are reported in this document --- "
        r"Section~III onward describe a proposed method and a planned evaluation, "
        r"not validated findings. Citations were retrieved from Semantic "
        r"Scholar/arXiv APIs; their \emph{characterization} in Related Work is "
        r"LLM-generated from abstracts and has not been independently verified "
        r"--- check any citation before relying on it.",
        r"\end{minipage}}",
        r"\end{center}",
        r"\begin{abstract}",
        _escape_latex(sections.abstract),
        r"\end{abstract}",
        r"\section{Introduction}",
        _escape_latex(sections.introduction),
        r"\section{Related Work}",
        _escape_latex(sections.related_work),
        *figure_blocks,
        r"\section{Proposed Approach}",
        _escape_latex(sections.proposed_approach),
        architecture_tikz,
        _evaluation_block(run),
        _experiment_block(run),
        r"\section{Discussion}",
        _escape_latex(sections.discussion),
        r"\section{Conclusion}",
        _escape_latex(sections.conclusion),
        *bib_lines,
        r"\end{document}",
    ])

    tex_path = output_dir / "paper.tex"
    tex_path.write_text(tex, encoding="utf-8")
    pdf_path = _try_compile(tex_path)
    return tex_path, pdf_path
