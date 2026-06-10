"""
MCP Research Assistant Server
Exposes 5 research tools via the Model Context Protocol using fastmcp.

Run standalone to test:
    python mcp_server/server.py

The agent connects by spawning this as a subprocess over stdio.
"""

import json
from fastmcp import FastMCP

from mcp_server.tools.arxiv_tool import search_arxiv_papers
from mcp_server.tools.web_search_tool import web_search as _web_search
from mcp_server.tools.summarizer import summarize_paper as _summarize
from mcp_server.tools.citation import format_citation as _format_citation
from mcp_server.tools.compare import compare_papers as _compare

# ── Instantiate the MCP server ──────────────────────────────────────────────
mcp = FastMCP(
    name="research-assistant",
    instructions=(
        "You are a research assistant MCP server. "
        "You expose tools for searching arXiv, searching the web, "
        "summarizing papers, formatting citations, and comparing papers. "
        "All tools return structured JSON-compatible dicts."
    ),
)


# ── Tool 1: search_arxiv ─────────────────────────────────────────────────────
@mcp.tool()
def search_arxiv(query: str, max_results: int = 5) -> str:
    """
    Search arXiv for academic papers matching a query.

    Args:
        query: Search query (e.g. "diffusion models image generation")
        max_results: Number of papers to return, between 1 and 10

    Returns:
        JSON string with list of papers including title, authors, abstract,
        URL, PDF URL, publication date, arXiv ID, and categories.
    """
    result = search_arxiv_papers(query=query, max_results=max_results)
    return json.dumps(result, ensure_ascii=False)


# ── Tool 2: web_search ───────────────────────────────────────────────────────
@mcp.tool()
def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web using Tavily API for recent articles, blog posts, and news.
    Best for finding recent developments, implementations, and discussions
    that may not be on arXiv.

    Args:
        query: Search query string
        max_results: Number of results to return, between 1 and 10

    Returns:
        JSON string with list of results including title, URL, content snippet,
        and relevance score.
    """
    result = _web_search(query=query, max_results=max_results)
    return json.dumps(result, ensure_ascii=False)


# ── Tool 3: summarize_paper ──────────────────────────────────────────────────
@mcp.tool()
def summarize_paper(
    title: str,
    abstract: str,
    authors: str = "",
    year: str = "",
) -> str:
    """
    Summarize an academic paper abstract using Groq LLaMA 3.3-70B.
    Produces a 3-5 sentence summary covering the problem, approach, and results.

    Args:
        title: Paper title
        abstract: Paper abstract or text to summarize
        authors: Comma-separated author names (optional)
        year: Publication year (optional)

    Returns:
        JSON string with 'summary', token counts, and latency_ms.
    """
    result = _summarize(
        title=title, abstract=abstract, authors=authors, year=year
    )
    return json.dumps(result, ensure_ascii=False)


# ── Tool 4: format_citation ──────────────────────────────────────────────────
@mcp.tool()
def format_citation(
    title: str,
    authors: list,
    year: str,
    url: str = "",
    journal: str = "arXiv preprint",
    arxiv_id: str = "",
    style: str = "apa",
) -> str:
    """
    Format a paper citation in APA (7th edition) or BibTeX style.
    This tool runs locally — no API call, sub-10ms latency.

    Args:
        title: Paper title
        authors: List of author name strings
        year: Publication year (YYYY or YYYY-MM-DD)
        url: Paper URL (optional)
        journal: Journal or venue name (default: "arXiv preprint")
        arxiv_id: arXiv ID like "2301.07041" (optional)
        style: "apa" or "bibtex"

    Returns:
        JSON string with 'citation' string, 'style', and 'latency_ms'.
    """
    result = _format_citation(
        title=title,
        authors=list(authors),
        year=year,
        url=url,
        journal=journal,
        arxiv_id=arxiv_id,
        style=style,
    )
    return json.dumps(result, ensure_ascii=False)


# ── Tool 5: compare_papers ───────────────────────────────────────────────────
@mcp.tool()
def compare_papers(
    title_a: str,
    abstract_a: str,
    title_b: str,
    abstract_b: str,
    authors_a: str = "",
    authors_b: str = "",
) -> str:
    """
    Compare two academic papers using Groq LLaMA 3.3-70B.
    Produces a structured comparison covering problem/goal, methodology,
    key contributions, limitations, and a verdict on use cases.

    Args:
        title_a: Title of the first paper
        abstract_a: Abstract of the first paper
        title_b: Title of the second paper
        abstract_b: Abstract of the second paper
        authors_a: Authors of the first paper (optional)
        authors_b: Authors of the second paper (optional)

    Returns:
        JSON string with 'comparison' markdown text, token counts, and latency_ms.
    """
    result = _compare(
        title_a=title_a,
        abstract_a=abstract_a,
        title_b=title_b,
        abstract_b=abstract_b,
        authors_a=authors_a,
        authors_b=authors_b,
    )
    return json.dumps(result, ensure_ascii=False)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    mcp.run(transport="stdio")
