"""
evaluate.py — measures real latency for all 5 MCP tools over N trials
and produces a metrics summary for the README / resume.

Run from project root:
    python evaluate.py

Output:
    evaluation_results.json
    evaluation_report.txt
"""

import json
import os
import statistics
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent))

from mcp_server.tools.arxiv_tool import search_arxiv_papers
from mcp_server.tools.web_search_tool import web_search
from mcp_server.tools.summarizer import summarize_paper
from mcp_server.tools.citation import format_citation
from mcp_server.tools.compare import compare_papers


TRIALS = 3  # reduce to 1 if on free-tier rate limits

# ── Helpers ───────────────────────────────────────────────────────────────────

def measure(fn, *args, **kwargs) -> tuple[any, int]:
    """Run fn(*args, **kwargs) and return (result, latency_ms)."""
    start = time.time()
    result = fn(*args, **kwargs)
    latency_ms = round((time.time() - start) * 1000)
    return result, latency_ms


def stats(latencies: list[int]) -> dict:
    if not latencies:
        return {}
    return {
        "min_ms": min(latencies),
        "max_ms": max(latencies),
        "mean_ms": round(statistics.mean(latencies)),
        "median_ms": round(statistics.median(latencies)),
        "p95_ms": round(sorted(latencies)[int(len(latencies) * 0.95)]),
        "under_3s_pct": round(
            sum(1 for l in latencies if l < 3000) / len(latencies) * 100, 1
        ),
    }


# ── Tool benchmarks ───────────────────────────────────────────────────────────

def bench_arxiv(n=TRIALS):
    print(f"Benchmarking search_arxiv ({n} trials)...")
    latencies = []
    for i in range(n):
        query = ["diffusion models", "RAG retrieval", "LLM agents"][i % 3]
        _, lat = measure(search_arxiv_papers, query, max_results=3)
        latencies.append(lat)
        print(f"  Trial {i+1}: {lat}ms")
    return stats(latencies)


def bench_web_search(n=TRIALS):
    if not os.environ.get("TAVILY_API_KEY"):
        print("Skipping web_search (no TAVILY_API_KEY)")
        return {"skipped": True}
    print(f"Benchmarking web_search ({n} trials)...")
    latencies = []
    for i in range(n):
        query = ["LangGraph tutorial", "MCP protocol AI", "Groq API"][i % 3]
        _, lat = measure(web_search, query, max_results=3)
        latencies.append(lat)
        print(f"  Trial {i+1}: {lat}ms")
    return stats(latencies)


def bench_summarize(n=TRIALS):
    if not os.environ.get("GROQ_API_KEY"):
        print("Skipping summarize_paper (no GROQ_API_KEY)")
        return {"skipped": True}
    print(f"Benchmarking summarize_paper ({n} trials)...")
    # Pre-fetch one paper to summarize
    paper = search_arxiv_papers("attention mechanism transformer", max_results=1)["papers"]
    if not paper:
        return {"skipped": True, "reason": "no papers found"}
    p = paper[0]
    latencies = []
    for i in range(n):
        _, lat = measure(
            summarize_paper,
            title=p["title"],
            abstract=p["abstract"],
            authors=", ".join(p["authors"]),
            year=p["published"],
        )
        latencies.append(lat)
        print(f"  Trial {i+1}: {lat}ms")
    return stats(latencies)


def bench_citation(n=TRIALS):
    print(f"Benchmarking format_citation ({n} trials, local)...")
    latencies = []
    for i in range(n):
        _, lat = measure(
            format_citation,
            title="Attention Is All You Need",
            authors=["Ashish Vaswani", "Noam Shazeer"],
            year="2017",
            url="https://arxiv.org/abs/1706.03762",
            arxiv_id="1706.03762",
            style=["apa", "bibtex"][i % 2],
        )
        latencies.append(lat)
        print(f"  Trial {i+1}: {lat}ms")
    return stats(latencies)


def bench_compare(n=TRIALS):
    if not os.environ.get("GROQ_API_KEY"):
        print("Skipping compare_papers (no GROQ_API_KEY)")
        return {"skipped": True}
    print(f"Benchmarking compare_papers ({n} trials)...")
    papers = search_arxiv_papers("language model fine-tuning", max_results=2)["papers"]
    if len(papers) < 2:
        return {"skipped": True, "reason": "need 2 papers"}
    a, b = papers[0], papers[1]
    latencies = []
    for i in range(n):
        _, lat = measure(
            compare_papers,
            title_a=a["title"],
            abstract_a=a["abstract"],
            title_b=b["title"],
            abstract_b=b["abstract"],
        )
        latencies.append(lat)
        print(f"  Trial {i+1}: {lat}ms")
    return stats(latencies)


# ── Agent end-to-end latency ──────────────────────────────────────────────────

def bench_agent_e2e():
    """Run one full agent query and measure wall-clock latency."""
    try:
        from agent.research_agent import run_research_agent
        print("Benchmarking agent end-to-end (1 trial)...")
        start = time.time()
        result = run_research_agent("Find one paper on LoRA fine-tuning")
        lat = round((time.time() - start) * 1000)
        tools = len(result.get("tool_calls_made", []))
        print(f"  E2E latency: {lat}ms | tool calls: {tools}")
        return {"latency_ms": lat, "tool_calls": tools}
    except Exception as e:
        print(f"  SKIPPED ({e})")
        return {"skipped": True}


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("🔬 MCP Research Assistant — Evaluation\n")

    results = {
        "search_arxiv": bench_arxiv(),
        "web_search": bench_web_search(),
        "summarize_paper": bench_summarize(),
        "format_citation": bench_citation(),
        "compare_papers": bench_compare(),
        "agent_e2e": bench_agent_e2e(),
    }

    # Save JSON
    with open("evaluation_results.json", "w") as f:
        json.dump(results, f, indent=2)

    # Text report
    report_lines = [
        "MCP Research Assistant — Evaluation Report",
        "=" * 50,
        "",
    ]
    for tool, s in results.items():
        if s.get("skipped"):
            report_lines.append(f"{tool}: SKIPPED")
        elif "latency_ms" in s:
            report_lines.append(
                f"{tool}: {s['latency_ms']}ms (e2e)"
            )
        else:
            report_lines.append(
                f"{tool}: mean={s.get('mean_ms')}ms  median={s.get('median_ms')}ms  "
                f"p95={s.get('p95_ms')}ms  <3s={s.get('under_3s_pct')}%"
            )
    report_lines += [
        "",
        "Target: sub-3s tool response latency",
        f"Tools measured: {sum(1 for v in results.values() if not v.get('skipped'))}/6",
    ]

    report = "\n".join(report_lines)
    print("\n" + report)

    with open("evaluation_report.txt", "w") as f:
        f.write(report)

    print("\n✅ Results saved to evaluation_results.json and evaluation_report.txt")
