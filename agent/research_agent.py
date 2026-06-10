"""
LangGraph ReAct Research Agent
Connects to the MCP server via mcp_client.py and runs a ReAct loop
(think → act → observe) until it produces a final answer.

Exposes:
    run_research_agent(query, callback) -> dict
        callback(step_type, content, metadata) is called for every step
        so the Streamlit UI can stream reasoning in real time.
"""

import json
import os
import time
from typing import Any, Callable

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import Annotated, TypedDict

from agent.mcp_client import get_mcp_tools


# ── Agent state ───────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    tool_calls_made: list[dict]   # track every tool call for metrics
    final_answer: str


# ── System prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an AI Research Assistant with access to powerful research tools.

Your tools:
- search_arxiv: Find academic papers on arXiv by keyword or topic
- web_search: Search the web for recent articles, blog posts, and implementations
- summarize_paper: Generate a concise 3-5 sentence summary of a paper
- format_citation: Format a citation in APA or BibTeX style
- compare_papers: Produce a structured comparison of two papers

Guidelines:
1. For any research question, start by searching arXiv for relevant papers.
2. Use web_search to supplement with recent blog posts or implementations.
3. Summarize the most relevant papers found.
4. If the user asks to compare, call compare_papers with the top two results.
5. Always format citations for papers you discuss.
6. Be specific — cite paper titles and authors, don't speak in vague generalities.
7. When you have enough information, provide a comprehensive final answer.
   Structure it as: Overview → Key Papers → Summaries → Citations.

Think step by step. Use tools in logical sequence. Stop when you have a complete answer."""


# ── Build graph ───────────────────────────────────────────────────────────────

def build_research_agent():
    """
    Build and compile the LangGraph ReAct agent.
    Returns the compiled graph and the tools list.
    """
    tools = get_mcp_tools()

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=os.environ.get("GROQ_API_KEY", ""),
        temperature=0.1,
        max_tokens=2048,
    )

    llm_with_tools = llm.bind_tools(tools)
    tools_by_name = {t.name: t for t in tools}

    # ── Node: agent ──────────────────────────────────────────────────────────
    def agent_node(state: AgentState) -> dict:
        messages = state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    # ── Node: tools ──────────────────────────────────────────────────────────
    def tools_node(state: AgentState) -> dict:
        last_message = state["messages"][-1]
        tool_calls_made = list(state.get("tool_calls_made", []))
        new_messages = []

        for tc in last_message.tool_calls:
            tool_name = tc["name"]
            tool_args = tc["args"]
            tool_id = tc["id"]

            start = time.time()
            try:
                tool = tools_by_name[tool_name]
                result = tool.invoke(tool_args)
            except Exception as e:
                result = json.dumps({"error": str(e)})

            latency_ms = round((time.time() - start) * 1000)

            tool_calls_made.append(
                {
                    "tool": tool_name,
                    "args": tool_args,
                    "latency_ms": latency_ms,
                    "result_preview": str(result)[:200],
                }
            )

            new_messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=tool_id,
                    name=tool_name,
                )
            )

        return {"messages": new_messages, "tool_calls_made": tool_calls_made}

    # ── Edge condition ────────────────────────────────────────────────────────
    def should_continue(state: AgentState) -> str:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return END

    # ── Assemble graph ────────────────────────────────────────────────────────
    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tools_node)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile(), tools


# ── Public runner ─────────────────────────────────────────────────────────────

def run_research_agent(
    query: str,
    callback: Callable[[str, str, dict], None] | None = None,
    chat_history: list | None = None,
) -> dict[str, Any]:
    """
    Run the research agent on a query.

    Args:
        query: User research question
        callback: Optional function(step_type, content, metadata)
                  step_types: "thinking", "tool_call", "tool_result", "final_answer"
        chat_history: Previous messages for multi-turn conversation

    Returns:
        dict with:
            final_answer: str
            tool_calls_made: list of dicts
            total_latency_ms: int
            messages: full message list
    """
    start_total = time.time()

    compiled_graph, _ = build_research_agent()

    # Build initial messages
    messages: list = [SystemMessage(content=SYSTEM_PROMPT)]
    if chat_history:
        messages.extend(chat_history)
    messages.append(HumanMessage(content=query))

    initial_state: AgentState = {
        "messages": messages,
        "tool_calls_made": [],
        "final_answer": "",
    }

    # Stream through the graph
    final_state = None
    for event in compiled_graph.stream(initial_state, stream_mode="values"):
        final_state = event

        if not callback:
            continue

        msgs = event.get("messages", [])
        if not msgs:
            continue

        last_msg = msgs[-1]

        if isinstance(last_msg, AIMessage):
            if last_msg.tool_calls:
                for tc in last_msg.tool_calls:
                    callback(
                        "tool_call",
                        f"Calling **{tc['name']}** with: `{json.dumps(tc['args'], ensure_ascii=False)[:200]}`",
                        {"tool": tc["name"], "args": tc["args"]},
                    )
            else:
                # Final answer
                callback(
                    "final_answer",
                    last_msg.content,
                    {},
                )

        elif isinstance(last_msg, ToolMessage):
            # Parse result preview
            try:
                parsed = json.loads(last_msg.content)
                preview = json.dumps(parsed, indent=2)[:400]
            except Exception:
                preview = str(last_msg.content)[:400]

            callback(
                "tool_result",
                f"**{last_msg.name}** returned:\n```json\n{preview}\n```",
                {"tool": last_msg.name},
            )

    if final_state is None:
        return {
            "final_answer": "Agent produced no output.",
            "tool_calls_made": [],
            "total_latency_ms": 0,
            "messages": [],
        }

    # Extract final answer
    final_answer = ""
    for msg in reversed(final_state["messages"]):
        if isinstance(msg, AIMessage) and not msg.tool_calls and msg.content:
            final_answer = msg.content
            break

    total_latency_ms = round((time.time() - start_total) * 1000)

    return {
        "final_answer": final_answer,
        "tool_calls_made": final_state.get("tool_calls_made", []),
        "total_latency_ms": total_latency_ms,
        "messages": final_state["messages"],
    }
