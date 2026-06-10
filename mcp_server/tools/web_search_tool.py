"""
Web search tool using Tavily API.
Returns structured search results with URL, title, and content snippet.
"""

import os
import time
from typing import Any

from tavily import TavilyClient


def web_search(query: str, max_results: int = 5) -> dict[str, Any]:
    """
    Search the web using Tavily API.

    Args:
        query: Search query string
        max_results: Number of results (1-10)

    Returns:
        dict with 'results' list and 'latency_ms'
    """
    start = time.time()
    max_results = max(1, min(10, max_results))

    try:
        api_key = os.environ.get("TAVILY_API_KEY", "")
        if not api_key:
            return {
                "results": [],
                "count": 0,
                "query": query,
                "error": "TAVILY_API_KEY not set",
                "latency_ms": 0,
            }

        client = TavilyClient(api_key=api_key)
        response = client.search(
            query=query,
            max_results=max_results,
            search_depth="basic",
            include_answer=False,
        )

        results = []
        for r in response.get("results", []):
            content = r.get("content", "").strip()
            if len(content) > 600:
                content = content[:600] + "..."
            results.append(
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": content,
                    "score": round(r.get("score", 0), 3),
                }
            )

        latency_ms = round((time.time() - start) * 1000)
        return {
            "results": results,
            "count": len(results),
            "query": query,
            "latency_ms": latency_ms,
        }

    except Exception as e:
        return {
            "results": [],
            "count": 0,
            "query": query,
            "error": str(e),
            "latency_ms": round((time.time() - start) * 1000),
        }
