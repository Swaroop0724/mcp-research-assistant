"""
Paper comparison tool — uses Groq LLaMA 3.3-70B to produce a structured
comparison of two academic papers across methodology, contributions, and limitations.
"""

import os
import time
from typing import Any

from groq import Groq


SYSTEM_PROMPT = """You are an expert research analyst. Compare two academic papers in a structured way.
Your comparison must be formatted exactly as follows:

**Problem / Goal**
Paper A: [one sentence]
Paper B: [one sentence]

**Methodology**
Paper A: [one or two sentences]
Paper B: [one or two sentences]

**Key Contributions**
Paper A: [bullet points, max 3]
Paper B: [bullet points, max 3]

**Limitations**
Paper A: [one sentence]
Paper B: [one sentence]

**Verdict**
[Two sentences on which paper is stronger for what use case, and how they complement each other]

Be specific and technical. Avoid vague comparisons."""


def compare_papers(
    title_a: str,
    abstract_a: str,
    title_b: str,
    abstract_b: str,
    authors_a: str = "",
    authors_b: str = "",
) -> dict[str, Any]:
    """
    Compare two academic papers using Groq LLaMA 3.3-70B.

    Args:
        title_a: Title of paper A
        abstract_a: Abstract of paper A
        title_b: Title of paper B
        abstract_b: Abstract of paper B
        authors_a: Authors of paper A (optional)
        authors_b: Authors of paper B (optional)

    Returns:
        dict with 'comparison', 'model', and 'latency_ms'
    """
    start = time.time()

    try:
        api_key = os.environ.get("GROQ_API_KEY", "")
        if not api_key:
            return {
                "comparison": "",
                "error": "GROQ_API_KEY not set",
                "latency_ms": 0,
            }

        client = Groq(api_key=api_key)

        paper_a_text = f"**Paper A: {title_a}**\n"
        if authors_a:
            paper_a_text += f"Authors: {authors_a}\n"
        paper_a_text += f"Abstract: {abstract_a}"

        paper_b_text = f"**Paper B: {title_b}**\n"
        if authors_b:
            paper_b_text += f"Authors: {authors_b}\n"
        paper_b_text += f"Abstract: {abstract_b}"

        user_message = f"Compare these two papers:\n\n{paper_a_text}\n\n---\n\n{paper_b_text}"

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            max_tokens=700,
            temperature=0.3,
        )

        comparison = response.choices[0].message.content.strip()
        latency_ms = round((time.time() - start) * 1000)

        return {
            "comparison": comparison,
            "paper_a_title": title_a,
            "paper_b_title": title_b,
            "model": "llama-3.3-70b-versatile",
            "input_tokens": response.usage.prompt_tokens,
            "output_tokens": response.usage.completion_tokens,
            "latency_ms": latency_ms,
        }

    except Exception as e:
        return {
            "comparison": "",
            "error": str(e),
            "latency_ms": round((time.time() - start) * 1000),
        }
