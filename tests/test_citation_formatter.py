"""Unit tests for deterministic bibliography formatting — no LLM involved."""
from agents.citation_formatter import build_bibliography
from core.schemas import Paper


def _paper(paper_id, title, authors, year, venue=None):
    return Paper(paper_id=paper_id, title=title, authors=authors, year=year, venue=venue)


def test_bibtex_key_uses_last_author_surname_and_year():
    papers = [_paper("p1", "A Paper", ["Jane Q. Smith"], 2020)]
    entries = build_bibliography(papers)
    assert entries[0].bibtex_key == "Smith2020"


def test_bibtex_key_falls_back_to_anon_and_nd():
    papers = [_paper("p1", "A Paper", [], None)]
    entries = build_bibliography(papers)
    assert entries[0].bibtex_key == "Anonnd"


def test_bibtex_key_strips_non_alpha_characters():
    papers = [_paper("p1", "A Paper", ["O'Brien-Smith"], 2021)]
    entries = build_bibliography(papers)
    # apostrophe and hyphen stripped, letters kept
    assert entries[0].bibtex_key == "OBrienSmith2021"


def test_duplicate_keys_get_suffixed_not_collided():
    papers = [
        _paper("p1", "First Paper", ["Alice Smith"], 2020),
        _paper("p2", "Second Paper", ["Bob Smith"], 2020),
        _paper("p3", "Third Paper", ["Carol Smith"], 2020),
    ]
    entries = build_bibliography(papers)
    keys = [e.bibtex_key for e in entries]
    assert keys == ["Smith2020", "Smith2020a", "Smith2020b"]
    assert len(set(keys)) == 3  # never silently collide


def test_inline_citation_includes_first_author_et_al_and_key():
    papers = [_paper("p1", "A Great Paper", ["Jane Smith", "John Doe"], 2022, venue="ICML")]
    entries = build_bibliography(papers)
    citation = entries[0].inline_citation
    assert "Smith et al." in citation
    assert "2022" in citation
    assert "A Great Paper" in citation
    assert "[Smith2022]" in citation


def test_bibtex_entry_is_valid_bibtex_shape():
    papers = [_paper("p1", "A Paper", ["Jane Smith"], 2020, venue="NeurIPS")]
    entries = build_bibliography(papers)
    bibtex = entries[0].bibtex
    assert bibtex.startswith("@article{Smith2020,")
    assert "title = {A Paper}" in bibtex
    assert "journal = {NeurIPS}" in bibtex
    assert bibtex.strip().endswith("}")
