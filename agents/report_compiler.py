"""Study mode: assemble the structured literature-review report (no paper written)."""
from core.schemas import PipelineRun


def compile_report(run: PipelineRun) -> str:
    lines: list[str] = []
    lines.append(f"# Literature Review: {run.topic}")
    lines.append("")
    lines.append(f"**Direction:** {run.direction.title}")
    lines.append(f"\n{run.direction.description}\n")

    lines.append("## Sources reviewed")
    lines.append(f"{len(run.papers)} papers retrieved, {len(run.findings)} findings extracted.\n")

    lines.append("## Findings")
    score_by_finding = {s.finding_id: s for s in run.confidence_scores}
    finding_by_id = {f.finding_id: f for f in run.findings}
    paper_by_id = {p.paper_id: p for p in run.papers}

    for finding in run.findings:
        paper = paper_by_id.get(finding.paper_id)
        source = f"{paper.title} ({paper.year})" if paper else finding.paper_id
        score = score_by_finding.get(finding.finding_id)
        conf_str = f"confidence: **{score.label}** (LCB={score.lcb:.2f}, {score.successes} supporting / {score.failures} contradicting citations)" if score else "confidence: not scored"
        lines.append(f"- **{finding.statement}** — *{source}*. {conf_str}")
        lines.append(f'  > "{finding.quote}"')

    if run.paper_notes:
        lines.append("\n## Methods & Data per Source")
        for note in run.paper_notes:
            paper = paper_by_id.get(note.paper_id)
            source = f"{paper.title} ({paper.year})" if paper else note.paper_id
            lines.append(f"- **{source}**")
            if note.methodology:
                lines.append(f"  - Method: {note.methodology}")
            if note.dataset_or_population:
                lines.append(f"  - Dataset/population: {note.dataset_or_population}")
            if note.citations_mentioned:
                lines.append(f"  - Cites: {', '.join(note.citations_mentioned)}")

    if run.consensus_shifts:
        shifted = [s for s in run.consensus_shifts if s.shift_detected]
        if shifted:
            lines.append("\n## Consensus shifts detected")
            for shift in shifted:
                finding = finding_by_id.get(shift.finding_id)
                label = finding.statement if finding else shift.finding_id
                lines.append(f"- **{label}**: {shift.narrative}")

    lines.append("\n## Contradictions & Caveats")
    if not run.contradictions:
        lines.append("No contradictions detected among the retrieved findings.")
    else:
        for c in run.contradictions:
            fa = finding_by_id.get(c.finding_a_id)
            fb = finding_by_id.get(c.finding_b_id)
            lines.append(f"- **Contradiction ({c.confidence} confidence):** {c.explanation}")
            if fa:
                lines.append(f'  - {fa.paper_id}: "{c.evidence_a}"')
            if fb:
                lines.append(f'  - {fb.paper_id}: "{c.evidence_b}"')

    lines.append("\n## Bibliography")
    for entry in run.bibliography:
        lines.append(f"- {entry.inline_citation}")

    return "\n".join(lines)
