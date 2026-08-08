"""Minimal arXiv API client (Atom feed) — fallback source alongside Semantic Scholar.

https://info.arxiv.org/help/api/user-manual.html
"""
import xml.etree.ElementTree as ET

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from .schemas import Paper

BASE_URL = "http://export.arxiv.org/api/query"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=15))
def search_papers(query: str, limit: int = 10) -> list[Paper]:
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        resp = client.get(
            BASE_URL,
            params={
                "search_query": f"all:{query}",
                "start": 0,
                "max_results": limit,
                "sortBy": "relevance",
            },
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.text)

    papers = []
    for entry in root.findall("atom:entry", ATOM_NS):
        arxiv_id_full = (entry.findtext("atom:id", default="", namespaces=ATOM_NS) or "").rsplit("/", 1)[-1]
        arxiv_id = arxiv_id_full.split("v")[0] if arxiv_id_full else None
        title = (entry.findtext("atom:title", default="", namespaces=ATOM_NS) or "").strip().replace("\n", " ")
        summary = (entry.findtext("atom:summary", default="", namespaces=ATOM_NS) or "").strip().replace("\n", " ")
        published = entry.findtext("atom:published", default="", namespaces=ATOM_NS) or ""
        year = int(published[:4]) if published[:4].isdigit() else None
        authors = [
            a.findtext("atom:name", default="", namespaces=ATOM_NS)
            for a in entry.findall("atom:author", ATOM_NS)
        ]
        pdf_url = None
        for link in entry.findall("atom:link", ATOM_NS):
            if link.attrib.get("title") == "pdf":
                pdf_url = link.attrib.get("href")

        papers.append(
            Paper(
                paper_id=f"arxiv:{arxiv_id}" if arxiv_id else title,
                title=title or "Untitled",
                authors=[a for a in authors if a],
                year=year,
                venue="arXiv",
                abstract=summary or None,
                url=pdf_url,
                arxiv_id=arxiv_id,
            )
        )
    return papers
