"""Bibliography formatting (both modes). Deterministic — no LLM needed."""
import re

from core.schemas import BibliographyEntry, Paper


def _bibtex_key(paper: Paper) -> str:
    first_author = paper.authors[0].split()[-1] if paper.authors else "Anon"
    first_author = re.sub(r"[^A-Za-z]", "", first_author) or "Anon"
    year = paper.year or "nd"
    return f"{first_author}{year}"


def _bibtex_entry(paper: Paper, key: str) -> str:
    authors = " and ".join(paper.authors) if paper.authors else "Unknown"
    fields = [
        f'  author = {{{authors}}}',
        f'  title = {{{paper.title}}}',
        f'  year = {{{paper.year or "n.d."}}}',
    ]
    if paper.venue:
        fields.append(f'  journal = {{{paper.venue}}}')
    if paper.url:
        fields.append(f'  url = {{{paper.url}}}')
    body = ",\n".join(fields)
    return f"@article{{{key},\n{body}\n}}"


def _inline_citation(paper: Paper, key: str) -> str:
    if paper.authors:
        who = paper.authors[0].split()[-1] + (" et al." if len(paper.authors) > 1 else "")
    else:
        who = "Unknown"
    year = paper.year or "n.d."
    return f"{who} ({year}). *{paper.title}*. {paper.venue or ''} [{key}]".strip()


def build_bibliography(papers: list[Paper]) -> list[BibliographyEntry]:
    used_keys: set[str] = set()
    entries = []
    for paper in papers:
        base_key = _bibtex_key(paper)
        key = base_key
        suffix = ord("a")
        while key in used_keys:
            key = f"{base_key}{chr(suffix)}"
            suffix += 1
        used_keys.add(key)

        entries.append(
            BibliographyEntry(
                paper_id=paper.paper_id,
                bibtex_key=key,
                bibtex=_bibtex_entry(paper, key),
                inline_citation=_inline_citation(paper, key),
            )
        )
    return entries
