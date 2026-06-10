---
title: MCP Research Assistant
emoji: 🔬
colorFrom: blue
colorTo: indigo
sdk: streamlit
sdk_version: "1.40.0"
app_file: app.py
pinned: false
license: mit
---

# MCP Research Assistant

An end-to-end MCP (Model Context Protocol) application featuring:

- **Custom MCP Server** built with `fastmcp` exposing 5 research tools
- **LangGraph ReAct Agent** that connects to the server via the MCP protocol
- **Groq LLaMA 3.3-70B** for reasoning, summarization, and paper comparison
- **Streamlit UI** with real-time agent reasoning display

## Tools Exposed via MCP

| Tool | API | Latency |
|---|---|---|
| `search_arxiv` | arXiv (free) | ~500ms |
| `web_search` | Tavily | ~800ms |
| `summarize_paper` | Groq | ~400ms |
| `format_citation` | local | <10ms |
| `compare_papers` | Groq | ~600ms |

## Setup

Add your API keys in the sidebar or as HuggingFace Secrets:
- `GROQ_API_KEY` — from console.groq.com (free)
- `TAVILY_API_KEY` — from tavily.com (free tier)
