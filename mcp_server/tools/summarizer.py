"""
Paper summarizer — calls Groq LLaMA 3.3-70B to produce a concise summary
of an academic paper abstract or full text.
"""

import os
import time
from typing import Any

from groq import Groq


SYSTEM_PROMPT = """You are a research assistant specializing in summarizing academic papers.
Produce clear, concise summaries that a graduate student would find useful.
Focus on: what problem is solved, the key method/approach, and the main result or contribution.
Keep summaries to 3-5 sentences. Be specific — avoid vague phrases like "the authors propose a novel approach".
"""


def summarize_paper(
    title: str,
    abstract: str,
    authors: str = "",
    year: str = "",
) -> dict[str, Any]:
    """
    Summarize an academic paper using Groq LLaMA 3.3-70B.

    Args:
        title: Paper title
        abstract: Paper abstract or text to summarize
        authors: Comma-separated author names (optional)
        year: Publication year (optional)

    Returns:
        dict with 'summary', 'model', and 'latency_ms'
    """
    start = time.time()

    try:
        api_key = os.environ.get("GROQ_API_KEY", "")
        if not api_key:
            return {
                "summary": "",
                "error": "GROQ_API_KEY not set",
                "latency_ms": 0,
            }

        client = Groq(api_key=api_key)

        meta = f"**Title:** {title}\n"
        if authors:
            meta += f"**Authors:** {authors}\n"
        if year:
            meta += f"**Year:** {year}\n"
        meta += f"**Abstract:**\n{abstract}"

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Summarize this paper:\n\n{meta}",
                },
            ],
            max_tokens=300,
            temperature=0.3,
        )

        summary = response.choices[0].message.content.strip()
        latency_ms = round((time.time() - start) * 1000)

        return {
            "summary": summary,
            "model": "llama-3.3-70b-versatile",
            "input_tokens": response.usage.prompt_tokens,
            "output_tokens": response.usage.completion_tokens,
            "latency_ms": latency_ms,
        }

    except Exception as e:
        return {
            "summary": "",
            "error": str(e),
            "latency_ms": round((time.time() - start) * 1000),
        }
