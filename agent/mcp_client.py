"""
MCP Research Assistant — Final Clean Version
Light theme, 2-col layout (no sidebar), fixed navbar
"""

import json
import os
from pathlib import Path
from threading import Thread
from queue import Queue, Empty

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

for k, v in {
    "messages": [], "total_queries": 0, "total_tool_calls": 0,
    "latencies": [], "running": False, "query_input": "", "memory_loaded": False,
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

MEMORY_FILE = Path("chat_memory.json")

def save_memory():
    MEMORY_FILE.write_text(json.dumps({
        "messages": st.session_state.messages,
        "total_queries": st.session_state.total_queries,
        "total_tool_calls": st.session_state.total_tool_calls,
        "latencies": st.session_state.latencies,
    }, ensure_ascii=False, indent=2))

if not st.session_state.memory_loaded:
    st.session_state.memory_loaded = True
    if MEMORY_FILE.exists():
        try:
            data = json.loads(MEMORY_FILE.read_text())
            if not st.session_state.messages:
                st.session_state.messages         = data.get("messages", [])
                st.session_state.total_queries    = data.get("total_queries", 0)
                st.session_state.total_tool_calls = data.get("total_tool_calls", 0)
                st.session_state.latencies        = data.get("latencies", [])
        except Exception:
            pass

st.set_page_config(
    page_title="MCP Research Assistant",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

avg_lat     = (sum(st.session_state.latencies)/len(st.session_state.latencies)/1000) if st.session_state.latencies else None
best_lat    = (min(st.session_state.latencies)/1000) if st.session_state.latencies else None
saved_count = len([m for m in st.session_state.messages if m["role"] == "user"])
keys_set    = bool(os.environ.get("GROQ_API_KEY") and os.environ.get("TAVILY_API_KEY"))

st.markdown(f"""
<style>
#MainMenu, footer, header {{ visibility: hidden; }}
[data-testid="stSidebar"] {{ display: none !important; }}
[data-testid="collapsedControl"] {{ display: none !important; }}
[data-testid="stToolbar"] {{ display: none !important; }}
[data-testid="stDecoration"] {{ display: none !important; }}

.stApp {{ background: #f0f2f8 !important; }}
.main .block-container {{
    padding-top: 70px !important;
    padding-left: 10px !important;
    padding-right: 10px !important;
    padding-bottom: 1rem !important;
    max-width: 100% !important;
}}

/* Fixed navbar */
.topnav {{
    position: fixed; top: 0; left: 0; right: 0; height: 58px;
    background: #1a2040;
    display: flex; align-items: center; justify-content: center;
    padding: 0 20px; z-index: 99999;
}}
.tnav-title {{ font-size: 28px; font-weight: 800; color: #fff; letter-spacing: -0.5px; text-align: center; line-height: 1.2; }}
.tnav-sub   {{ font-size: 11px; color: #6a7aaa; text-align: center; margin-top: 1px; }}
.tnav-badges {{ position: absolute; right: 20px; top: 50%; transform: translateY(-50%); display: flex; gap: 6px; }}
.tnav-badge  {{ background: #252e55; border: 1px solid #3a4470; border-radius: 10px; padding: 3px 9px; font-size: 10px; color: #7a8ac0; }}

/* Left column sticky — stays put while chat scrolls */
[data-testid="stHorizontalBlock"] > [data-testid="column"]:first-child {{
    position: sticky !important;
    top: 66px !important;
    height: fit-content !important;
    align-self: flex-start !important;
}}

/* Left panel */
.left-panel {{
    background: #ffffff;
    border: 1px solid #d8ddf0;
    border-radius: 12px;
    padding: 16px;
}}
.sec-label {{
    font-size: 10px; font-weight: 700; color: #8090c0;
    text-transform: uppercase; letter-spacing: .1em;
    margin-bottom: 7px; padding-bottom: 5px;
    border-bottom: 1px solid #e0e4f0; display: block;
}}
.pdiv {{ border: none; border-top: 1px solid #e0e4f0; margin: 10px 0; display: block; }}

.stat-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5px; }}
.stat-box  {{ background: #f5f6fc; border: 1px solid #d8ddf0; border-radius: 8px; padding: 8px; text-align: center; }}
.stat-val  {{ font-size: 15px; font-weight: 700; color: #2a4aae; }}
.stat-lbl  {{ font-size: 9px; color: #8090c0; margin-top: 1px; }}
.mem-file  {{ font-size: 10px; color: #6a7aaa; margin-top: 6px; line-height: 1.5; }}

/* Chat bubbles */
.u-lbl  {{ font-size: 10px; color: #6a7aaa; margin: 8px 0 2px 32px; }}
.a-lbl  {{ font-size: 10px; color: #2a8a5a; margin: 8px 0 2px 0; }}
.ububble {{
    background: #2a4aae; border-radius: 12px 12px 2px 12px;
    padding: 9px 13px; font-size: 13px; color: #fff;
    display: inline-block; max-width: 80%;
    margin-left: 32px; line-height: 1.5; margin-bottom: 4px;
}}
.abubble {{
    background: #fff; border: 1px solid #d8ddf0;
    border-radius: 2px 12px 12px 12px;
    padding: 11px 14px; font-size: 13px; color: #2a3050;
    margin-right: 10px; line-height: 1.65; margin-bottom: 4px;
}}
.tstep   {{ border-left: 3px solid #4a6adf; background: #eef0fb; border-radius: 0 5px 5px 0; padding: 4px 10px; margin: 2px 0; font-size: 11px; font-family: monospace; color: #1a2a6a; }}
.tresult {{ border-left: 3px solid #2a9a5a; background: #eef8f2; border-radius: 0 5px 5px 0; padding: 4px 10px; margin: 2px 0; font-size: 11px; font-family: monospace; color: #1a5a3a; }}
.m-box   {{ background: #eef0f8; border: 1px solid #d8ddf0; border-radius: 6px; padding: 5px; text-align: center; }}
.m-val   {{ font-size: 13px; font-weight: 700; color: #2a4aae; }}
.m-lbl   {{ font-size: 9px; color: #8090b0; margin-top: 1px; }}
.m-warn  {{ color: #b85a10 !important; }}

.empty-state {{ text-align:center; padding:5rem 2rem; }}
.empty-icon  {{ font-size:3rem; margin-bottom:1rem; }}
.empty-title {{ font-size:1.1rem; color:#4a5a80; font-weight:600; margin-bottom:8px; }}
.empty-sub   {{ font-size:12px; color:#7080a0; line-height:1.6; }}

/* Expander black text */
.streamlit-expanderHeader {{
    background: #eef0f8 !important; border: 1px solid #d8ddf0 !important;
    border-radius: 6px !important; font-size: 12px !important; color: #111 !important; font-weight: 600 !important;
}}
.streamlit-expanderHeader p, .streamlit-expanderHeader span {{ color: #111 !important; }}

/* Inputs */
.stTextInput input {{
    background: #f5f6fc !important; border: 1px solid #d0d4e8 !important;
    color: #3a4470 !important; border-radius: 6px !important; font-size: 12px !important;
}}
.stTextArea textarea {{
    background: #fff !important; border: 2px solid #4a6adf !important;
    border-radius: 8px !important; color: #111 !important; font-size: 13px !important; resize: none !important;
}}
.stTextArea textarea::placeholder {{ color: #9090b0 !important; }}
.stTextInput label, .stTextArea label {{ display: none !important; }}

/* Left col buttons */
[data-testid="column"]:first-child div[data-testid="stButton"] > button {{
    background: #f5f6fc !important; border: 1px solid #d0d4e8 !important;
    color: #4a5a8a !important; border-radius: 6px !important;
    font-size: 11px !important; padding: 5px 8px !important;
    width: 100% !important; text-align: left !important; margin-bottom: 2px !important;
}}
[data-testid="column"]:first-child div[data-testid="stButton"] > button:hover {{
    border-color: #4a6adf !important; color: #2a4aae !important;
}}

/* Primary button */
div[data-testid="stButton"] > button[kind="primary"] {{
    background: #2a4aae !important; border: none !important;
    color: white !important; font-size: 14px !important;
    font-weight: 700 !important; border-radius: 8px !important; padding: 10px !important;
}}
div[data-testid="stButton"] > button[kind="primary"]:hover {{ background: #3a5abe !important; }}

[data-testid="column"] {{ padding: 0 5px !important; }}
hr {{ border-color: #d8ddf0 !important; margin: 8px 0 !important; }}
</style>

<div class="topnav">
  <div>
    <div class="tnav-title">🔬 MCP Research Assistant</div>
    <div class="tnav-sub">Custom MCP Server &nbsp;·&nbsp; LangGraph ReAct &nbsp;·&nbsp; Groq LLaMA 3.3-70B &nbsp;·&nbsp; Persistent Memory</div>
  </div>
  <div class="tnav-badges">
    <span class="tnav-badge">{"✅ Keys ready" if keys_set else "⚠️ Keys needed"}</span>
    <span class="tnav-badge">💾 {saved_count} saved</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ── 2 columns ─────────────────────────────────────────────────────────────────
left_col, center_col = st.columns([1, 3.8], gap="medium")

# ══ LEFT ══════════════════════════════════════════════════════════════════════
with left_col:
    st.markdown('<div class="left-panel">', unsafe_allow_html=True)

    # API Keys
    st.markdown('<span class="sec-label">🔑 API Keys</span>', unsafe_allow_html=True)
    groq_key = st.text_input("g", type="password",
        value=os.environ.get("GROQ_API_KEY",""), placeholder="Groq — gsk_...", key="groq_input")
    tavily_key = st.text_input("t", type="password",
        value=os.environ.get("TAVILY_API_KEY",""), placeholder="Tavily — tvly-...", key="tavily_input")
    if groq_key:   os.environ["GROQ_API_KEY"]  = groq_key
    if tavily_key: os.environ["TAVILY_API_KEY"] = tavily_key
    keys_ok = bool(groq_key and tavily_key)
    if keys_ok:
        st.markdown('<p style="color:#1a8a52;font-size:11px;margin:2px 0 4px">✅ Ready</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p style="color:#c47a2a;font-size:11px;margin:2px 0 4px">⚠️ Keys needed</p>', unsafe_allow_html=True)

    # Stats
    st.markdown('<span class="pdiv"></span><span class="sec-label">📊 Session Stats</span>', unsafe_allow_html=True)
    st.markdown(f"""<div class="stat-grid">
      <div class="stat-box"><div class="stat-val">{st.session_state.total_queries}</div><div class="stat-lbl">Queries</div></div>
      <div class="stat-box"><div class="stat-val">{st.session_state.total_tool_calls}</div><div class="stat-lbl">Tool Calls</div></div>
      <div class="stat-box"><div class="stat-val">{f"{avg_lat:.1f}s" if avg_lat else "—"}</div><div class="stat-lbl">Avg Latency</div></div>
      <div class="stat-box"><div class="stat-val">{f"{best_lat:.1f}s" if best_lat else "—"}</div><div class="stat-lbl">Best</div></div>
    </div>""", unsafe_allow_html=True)

    # Memory
    st.markdown('<span class="pdiv"></span><span class="sec-label">🧠 Memory</span>', unsafe_allow_html=True)
    user_msgs = [(i, m) for i, m in enumerate(st.session_state.messages) if m["role"] == "user"]
    if not user_msgs:
        st.markdown('<p style="font-size:11px;color:#9090b0;margin:4px 0;">No history yet.<br>Saves automatically.</p>', unsafe_allow_html=True)
    else:
        for idx, (_, msg) in enumerate(reversed(user_msgs[-6:])):
            turn  = len(user_msgs) - idx
            short = msg["content"][:28] + "…" if len(msg["content"]) > 28 else msg["content"]
            if st.button(f"#{turn} {short}", key=f"mem_{turn}", use_container_width=True):
                st.session_state.query_input = msg["content"]
                st.rerun()

    if MEMORY_FILE.exists():
        size_kb = MEMORY_FILE.stat().st_size / 1024
        st.markdown(f'<div class="mem-file">💾 chat_memory.json<br>{size_kb:.1f} KB · {len(st.session_state.messages)} msgs</div>', unsafe_allow_html=True)

    st.markdown('<span class="pdiv"></span>', unsafe_allow_html=True)
    if st.button("🗑️ Clear Chat", key="clear_btn", use_container_width=True):
        st.session_state.messages = []
        st.session_state.total_queries = 0
        st.session_state.total_tool_calls = 0
        st.session_state.latencies = []
        st.session_state.query_input = ""
        if MEMORY_FILE.exists(): MEMORY_FILE.unlink()
        st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

# ══ CENTER ════════════════════════════════════════════════════════════════════
with center_col:
    if not st.session_state.messages:
        st.markdown("""<div class="empty-state">
          <div class="empty-icon">🔬</div>
          <div class="empty-title">Start a research conversation</div>
          <div class="empty-sub">Ask about any AI/ML topic.<br>
          Search papers · Summarize · Compare · Cite<br>
          Your full conversation is saved automatically.</div>
        </div>""", unsafe_allow_html=True)
    else:
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                st.markdown('<div class="u-lbl">You</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="ububble">{msg["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="a-lbl">🤖 Research Assistant</div>', unsafe_allow_html=True)
                steps = msg.get("steps", [])
                if steps:
                    with st.expander(f"🔍 Agent Reasoning — {len(steps)} steps", expanded=False):
                        for s in steps:
                            if s["type"] == "tool_call":
                                st.markdown(f'<div class="tstep">⚡ {s["content"]}</div>', unsafe_allow_html=True)
                            elif s["type"] == "tool_result":
                                st.markdown(f'<div class="tresult">✅ {s["content"][:400]}</div>', unsafe_allow_html=True)
                metrics = msg.get("metrics", {})
                if metrics:
                    lat = metrics.get("latency_s", 0)
                    mc  = st.columns(4)
                    mc[0].markdown(f'<div class="m-box"><div class="m-val">{metrics.get("tool_calls",0)}</div><div class="m-lbl">Tool Calls</div></div>', unsafe_allow_html=True)
                    mc[1].markdown(f'<div class="m-box"><div class="m-val {"m-warn" if lat>20 else ""}">{lat:.1f}s</div><div class="m-lbl">Latency</div></div>', unsafe_allow_html=True)
                    mc[2].markdown(f'<div class="m-box"><div class="m-val">{metrics.get("papers_found",0)}</div><div class="m-lbl">Papers</div></div>', unsafe_allow_html=True)
                    mc[3].markdown(f'<div class="m-box"><div class="m-val">{metrics.get("tools_used","—")}</div><div class="m-lbl">Tools</div></div>', unsafe_allow_html=True)
                st.markdown(f'<div class="abubble">{msg["content"]}</div>', unsafe_allow_html=True)

    st.markdown("---")
    query = st.text_area("q", value=st.session_state.query_input,
        placeholder="Ask anything — 'Compare LoRA vs QLoRA', follow up on previous results...",
        height=68, label_visibility="collapsed",
        key="main_query_box", disabled=st.session_state.running)

    b1, b2 = st.columns([6, 0.6])
    with b1:
        research_clicked = st.button(
            "🔬 Research" if not st.session_state.running else "⏳ Researching...",
            use_container_width=True, disabled=st.session_state.running or not keys_ok,
            type="primary", key="research_btn")
    with b2:
        st.markdown(f'<div style="text-align:center;padding:9px 0;font-size:11px;color:#4a6adf;font-weight:600;">💾 {saved_count}</div>', unsafe_allow_html=True)

# ══ AGENT ═════════════════════════════════════════════════════════════════════
if research_clicked and query.strip() and keys_ok and not st.session_state.running:
    from agent.research_agent import run_research_agent

    current_query = query.strip()
    st.session_state.query_input = ""
    st.session_state.messages.append({"role": "user", "content": current_query})
    st.session_state.running = True
    st.session_state.total_queries += 1
    save_memory()

    with center_col:
        status_ph = st.empty()
        steps_ph  = st.empty()

    collected_steps = []
    step_queue: Queue = Queue()

    def step_callback(step_type, content, metadata):
        step_queue.put({"type": step_type, "content": content, "metadata": metadata})

    result_holder = {}

    from langchain_core.messages import HumanMessage, AIMessage
    _history = []
    for m in st.session_state.messages[:-1]:
        if m["role"] == "user": _history.append(HumanMessage(content=m["content"]))
        else:                   _history.append(AIMessage(content=m["content"]))

    def agent_thread():
        try:
            result = run_research_agent(query=current_query, callback=step_callback, chat_history=_history or None)
            result_holder.update(result)
        except Exception as e:
            result_holder["final_answer"] = f"❌ Error: {e}"
        finally:
            step_queue.put(None)

    t = Thread(target=agent_thread, daemon=True)
    t.start()

    with center_col:
        status_ph.info("🔄 Agent working — searching and reasoning...")

    while True:
        try:
            step = step_queue.get(timeout=0.5)
        except Empty:
            continue
        if step is None:
            break
        collected_steps.append(step)
        with center_col:
            with steps_ph.container():
                for s in collected_steps[-5:]:
                    if s["type"] == "tool_call":
                        st.markdown(f'<div class="tstep">⚡ {s["content"]}</div>', unsafe_allow_html=True)
                    elif s["type"] == "tool_result":
                        st.markdown(f'<div class="tresult">✅ {s["content"][:280]}</div>', unsafe_allow_html=True)
                    elif s["type"] == "final_answer":
                        st.markdown("**✨ Finalizing...**")

    t.join()
    with center_col:
        status_ph.empty()
        steps_ph.empty()

    final_answer = result_holder.get("final_answer", "No answer returned.")
    tool_calls   = result_holder.get("tool_calls_made", [])
    latency_ms   = result_holder.get("total_latency_ms", 0)
    papers_found = 0
    tools_used   = set()
    for tc in tool_calls:
        tools_used.add(tc.get("tool",""))
        try: papers_found += json.loads(tc.get("result_preview","")).get("count",0)
        except: pass

    st.session_state.total_tool_calls += len(tool_calls)
    st.session_state.latencies.append(latency_ms)
    st.session_state.messages.append({
        "role": "assistant", "content": final_answer, "steps": collected_steps,
        "metrics": {"tool_calls": len(tool_calls), "latency_s": latency_ms/1000,
                    "papers_found": papers_found, "tools_used": len(tools_used)},
    })
    st.session_state.running = False
    save_memory()
    st.rerun()