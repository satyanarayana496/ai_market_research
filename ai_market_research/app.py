"""
app.py – AI Market Research Agent
Premium Streamlit frontend with live agent activity log.

Run: streamlit run app.py
"""
import time
import uuid
from datetime import datetime

import httpx
import streamlit as st

# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="AI Market Research Agent",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_BASE = "http://localhost:8000"

# ── Custom CSS – dark professional theme ─────────────────────────────────────
st.markdown("""
<style>
/* ── Google Fonts ── */
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&family=Fraunces:ital,wght@0,300;0,600;1,300&display=swap');

/* ── Root palette ── */
:root {
    --bg-primary:   #0b0f1a;
    --bg-card:      #111827;
    --bg-elevated:  #1a2235;
    --accent:       #6366f1;
    --accent-glow:  rgba(99,102,241,0.18);
    --accent-2:     #22d3ee;
    --success:      #10b981;
    --warning:      #f59e0b;
    --danger:       #ef4444;
    --text-primary: #f1f5f9;
    --text-muted:   #94a3b8;
    --border:       rgba(255,255,255,0.07);
}

/* ── Global reset ── */
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
    background-color: var(--bg-primary) !important;
    font-family: 'DM Sans', sans-serif;
    color: var(--text-primary);
}

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header, [data-testid="stDecoration"],
[data-testid="stToolbar"] { visibility: hidden !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--bg-card) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * { color: var(--text-primary) !important; }
[data-testid="stSidebar"] .stTextInput input,
[data-testid="stSidebar"] .stSelectbox select {
    background: var(--bg-elevated) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-primary) !important;
    border-radius: 8px !important;
}

/* ── Main content ── */
[data-testid="stMain"], .main .block-container {
    background: var(--bg-primary) !important;
    padding-top: 1.5rem !important;
    max-width: 1200px;
}

/* ── Typography ── */
h1 { font-family: 'Fraunces', serif !important; font-weight: 300 !important;
     letter-spacing: -0.5px !important; }
h2, h3 { font-family: 'DM Sans', sans-serif !important; font-weight: 500 !important; }

/* ── Cards ── */
.mr-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 24px 28px;
    margin-bottom: 20px;
}
.mr-card-accent {
    border-color: var(--accent);
    box-shadow: 0 0 24px var(--accent-glow);
}

/* ── Metric tiles ── */
.metric-row { display: flex; gap: 16px; margin: 20px 0; }
.metric-tile {
    flex: 1;
    background: var(--bg-elevated);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px 20px;
    text-align: center;
}
.metric-tile .val {
    font-size: 28px; font-weight: 600; color: var(--accent);
    font-family: 'DM Mono', monospace; display: block;
}
.metric-tile .lbl {
    font-size: 12px; color: var(--text-muted);
    text-transform: uppercase; letter-spacing: 0.8px; margin-top: 4px;
}

/* ── Agent log ── */
.log-container {
    background: #060d1a;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 20px;
    height: 340px;
    overflow-y: auto;
    font-family: 'DM Mono', monospace;
    font-size: 12.5px;
}
.log-line { padding: 3px 0; line-height: 1.6; border-bottom: 1px solid rgba(255,255,255,0.03); }
.log-line.info    { color: #a5b4fc; }
.log-line.success { color: var(--success); }
.log-line.warning { color: var(--warning); }
.log-line.error   { color: var(--danger); }
.log-line.agent   { color: var(--accent-2); }

/* ── Agent status badges ── */
.agent-row { display: flex; gap: 12px; margin: 16px 0; }
.agent-badge {
    flex: 1; padding: 14px 16px; border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--bg-elevated);
    text-align: center; transition: all 0.3s;
}
.agent-badge.active {
    border-color: var(--accent);
    background: var(--accent-glow);
    box-shadow: 0 0 16px var(--accent-glow);
}
.agent-badge.done { border-color: var(--success); background: rgba(16,185,129,0.1); }
.agent-badge .icon  { font-size: 22px; display: block; margin-bottom: 6px; }
.agent-badge .name  { font-size: 12px; font-weight: 600; color: var(--text-primary); }
.agent-badge .role  { font-size: 11px; color: var(--text-muted); margin-top: 2px; }

/* ── Progress bar ── */
.progress-track {
    background: var(--bg-elevated);
    border-radius: 99px; height: 6px; margin: 12px 0; overflow: hidden;
}
.progress-fill {
    height: 100%; border-radius: 99px;
    background: linear-gradient(90deg, var(--accent), var(--accent-2));
    transition: width 0.5s ease;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, var(--accent), #818cf8) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 15px !important;
    padding: 12px 28px !important;
    width: 100% !important;
    transition: all 0.2s !important;
    box-shadow: 0 4px 20px var(--accent-glow) !important;
}
.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 28px var(--accent-glow) !important;
}

/* ── Text inputs ── */
.stTextInput input, .stTextArea textarea, .stSelectbox select {
    background: var(--bg-elevated) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    color: var(--text-primary) !important;
    font-family: 'DM Sans', sans-serif !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px var(--accent-glow) !important;
}

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    background: var(--bg-elevated) !important;
    border: 2px dashed var(--border) !important;
    border-radius: 12px !important;
    padding: 16px !important;
}

/* ── Report viewer ── */
.report-viewer {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 36px 40px;
    line-height: 1.8;
}
.report-viewer h1 { font-size: 26px; color: #e2e8f0; border-bottom: 1px solid var(--border); padding-bottom: 12px; }
.report-viewer h2 { font-size: 19px; color: #c7d2fe; margin-top: 28px; }
.report-viewer h3 { font-size: 15px; color: var(--accent-2); }
.report-viewer p  { color: #cbd5e1; }
.report-viewer table { width: 100%; border-collapse: collapse; margin: 16px 0; }
.report-viewer th { background: var(--bg-elevated); color: var(--accent); padding: 10px 14px; font-size: 13px; }
.report-viewer td { padding: 9px 14px; border-bottom: 1px solid var(--border); color: #cbd5e1; font-size: 13px; }
.report-viewer code { background: var(--bg-elevated); padding: 2px 6px; border-radius: 4px;
                      font-family: 'DM Mono', monospace; font-size: 13px; color: var(--accent-2); }

/* ── Tab styling ── */
.stTabs [data-baseweb="tab-list"] {
    background: var(--bg-card) !important;
    border-radius: 10px !important;
    gap: 4px !important;
    padding: 4px !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    color: var(--text-muted) !important;
    border-radius: 8px !important;
    font-family: 'DM Sans', sans-serif !important;
}
.stTabs [aria-selected="true"] {
    background: var(--accent) !important;
    color: white !important;
}

/* ── SWOT grid ── */
.swot-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 16px 0; }
.swot-cell { background: var(--bg-elevated); border-radius: 10px; padding: 16px; border: 1px solid var(--border); }
.swot-cell h4 { font-size: 12px; text-transform: uppercase; letter-spacing: 0.8px; margin: 0 0 10px; }
.swot-cell ul { margin: 0; padding-left: 18px; }
.swot-cell li { font-size: 13px; color: #cbd5e1; margin-bottom: 5px; line-height: 1.5; }
.swot-s h4 { color: var(--success); }
.swot-w h4 { color: var(--danger); }
.swot-o h4 { color: var(--accent); }
.swot-t h4 { color: var(--warning); }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: var(--bg-primary); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 99px; }

/* ── Dividers ── */
hr { border-color: var(--border) !important; }

/* ── Label colors ── */
label, .stMarkdown p { color: var(--text-muted) !important; }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "task_id" not in st.session_state:
    st.session_state.task_id = None
if "logs" not in st.session_state:
    st.session_state.logs = []
if "report" not in st.session_state:
    st.session_state.report = None
if "status" not in st.session_state:
    st.session_state.status = "idle"  # idle | running | done | error
if "agent_states" not in st.session_state:
    st.session_state.agent_states = {"researcher": "idle", "analyst": "idle", "writer": "idle"}
if "docs_uploaded" not in st.session_state:
    st.session_state.docs_uploaded = []
if "start_time" not in st.session_state:
    st.session_state.start_time = None


# ── Helpers ───────────────────────────────────────────────────────────────────
def _classify_log(msg: str) -> str:
    m = msg.lower()
    if any(x in m for x in ["✅", "success", "completed", "done"]):
        return "success"
    if any(x in m for x in ["⚠️", "warn", "email failed"]):
        return "warning"
    if any(x in m for x in ["💥", "error", "failed", "exception"]):
        return "error"
    if any(x in m for x in ["agent", "🔬", "analyst", "writer", "researcher"]):
        return "agent"
    return "info"


def _detect_agent_from_log(msg: str) -> None:
    m = msg.lower()
    if "researcher" in m or "🔬" in m or "researching" in m or "searching" in m:
        st.session_state.agent_states = {"researcher": "active", "analyst": "idle", "writer": "idle"}
    elif "analyst" in m or "analysing" in m or "swot" in m or "metrics" in m:
        st.session_state.agent_states = {"researcher": "done", "analyst": "active", "writer": "idle"}
    elif "writer" in m or "writing" in m or "report" in m or "draft" in m:
        st.session_state.agent_states = {"researcher": "done", "analyst": "done", "writer": "active"}
    elif "✅" in msg and "agents completed" in m:
        st.session_state.agent_states = {"researcher": "done", "analyst": "done", "writer": "done"}


def _progress_pct() -> int:
    logs = st.session_state.logs
    if not logs:
        return 0
    done = sum(1 for s in st.session_state.agent_states.values() if s == "done")
    active = sum(1 for s in st.session_state.agent_states.values() if s == "active")
    return min(95, done * 30 + active * 15 + len(logs))


def _check_api() -> bool:
    try:
        r = httpx.get(f"{API_BASE}/health", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


def _elapsed() -> str:
    if not st.session_state.start_time:
        return ""
    secs = int(time.time() - st.session_state.start_time)
    return f"{secs // 60}m {secs % 60}s"


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 8px 0 24px">
        <div style="font-size:26px;font-weight:300;font-family:'Fraunces',serif;
                    color:#f1f5f9;letter-spacing:-0.5px">
            📊 Research<span style="color:#6366f1">AI</span>
        </div>
        <div style="font-size:12px;color:#64748b;margin-top:4px">
            Powered by CrewAI + LangChain
        </div>
    </div>
    """, unsafe_allow_html=True)

    # API status
    api_ok = _check_api()
    status_color = "#10b981" if api_ok else "#ef4444"
    status_text = "API Connected" if api_ok else "API Offline"
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:8px;padding:10px 14px;
                background:rgba(255,255,255,0.04);border-radius:8px;margin-bottom:20px">
        <span style="width:8px;height:8px;border-radius:50%;
                     background:{status_color};display:inline-block"></span>
        <span style="font-size:12px;color:{status_color}">{status_text}</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### ⚙️ Configuration")
    provider = st.selectbox("LLM Provider", ["Anthropic (Claude)", "OpenAI (GPT-4o)"],
                            help="Set in .env file")
    st.markdown("### 📁 Upload Documents")
    st.markdown('<p style="font-size:12px;color:#64748b">Upload PDFs/DOCX for RAG context</p>',
                unsafe_allow_html=True)
    uploaded_files = st.file_uploader(
        "Company docs",
        type=["pdf", "docx", "csv", "txt"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded_files:
        for f in uploaded_files:
            if f.name not in st.session_state.docs_uploaded:
                if api_ok:
                    with st.spinner(f"Ingesting {f.name}…"):
                        try:
                            resp = httpx.post(
                                f"{API_BASE}/documents",
                                files={"file": (f.name, f.getvalue(), f.type)},
                                data={"session_id": st.session_state.session_id},
                                timeout=30,
                            )
                            if resp.status_code == 200:
                                st.session_state.docs_uploaded.append(f.name)
                                st.success(f"✅ {f.name} ingested")
                        except Exception as e:
                            st.error(f"Upload failed: {e}")

    if st.session_state.docs_uploaded:
        st.markdown("**Ingested:**")
        for d in st.session_state.docs_uploaded:
            st.markdown(f"<span style='font-size:12px;color:#10b981'>📄 {d}</span>",
                        unsafe_allow_html=True)

    st.divider()

    # Session info
    st.markdown(f"""
    <div style="font-size:11px;color:#475569">
        <div>Session: <code style="font-size:10px;color:#6366f1">{st.session_state.session_id[:16]}…</code></div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("🔄 New Session", use_container_width=True):
        for k in ["session_id","task_id","logs","report","status","agent_states","docs_uploaded","start_time"]:
            del st.session_state[k]
        st.rerun()


# ── Main layout ───────────────────────────────────────────────────────────────
st.markdown("""
<div style="margin-bottom:28px">
    <h1 style="font-size:34px;margin:0;font-weight:300;color:#f1f5f9">
        AI Market Research <span style="color:#6366f1">Agent</span>
    </h1>
    <p style="color:#64748b;margin:6px 0 0;font-size:15px">
        Multi-agent system · Web scraping · SWOT analysis · Professional reports
    </p>
</div>
""", unsafe_allow_html=True)

tab_research, tab_live, tab_report, tab_history = st.tabs(
    ["🔍 Research", "🤖 Live Activity", "📄 Report", "📚 History"]
)

# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 – Research Input
# ─────────────────────────────────────────────────────────────────────────────
with tab_research:
    col_form, col_tips = st.columns([3, 2], gap="large")

    with col_form:
        st.markdown('<div class="mr-card">', unsafe_allow_html=True)
        st.markdown("### 🎯 Research Topic")

        topic = st.text_area(
            "What would you like researched?",
            placeholder="e.g., Analyze the current trends and competitive landscape "
                        "in the electric vehicle market for 2025…",
            height=110,
            key="topic_input",
        )

        col_email, col_depth = st.columns(2)
        with col_email:
            email = st.text_input(
                "📧 Your email",
                placeholder="you@company.com",
                key="email_input",
            )
        with col_depth:
            depth = st.selectbox(
                "Research depth",
                ["Standard (2–3 min)", "Deep (4–5 min)", "Quick (1 min)"],
            )

        # Example topics
        st.markdown('<p style="font-size:12px;color:#64748b;margin-top:12px">Quick examples:</p>',
                    unsafe_allow_html=True)
        ex_cols = st.columns(3)
        examples = [
            "EV market trends 2025",
            "AI SaaS competitive landscape",
            "Fintech payments disruption",
        ]
        for i, ex in enumerate(examples):
            if ex_cols[i].button(ex, key=f"ex_{i}", use_container_width=True):
                st.session_state.topic_input = ex

        st.markdown("<br/>", unsafe_allow_html=True)
        can_run = bool(topic and topic.strip() and email and "@" in email and api_ok)

        if st.button("🚀 Start Research", disabled=not can_run, use_container_width=True):
            st.session_state.logs = []
            st.session_state.report = None
            st.session_state.status = "running"
            st.session_state.start_time = time.time()
            st.session_state.agent_states = {"researcher": "idle", "analyst": "idle", "writer": "idle"}

            try:
                resp = httpx.post(
                    f"{API_BASE}/research",
                    json={
                        "topic": topic.strip(),
                        "email": email.strip(),
                        "session_id": st.session_state.session_id,
                    },
                    timeout=10,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    st.session_state.task_id = data["task_id"]
                    st.success(f"✅ Research job started! Task: `{data['task_id'][:16]}…`")
                    st.info("👉 Switch to the **Live Activity** tab to watch the agents work.")
                else:
                    st.error(f"API error: {resp.text}")
                    st.session_state.status = "error"
            except Exception as e:
                st.error(f"Connection error: {e}")
                st.session_state.status = "error"

        if not api_ok:
            st.warning("⚠️ API is offline. Start the FastAPI server first: `uvicorn api.main:app --port 8000`")

        st.markdown('</div>', unsafe_allow_html=True)

    with col_tips:
        st.markdown('<div class="mr-card">', unsafe_allow_html=True)
        st.markdown("### 💡 How It Works")
        agents_info = [
            ("🔬", "Researcher", "Scrapes the web, gathers data from 8+ sources using Tavily AI Search"),
            ("📊", "Analyst", "Builds SWOT matrix, extracts key metrics, verifies math precisely"),
            ("✍️", "Writer", "Produces a polished 800+ word report with tables and recommendations"),
        ]
        for icon, name, desc in agents_info:
            st.markdown(f"""
            <div style="display:flex;gap:12px;padding:12px 0;
                        border-bottom:1px solid rgba(255,255,255,0.05)">
                <span style="font-size:22px;width:32px">{icon}</span>
                <div>
                    <div style="font-weight:600;font-size:13px;color:#e2e8f0">{name}</div>
                    <div style="font-size:12px;color:#64748b;margin-top:3px">{desc}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("""
        <div style="margin-top:16px;padding:12px;background:rgba(99,102,241,0.1);
                    border-radius:8px;border:1px solid rgba(99,102,241,0.3)">
            <p style="font-size:12px;color:#a5b4fc;margin:0">
                💎 <strong>Pro tip:</strong> Upload company PDFs first for RAG-grounded 
                reports that include your private data.
            </p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 – Live Activity Monitor
# ─────────────────────────────────────────────────────────────────────────────
with tab_live:
    if not st.session_state.task_id:
        st.markdown("""
        <div style="text-align:center;padding:60px 20px;color:#475569">
            <div style="font-size:48px;margin-bottom:16px">🤖</div>
            <div style="font-size:18px;color:#64748b">No active research job</div>
            <div style="font-size:14px;margin-top:8px">Submit a topic in the Research tab to begin</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # ── Agent status badges ────────────────────────────────────────────
        st.markdown("#### Agent Status")
        agents_config = [
            ("researcher", "🔬", "Researcher", "Web search & data gathering"),
            ("analyst",    "📊", "Analyst",    "SWOT & metrics analysis"),
            ("writer",     "✍️", "Writer",     "Report generation"),
        ]
        badge_cols = st.columns(3)
        for i, (key, icon, name, role) in enumerate(agents_config):
            state = st.session_state.agent_states.get(key, "idle")
            css_class = f"agent-badge {state}"
            with badge_cols[i]:
                st.markdown(f"""
                <div class="{css_class}">
                    <span class="icon">{icon}</span>
                    <div class="name">{name}</div>
                    <div class="role">{role}</div>
                    <div style="margin-top:8px;font-size:11px;color:{'#10b981' if state=='done' else '#6366f1' if state=='active' else '#475569'}">
                        {'✅ Done' if state=='done' else '⚡ Active' if state=='active' else '⏳ Waiting'}
                    </div>
                </div>
                """, unsafe_allow_html=True)

        # ── Progress bar ───────────────────────────────────────────────────
        pct = _progress_pct()
        elapsed = _elapsed()
        st.markdown(f"""
        <div style="display:flex;justify-content:space-between;
                    align-items:center;margin:16px 0 6px">
            <span style="font-size:13px;color:#64748b">Progress</span>
            <span style="font-size:12px;color:#6366f1">{pct}% &nbsp;·&nbsp; {elapsed}</span>
        </div>
        <div class="progress-track">
            <div class="progress-fill" style="width:{pct}%"></div>
        </div>
        """, unsafe_allow_html=True)

        # ── Live log panel ─────────────────────────────────────────────────
        st.markdown("#### 📡 Agent Activity Log")

        # Poll for new logs
        if st.session_state.status == "running" and st.session_state.task_id:
            try:
                resp = httpx.get(f"{API_BASE}/tasks/{st.session_state.task_id}", timeout=5)
                if resp.status_code == 200:
                    data = resp.json()
                    state = data.get("state", "")

                    if state == "SUCCESS":
                        st.session_state.status = "done"
                        result = data.get("result", {})
                        if result.get("success") and result.get("report_markdown"):
                            st.session_state.report = result["report_markdown"]
                            st.session_state.agent_states = {
                                "researcher": "done", "analyst": "done", "writer": "done"
                            }
                    elif state == "FAILURE":
                        st.session_state.status = "error"
                    elif state == "PROGRESS":
                        log_msg = data.get("log", "")
                        if log_msg and log_msg not in st.session_state.logs:
                            st.session_state.logs.append(log_msg)
                            _detect_agent_from_log(log_msg)
            except Exception:
                pass

        # Render log lines
        log_html = "\n".join(
            f'<div class="log-line {_classify_log(m)}">'
            f'<span style="color:#334155;margin-right:10px">'
            f'{datetime.now().strftime("%H:%M:%S")}</span>{m}</div>'
            for m in (st.session_state.logs or ["Waiting for agents to start…"])
        )
        st.markdown(f'<div class="log-container">{log_html}</div>', unsafe_allow_html=True)

        # Status footer
        if st.session_state.status == "done":
            st.success("✅ Research complete! Switch to the **Report** tab to view your report.")
        elif st.session_state.status == "error":
            st.error("❌ Research failed. Check agent logs above.")
        elif st.session_state.status == "running":
            st.markdown(
                '<p style="font-size:12px;color:#64748b;text-align:center">🔄 Refresh page to update logs</p>',
                unsafe_allow_html=True,
            )
            if st.button("🔄 Refresh Logs", use_container_width=True):
                st.rerun()

        # Manual poll
        if st.session_state.status == "running":
            time.sleep(0.5)
            st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 – Report Viewer
# ─────────────────────────────────────────────────────────────────────────────
with tab_report:
    if not st.session_state.report:
        st.markdown("""
        <div style="text-align:center;padding:60px 20px">
            <div style="font-size:48px;margin-bottom:16px">📄</div>
            <div style="font-size:18px;color:#64748b">No report yet</div>
            <div style="font-size:14px;color:#475569;margin-top:8px">
                Complete a research job to see your report here
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        report_md = st.session_state.report

        # ── Report stats ───────────────────────────────────────────────────
        word_count = len(report_md.split())
        section_count = report_md.count("\n## ")
        source_count = report_md.lower().count("http")

        st.markdown(f"""
        <div class="metric-row">
            <div class="metric-tile">
                <span class="val">{word_count:,}</span>
                <span class="lbl">Words</span>
            </div>
            <div class="metric-tile">
                <span class="val">{section_count}</span>
                <span class="lbl">Sections</span>
            </div>
            <div class="metric-tile">
                <span class="val">{source_count}</span>
                <span class="lbl">Sources</span>
            </div>
            <div class="metric-tile">
                <span class="val">{_elapsed() or "—"}</span>
                <span class="lbl">Research time</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Action buttons ─────────────────────────────────────────────────
        dl_col, copy_col, new_col = st.columns(3)
        with dl_col:
            st.download_button(
                "⬇️ Download Markdown",
                data=report_md,
                file_name=f"market_research_{datetime.now().strftime('%Y%m%d_%H%M')}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with copy_col:
            if st.button("📋 View Raw Markdown", use_container_width=True):
                st.code(report_md, language="markdown")
        with new_col:
            if st.button("🔬 New Research", use_container_width=True):
                st.session_state.report = None
                st.session_state.status = "idle"
                st.rerun()

        # ── Rendered report ────────────────────────────────────────────────
        st.markdown('<div class="report-viewer">', unsafe_allow_html=True)
        st.markdown(report_md)
        st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# TAB 4 – History (placeholder, wire to DB in production)
# ─────────────────────────────────────────────────────────────────────────────
with tab_history:
    st.markdown("""
    <div style="text-align:center;padding:40px 20px">
        <div style="font-size:40px;margin-bottom:12px">📚</div>
        <div style="font-size:16px;color:#64748b">Research history</div>
        <div style="font-size:13px;color:#475569;margin-top:8px;max-width:400px;margin-left:auto;margin-right:auto">
            Previous research sessions will appear here. Connect to a PostgreSQL 
            database to persist history across sessions.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="mr-card">', unsafe_allow_html=True)
    st.markdown("#### 🗂️ Current Session")
    st.markdown(f"""
    | Field | Value |
    |-------|-------|
    | Session ID | `{st.session_state.session_id}` |
    | Status | `{st.session_state.status}` |
    | Task ID | `{st.session_state.task_id or 'None'}` |
    | Docs Uploaded | `{len(st.session_state.docs_uploaded)}` |
    | Log Lines | `{len(st.session_state.logs)}` |
    """)
    st.markdown('</div>', unsafe_allow_html=True)
