"""
Citation formatter — converts paper metadata into APA or BibTeX format.
Pure local logic — no API calls, sub-10ms latency.
"""

import re
import time
from typing import Any


def _clean(text: str) -> str:
    return text.strip().rstrip(".")


def _apa_authors(authors: list[str]) -> str:
    """Format author list in APA style."""
    if not authors:
        return "Unknown Author"

    formatted = []
    for name in authors:
        parts = name.strip().split()
        if len(parts) >= 2:
            last = parts[-1]
            initials = "".join(p[0] + "." for p in parts[:-1])
            formatted.append(f"{last}, {initials}")
        else:
            formatted.append(name)

    if len(formatted) == 1:
        return formatted[0]
    elif len(formatted) <= 6:
        return ", ".join(formatted[:-1]) + ", & " + formatted[-1]
    else:
        return ", ".join(formatted[:6]) + ", ... " + formatted[-1]


def _bibtex_key(authors: list[str], year: str, title: str) -> str:
    """Generate a BibTeX citation key."""
    first_author = authors[0].split()[-1].lower() if authors else "unknown"
    first_author = re.sub(r"[^a-z]", "", first_author)
    year_str = year[:4] if year else "0000"
    title_word = re.sub(r"[^a-z]", "", title.split()[0].lower()) if title else "paper"
    return f"{first_author}{year_str}{title_word}"


def format_citation(
    title: str,
    authors: list[str],
    year: str,
    url: str = "",
    journal: str = "arXiv preprint",
    arxiv_id: str = "",
    style: str = "apa",
) -> dict[str, Any]:
    """
    Format a paper citation in APA or BibTeX style.

    Args:
        title: Paper title
        authors: List of author names
        year: Publication year (YYYY or YYYY-MM-DD)
        url: Paper URL
        journal: Journal or venue name
        arxiv_id: arXiv ID (e.g. "2301.07041")
        style: "apa" or "bibtex"

    Returns:
        dict with 'citation', 'style', and 'latency_ms'
    """
    start = time.time()

    try:
        year_short = year[:4] if year else "n.d."
        title_clean = _clean(title)
        style = style.lower()

        if style == "bibtex":
            key = _bibtex_key(authors, year_short, title_clean)
            author_str = " and ".join(authors) if authors else "Unknown Author"
            lines = [
                f"@article{{{key},",
                f"  title     = {{{title_clean}}},",
                f"  author    = {{{author_str}}},",
                f"  year      = {{{year_short}}},",
                f"  journal   = {{{journal}}},",
            ]
            if arxiv_id:
                lines.append(f"  eprint    = {{{arxiv_id}}},")
                lines.append("  archivePrefix = {arXiv},")
            if url:
                lines.append(f"  url       = {{{url}}},")
            lines.append("}")
            citation = "\n".join(lines)
        else:
            # APA 7th edition
            author_str = _apa_authors(authors)
            citation = f"{author_str} ({year_short}). {title_clean}. *{journal}*."
            if arxiv_id:
                citation += f" arXiv:{arxiv_id}."
            if url:
                citation += f" {url}"

        latency_ms = round((time.time() - start) * 1000)
        return {
            "citation": citation,
            "style": style,
            "key": _bibtex_key(authors, year_short, title_clean),
            "latency_ms": latency_ms,
        }

    except Exception as e:
        return {
            "citation": "",
            "style": style,
            "error": str(e),
            "latency_ms": round((time.time() - start) * 1000),
        }
