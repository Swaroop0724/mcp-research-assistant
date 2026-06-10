"""
ArXiv search tool — queries the arXiv API and returns structured paper metadata.
No API key required.
"""

import arxiv
import time
from typing import Any


def search_arxiv_papers(query: str, max_results: int = 5) -> dict[str, Any]:
    """
    Search arXiv for academic papers.

    Args:
        query: Search query string (e.g. "transformer attention mechanism")
        max_results: Maximum number of results to return (1-10)

    Returns:
        dict with 'papers' list and 'latency_ms'
    """
    start = time.time()
    max_results = max(1, min(10, max_results))

    try:
        client = arxiv.Client()
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.Relevance,
        )

        papers = []
        for result in client.results(search):
            abstract = result.summary.replace("\n", " ").strip()
            if len(abstract) > 800:
                abstract = abstract[:800] + "..."

            papers.append(
                {
                    "title": result.title,
                    "authors": [a.name for a in result.authors[:5]],
                    "abstract": abstract,
                    "url": result.entry_id,
                    "pdf_url": result.pdf_url,
                    "published": result.published.strftime("%Y-%m-%d"),
                    "arxiv_id": result.entry_id.split("/")[-1],
                    "categories": result.categories[:3],
                }
            )

        latency_ms = round((time.time() - start) * 1000)
        return {
            "papers": papers,
            "count": len(papers),
            "query": query,
            "latency_ms": latency_ms,
        }

    except Exception as e:
        return {
            "papers": [],
            "count": 0,
            "query": query,
            "error": str(e),
            "latency_ms": round((time.time() - start) * 1000),
        }
