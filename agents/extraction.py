"""Stage 1: structured extraction of findings/methodology/citations per paper."""
from core.concurrency import parallel_map
from core.llm_client import structured_completion
from core.schemas import ExtractionResult, Finding, Paper, PaperNotes


def extract_from_paper(paper: Paper) -> ExtractionResult:
    if not paper.abstract:
        return ExtractionResult(findings=[], methodology=None, dataset_or_population=None)

    result = structured_completion(
        system=(
            "You extract structured information from a paper's title and abstract. "
            "Findings must be atomic (one claim each), stated in your own words but "
            "with a `quote` field containing the exact supporting sentence(s) copied "
            "verbatim from the abstract. Do not invent findings not supported by the "
            "text. If the abstract doesn't state a method or dataset, leave those null."
        ),
        user=f"Title: {paper.title}\n\nAbstract: {paper.abstract}",
        response_model=ExtractionResult,
        temperature=0.1,
    )

    # Assign stable, paper-scoped finding IDs (the LLM doesn't know the paper_id).
    for i, f in enumerate(result.findings):
        f.finding_id = f"{paper.paper_id}::finding::{i}"
        f.paper_id = paper.paper_id

    return result


def extract_all(papers: list[Paper]) -> tuple[list[Finding], list[PaperNotes]]:
    results = parallel_map(extract_from_paper, papers, max_workers=8)
    findings: list[Finding] = []
    paper_notes: list[PaperNotes] = []
    for paper, result in zip(papers, results):
        if result is None:
            continue
        findings.extend(result.findings)
        if result.methodology or result.dataset_or_population or result.citations_mentioned:
            paper_notes.append(
                PaperNotes(
                    paper_id=paper.paper_id,
                    methodology=result.methodology,
                    dataset_or_population=result.dataset_or_population,
                    citations_mentioned=result.citations_mentioned,
                )
            )
    return findings, paper_notes
