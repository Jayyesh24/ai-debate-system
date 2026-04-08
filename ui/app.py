"""
Multi-Agent AI Debate System — Streamlit Frontend

Run with:  streamlit run ui/app.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import plotly.graph_objects as go
from debate_engine.schemas import DebateConfig, DebateState
from debate_engine.orchestrator import DebateOrchestrator
from utils.export import to_plain_text, to_json, to_markdown
from config.settings import settings

# ─── Page config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="AI Debate System",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────

st.markdown("""
<style>
.pro-card   { background:#e8f5e9; border-left:4px solid #2e7d32; padding:1rem; border-radius:8px; margin:0.5rem 0; }
.con-card   { background:#fce4ec; border-left:4px solid #c62828; padding:1rem; border-radius:8px; margin:0.5rem 0; }
.judge-card { background:#e3f2fd; border-left:4px solid #1565c0; padding:1rem; border-radius:8px; margin:0.5rem 0; }
.round-header { font-size:1.1rem; font-weight:700; color:#555; margin:1.5rem 0 0.5rem 0; }
.winner-banner { font-size:1.6rem; font-weight:800; text-align:center; padding:1rem; border-radius:10px;
                 background:linear-gradient(135deg,#1565c0,#283593); color:white; }
</style>
""", unsafe_allow_html=True)


# ─── Helper render functions (defined before use) ─────────────────────────────

def render_agent_card(resp, side: str):
    label = "PRO" if side == "pro" else "CON"
    css_class = "pro-card" if side == "pro" else "con-card"
    icon = "🟢" if side == "pro" else "🔴"

    st.markdown(
        f'<div class="{css_class}"><strong>{icon} {label} — {resp.argument_type.title()}</strong></div>',
        unsafe_allow_html=True,
    )
    st.markdown(resp.raw_text)

    with st.expander("View structured breakdown"):
        st.markdown("**Key Claims**")
        for claim in resp.key_claims:
            st.markdown(f"- {claim}")
        st.markdown("**Evidence & Reasoning**")
        for ev in resp.evidence_or_reasoning:
            st.markdown(f"- {ev}")
        if resp.attack_on_opponent:
            st.markdown(f"**Rebuttal:** {resp.attack_on_opponent}")
        if resp.closing_line:
            st.markdown(f"**Closing:** *{resp.closing_line}*")


def render_score_chart(state: DebateState):
    v = state.verdict
    criteria = ["Coherence", "Evidence", "Persuasiveness", "Rebuttal Quality", "Overall"]
    fields    = ["coherence", "evidence", "persuasiveness", "rebuttal_quality", "overall"]

    pro_vals = [getattr(v.pro_scores, f) for f in fields]
    con_vals = [getattr(v.con_scores, f) for f in fields]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="PRO", x=criteria, y=pro_vals,
        marker_color="#2e7d32", text=[f"{v:.1f}" for v in pro_vals],
        textposition="outside",
    ))
    fig.add_trace(go.Bar(
        name="CON", x=criteria, y=con_vals,
        marker_color="#c62828", text=[f"{v:.1f}" for v in con_vals],
        textposition="outside",
    ))
    fig.update_layout(
        barmode="group",
        yaxis=dict(range=[0, 11], title="Score (0–10)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=40, b=20),
        height=360,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(0,0,0,0.07)")
    st.plotly_chart(fig, use_container_width=True)


def render_verdict(state: DebateState):
    v = state.verdict

    winner_label = "PRO WINS" if v.winner.value == "pro" else "CON WINS"
    st.markdown(f'<div class="winner-banner">🏆 {winner_label}</div>', unsafe_allow_html=True)
    st.markdown("")

    st.markdown(
        f'<div class="judge-card"><strong>Judge\'s Summary</strong><br>{v.summary}</div>',
        unsafe_allow_html=True,
    )
    st.markdown("")

    # Score table
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.markdown("**Criterion**")
    with col2:
        st.markdown("**🟢 PRO**")
    with col3:
        st.markdown("**🔴 CON**")

    criteria = [
        ("Coherence", "coherence"),
        ("Evidence", "evidence"),
        ("Persuasiveness", "persuasiveness"),
        ("Rebuttal Quality", "rebuttal_quality"),
        ("Overall", "overall"),
    ]
    for label, field in criteria:
        pro_s = getattr(v.pro_scores, field)
        con_s = getattr(v.con_scores, field)
        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            st.markdown(f"*{label}*")
        with c2:
            st.progress(pro_s / 10, text=f"{pro_s:.1f}")
        with c3:
            st.progress(con_s / 10, text=f"{con_s:.1f}")

    render_score_chart(state)

    col_pro, col_con = st.columns(2)
    with col_pro:
        st.markdown(
            f'<div class="pro-card"><strong>Pro Analysis</strong><br>{v.pro_reasoning}<br><br>'
            f'✅ <em>Strength:</em> {v.notable_strengths.get("pro","")}<br>'
            f'⚠️ <em>Weakness:</em> {v.notable_weaknesses.get("pro","")}</div>',
            unsafe_allow_html=True,
        )
    with col_con:
        st.markdown(
            f'<div class="con-card"><strong>Con Analysis</strong><br>{v.con_reasoning}<br><br>'
            f'✅ <em>Strength:</em> {v.notable_strengths.get("con","")}<br>'
            f'⚠️ <em>Weakness:</em> {v.notable_weaknesses.get("con","")}</div>',
            unsafe_allow_html=True,
        )


def render_export(state: DebateState):
    st.subheader("Export Transcript")

    tab1, tab2, tab3 = st.tabs(["Plain Text", "JSON", "Markdown"])

    with tab1:
        txt = to_plain_text(state)
        st.download_button(
            "⬇ Download .txt",
            data=txt,
            file_name="debate_transcript.txt",
            mime="text/plain",
        )
        st.code(txt[:4000] + ("..." if len(txt) > 4000 else ""), language=None)

    with tab2:
        json_str = to_json(state)
        st.download_button(
            "⬇ Download .json",
            data=json_str,
            file_name="debate_transcript.json",
            mime="application/json",
        )
        st.code(json_str[:4000] + ("..." if len(json_str) > 4000 else ""), language="json")

    with tab3:
        md = to_markdown(state)
        st.download_button(
            "⬇ Download .md",
            data=md,
            file_name="debate_transcript.md",
            mime="text/markdown",
        )
        st.markdown(md)


# ─── Sidebar — Configuration ───────────────────────────────────────────────────

with st.sidebar:
    st.title("⚖️ AI Debate System")
    st.caption("Multi-agent autonomous debate platform")
    st.divider()

    topic = st.text_area(
        "Debate Topic / Resolution",
        placeholder="e.g. Artificial intelligence will do more harm than good to society",
        height=90,
    )

    col1, col2 = st.columns(2)
    with col1:
        num_rounds = st.slider("Rounds", min_value=1, max_value=settings.MAX_ROUNDS, value=3)
    with col2:
        model = st.selectbox("Model", settings.AVAILABLE_MODELS, index=0)

    temperature = st.slider(
        "Temperature", min_value=0.0, max_value=1.5, value=0.8, step=0.1,
        help="Higher = more creative/varied responses",
    )

    st.divider()
    st.subheader("Agent Personas (optional)")

    pro_persona = st.text_input(
        "Pro Persona",
        placeholder="e.g. Formal policy expert",
        help="Leave blank for default",
    )
    con_persona = st.text_input(
        "Con Persona",
        placeholder="e.g. Skeptical philosopher",
        help="Leave blank for default",
    )

    st.divider()
    start_btn = st.button("Start Debate ▶", type="primary", use_container_width=True)

# ─── Main area ────────────────────────────────────────────────────────────────

st.title("⚖️ Multi-Agent AI Debate")

# Session state
if "debate_state" not in st.session_state:
    st.session_state.debate_state = None

# ─── Run debate ───────────────────────────────────────────────────────────────

if start_btn:
    if not topic.strip():
        st.error("Please enter a debate topic.")
        st.stop()

    if not settings.OPENAI_API_KEY:
        st.error("OPENAI_API_KEY not found. Add it to your .env file.")
        st.stop()

    config = DebateConfig(
        topic=topic.strip(),
        num_rounds=num_rounds,
        model=model,
        temperature=temperature,
        pro_persona=pro_persona.strip() or None,
        con_persona=con_persona.strip() or None,
    )

    st.session_state.debate_state = None
    orchestrator = DebateOrchestrator(config)

    status_placeholder = st.empty()
    progress_bar = st.progress(0, text="Starting debate...")

    total_steps = num_rounds * 2 + 1  # pro + con per round + judging
    step = 0
    rendered_rounds = {}  # round_num -> (pro_placeholder, con_placeholder)

    for event in orchestrator.run():
        etype = event["event"]

        if etype == "round_start":
            rn = event["round"]
            st.markdown(
                f'<div class="round-header">── Round {rn} of {num_rounds} ──</div>',
                unsafe_allow_html=True,
            )
            pro_ph = st.empty()
            con_ph = st.empty()
            rendered_rounds[rn] = (pro_ph, con_ph)
            status_placeholder.info(f"Round {rn}: Pro agent is thinking...")

        elif etype == "pro_done":
            rn = event["round"]
            resp = event["response"]
            pro_ph, _ = rendered_rounds[rn]
            with pro_ph.container():
                render_agent_card(resp, "pro")
            step += 1
            progress_bar.progress(step / total_steps, text=f"Round {rn}: Con agent is thinking...")
            status_placeholder.info(f"Round {rn}: Con agent is thinking...")

        elif etype == "con_done":
            rn = event["round"]
            resp = event["response"]
            _, con_ph = rendered_rounds[rn]
            with con_ph.container():
                render_agent_card(resp, "con")
            step += 1
            progress_bar.progress(step / total_steps, text=f"Round {rn} complete.")

        elif etype == "judging":
            status_placeholder.info("All rounds complete — Judge is evaluating the debate...")
            progress_bar.progress(step / total_steps, text="Judging...")

        elif etype == "complete":
            st.session_state.debate_state = event["state"]
            step += 1
            progress_bar.progress(1.0, text="Debate complete!")
            status_placeholder.success("Debate complete! Verdict below.")

        elif etype == "error":
            st.error(f"Debate error: {event['message']}")
            st.stop()

# ─── Render stored verdict (persists across reruns) ───────────────────────────

state: DebateState = st.session_state.debate_state

if state and state.verdict:
    st.divider()
    render_verdict(state)
    st.divider()
    render_export(state)
elif not start_btn and state is None:
    st.info("Configure your debate in the sidebar and press **Start Debate ▶** to begin.")
