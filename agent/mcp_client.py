import json
import sys
import os
from pathlib import Path
from typing import Any

ROOT = str(Path(__file__).parent.parent)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from langchain_core.tools import tool

from mcp_server.tools.arxiv_tool import search_arxiv_papers
from mcp_server.tools.web_search_tool import web_search as _web_search
from mcp_server.tools.summarizer import summarize_paper as _summarize
from mcp_server.tools.citation import format_citation as _format_citation
from mcp_server.tools.compare import compare_papers as _compare


@tool
def search_arxiv(query: str, max_results: int = 5) -> str:
    """Search arXiv for academic papers by topic or keyword."""
    return json.dumps(search_arxiv_papers(query=query, max_results=max_results))


@tool
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web for recent articles, blog posts, and implementations."""
    return json.dumps(_web_search(query=query, max_results=max_results))


@tool
def summarize_paper(title: str, abstract: str, authors: str = "", year: str = "") -> str:
    """Summarize an academic paper given its title and abstract."""
    return json.dumps(_summarize(title=title, abstract=abstract, authors=authors, year=year))


@tool
def format_citation(title: str, authors: str, year: str, url: str = "", arxiv_id: str = "", style: str = "apa") -> str:
    """Format a paper citation in APA or BibTeX style. Authors should be a comma-separated string."""
    authors_list = [a.strip() for a in authors.split(",") if a.strip()]
    return json.dumps(_format_citation(
        title=title, authors=authors_list, year=year,
        url=url, arxiv_id=arxiv_id, style=style,
    ))


@tool
def compare_papers(title_a: str, abstract_a: str, title_b: str, abstract_b: str) -> str:
    """Compare two academic papers and highlight differences in methodology and contributions."""
    return json.dumps(_compare(
        title_a=title_a, abstract_a=abstract_a,
        title_b=title_b, abstract_b=abstract_b,
    ))


def get_mcp_tools():
    return [search_arxiv, web_search, summarize_paper, format_citation, compare_papers]