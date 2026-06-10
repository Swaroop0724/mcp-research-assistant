"""
test_server.py — test each MCP tool directly without the agent.
Run from project root: python test_server.py

Requires: GROQ_API_KEY and TAVILY_API_KEY in environment or .env
"""

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from mcp_server.tools.arxiv_tool import search_arxiv_papers
from mcp_server.tools.web_search_tool import web_search
from mcp_server.tools.summarizer import summarize_paper
from mcp_server.tools.citation import format_citation
from mcp_server.tools.compare import compare_papers


def separator(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print("=" * 60)


def test_arxiv():
    separator("Tool 1: search_arxiv")
    result = search_arxiv_papers("retrieval augmented generation", max_results=3)
    print(f"Found {result['count']} papers in {result['latency_ms']}ms")
    for p in result["papers"]:
        print(f"  • {p['title'][:70]} ({p['published']})")
    return result["papers"][0] if result["papers"] else None


def test_web_search():
    separator("Tool 2: web_search")
    result = web_search("LangGraph tutorial 2024", max_results=3)
    if "error" in result:
        print(f"  SKIPPED (no Tavily key): {result['error']}")
        return
    print(f"Found {result['count']} results in {result['latency_ms']}ms")
    for r in result["results"]:
        print(f"  • {r['title'][:60]} — {r['url'][:50]}")


def test_summarize(paper: dict | None):
    separator("Tool 3: summarize_paper")
    if not paper:
        print("  SKIPPED (no paper from arxiv test)")
        return
    if not os.environ.get("GROQ_API_KEY"):
        print("  SKIPPED (no GROQ_API_KEY)")
        return
    result = summarize_paper(
        title=paper["title"],
        abstract=paper["abstract"],
        authors=", ".join(paper["authors"]),
        year=paper["published"],
    )
    if "error" in result:
        print(f"  ERROR: {result['error']}")
    else:
        print(f"  Latency: {result['latency_ms']}ms")
        print(f"  Summary:\n  {result['summary'][:400]}")


def test_citation(paper: dict | None):
    separator("Tool 4: format_citation")
    if not paper:
        paper = {
            "title": "Attention Is All You Need",
            "authors": ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar"],
            "published": "2017",
            "url": "https://arxiv.org/abs/1706.03762",
            "arxiv_id": "1706.03762",
        }

    # APA
    apa = format_citation(
        title=paper["title"],
        authors=paper["authors"],
        year=paper.get("published", ""),
        url=paper.get("url", ""),
        arxiv_id=paper.get("arxiv_id", ""),
        style="apa",
    )
    print(f"  APA ({apa['latency_ms']}ms):\n  {apa['citation']}\n")

    # BibTeX
    bib = format_citation(
        title=paper["title"],
        authors=paper["authors"],
        year=paper.get("published", ""),
        url=paper.get("url", ""),
        arxiv_id=paper.get("arxiv_id", ""),
        style="bibtex",
    )
    print(f"  BibTeX ({bib['latency_ms']}ms):\n{bib['citation']}")


def test_compare(papers: list | None):
    separator("Tool 5: compare_papers")
    if not os.environ.get("GROQ_API_KEY"):
        print("  SKIPPED (no GROQ_API_KEY)")
        return

    if papers and len(papers) >= 2:
        a, b = papers[0], papers[1]
    else:
        # Fallback to known papers
        a = {
            "title": "BERT: Pre-training of Deep Bidirectional Transformers",
            "abstract": "We introduce a new language representation model called BERT, which stands for Bidirectional Encoder Representations from Transformers. BERT is designed to pre-train deep bidirectional representations from unlabeled text by jointly conditioning on both left and right context in all layers.",
            "authors": ["Jacob Devlin", "Ming-Wei Chang"],
        }
        b = {
            "title": "GPT-3: Language Models are Few-Shot Learners",
            "abstract": "We train GPT-3, an autoregressive language model with 175 billion parameters, and test its performance in the few-shot setting. For all tasks, GPT-3 is applied without any gradient updates or fine-tuning, with tasks and few-shot demonstrations specified purely via text interaction with the model.",
            "authors": ["Tom Brown", "Benjamin Mann"],
        }

    result = compare_papers(
        title_a=a["title"],
        abstract_a=a["abstract"],
        title_b=b["title"],
        abstract_b=b["abstract"],
        authors_a=", ".join(a.get("authors", [])),
        authors_b=", ".join(b.get("authors", [])),
    )
    if "error" in result:
        print(f"  ERROR: {result['error']}")
    else:
        print(f"  Latency: {result['latency_ms']}ms")
        print(f"\n{result['comparison'][:800]}")


if __name__ == "__main__":
    print("🔬 MCP Research Assistant — Tool Tests")

    first_paper = test_arxiv()
    papers = None

    # Re-fetch 2 papers for compare test
    arxiv_result = search_arxiv_papers("transformer attention", max_results=2)
    papers = arxiv_result.get("papers", [])

    test_web_search()
    test_summarize(first_paper)
    test_citation(first_paper)
    test_compare(papers)

    print("\n✅ All tests complete")
