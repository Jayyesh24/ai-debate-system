"""
Multi-Agent AI Debate System — Streamlit Frontend
Run with:  streamlit run ui/app.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import streamlit as st
import streamlit.components.v1 as components

# Inject Streamlit Cloud secrets into env so settings.py picks them up
try:
    if "OPENAI_API_KEY" in st.secrets:
        os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
except Exception:
    pass
import plotly.graph_objects as go
from debate_engine.schemas import DebateConfig, DebateState, DebaterConfig, Stance
from debate_engine.orchestrator import DebateOrchestrator
from utils.export import to_plain_text, to_json, to_markdown, save_debate, load_debate, list_saved_debates
from config.settings import settings

# ─── Page config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="AI Debate System",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Debater color palette (index 0–3) ────────────────────────────────────────

PALETTE = [
    {
        "accent":   "#22c55e",
        "bg":       "linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%)",
        "bg_live":  "linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%)",
        "glow":     "rgba(34,197,94,0.35)",
        "glow_sm":  "rgba(34,197,94,0.12)",
        "icon":     "🟢",
        "dot_bg":   "#22c55e",
    },
    {
        "accent":   "#ef4444",
        "bg":       "linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%)",
        "bg_live":  "linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%)",
        "glow":     "rgba(239,68,68,0.35)",
        "glow_sm":  "rgba(239,68,68,0.12)",
        "icon":     "🔴",
        "dot_bg":   "#ef4444",
    },
    {
        "accent":   "#f59e0b",
        "bg":       "linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%)",
        "bg_live":  "linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%)",
        "glow":     "rgba(245,158,11,0.35)",
        "glow_sm":  "rgba(245,158,11,0.12)",
        "icon":     "🟡",
        "dot_bg":   "#f59e0b",
    },
    {
        "accent":   "#8b5cf6",
        "bg":       "linear-gradient(135deg, #f5f3ff 0%, #ede9fe 100%)",
        "bg_live":  "linear-gradient(135deg, #f5f3ff 0%, #ede9fe 100%)",
        "glow":     "rgba(139,92,246,0.35)",
        "glow_sm":  "rgba(139,92,246,0.12)",
        "icon":     "🟣",
        "dot_bg":   "#8b5cf6",
    },
]

# ─── CSS ──────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* ── Blinking cursor ── */
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }
.cursor { display:inline-block; animation:blink 0.65s infinite; font-weight:300; }

/* ── Thinking animation ── */
.thinking-box {
    display: flex; align-items: center; gap: 10px;
    background: #f8fafc; border: 1px solid #e2e8f0;
    border-radius: 14px; padding: 1rem 1.4rem; margin: 0.5rem 0;
    color: #64748b; font-size: 0.9rem; font-weight: 500;
}
.dot-row { display:flex; gap:5px; align-items:center; }
@keyframes bounce-dot {
    0%, 80%, 100% { transform: translateY(0);   opacity: 0.35; }
    40%           { transform: translateY(-7px); opacity: 1; }
}
.dot {
    width: 8px; height: 8px; border-radius: 50%;
    animation: bounce-dot 1.3s infinite ease-in-out;
}
.dot:nth-child(2) { animation-delay: 0.18s; }
.dot:nth-child(3) { animation-delay: 0.36s; }

/* ── Judging animation ── */
.judging-box {
    display: flex; align-items: center; gap: 12px;
    background: linear-gradient(135deg, #eff6ff, #dbeafe);
    border: 1px solid #bfdbfe; border-radius: 14px;
    padding: 1rem 1.4rem; margin: 0.8rem 0;
    color: #1e40af; font-weight: 600; font-size: 0.95rem;
    animation: judging-pulse 2s ease-in-out infinite;
}
@keyframes judging-pulse {
    0%,100% { box-shadow: 0 2px 12px rgba(59,130,246,0.1); }
    50%     { box-shadow: 0 4px 24px rgba(59,130,246,0.3); }
}
.scales-spin { display:inline-block; animation: spin 3s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* ── Round header ── */
.round-header { display:flex; align-items:center; gap:14px; margin:2rem 0 1rem 0; }
.round-badge {
    background: linear-gradient(135deg, #6366f1, #818cf8);
    color: white; border-radius: 20px; padding: 3px 16px;
    font-size: 0.82rem; font-weight: 700; letter-spacing: 0.5px;
    white-space: nowrap; box-shadow: 0 2px 8px rgba(99,102,241,0.3);
}
.round-line { flex:1; height:1px; background: linear-gradient(to right, #e2e8f0, transparent); }

/* ── Winner banner ── */
.winner-banner {
    font-size: 1.6rem; font-weight: 800; text-align: center;
    padding: 1.3rem 2rem; border-radius: 16px;
    background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 50%, #6d28d9 100%);
    color: white; letter-spacing: 0.5px;
    box-shadow: 0 8px 32px rgba(99,102,241,0.35);
    animation: banner-in 0.5s cubic-bezier(0.34,1.56,0.64,1);
}
@keyframes banner-in {
    from { opacity:0; transform: scale(0.92) translateY(-8px); }
    to   { opacity:1; transform: scale(1)    translateY(0); }
}

/* ── Score table labels ── */
.score-label { font-weight:500; color:#374151; font-size:0.9rem; }

/* ── Status bar ── */
.status-bar {
    display: inline-flex; align-items: center; gap: 10px;
    background: #f1f5f9; border: 1px solid #e2e8f0;
    border-radius: 24px; padding: 7px 18px;
    font-size: 0.88rem; color: #475569; font-weight: 500; margin: 0.4rem 0;
}
.status-live-dot {
    width: 8px; height: 8px; border-radius: 50%; background: #22c55e;
    animation: live-pulse 1.5s infinite;
}
@keyframes live-pulse {
    0%,100% { opacity:1; transform:scale(1); }
    50%     { opacity:0.5; transform:scale(1.4); }
}

/* ── Empty state ── */
.empty-state { text-align: center; padding: 4rem 2rem; color: #94a3b8; }
.empty-icon { font-size: 4rem; margin-bottom: 1rem; }
.empty-title { font-size: 1.4rem; font-weight: 700; color: #64748b; margin-bottom: 0.5rem; }
.empty-sub { font-size: 0.95rem; }

/* ── History buttons in sidebar ── */
div[data-testid="stSidebar"] .stButton button {
    text-align: left !important;
    white-space: pre-wrap !important;
    font-size: 0.78rem !important;
    line-height: 1.4 !important;
    padding: 0.5rem 0.7rem !important;
}
</style>
""", unsafe_allow_html=True)


# ─── HTML helpers ─────────────────────────────────────────────────────────────

def thinking_html(name: str, palette: dict) -> str:
    dot_color = palette["dot_bg"]
    icon = palette["icon"]
    return f"""
    <div class="thinking-box">
        {icon} <span>{name} is thinking…</span>
        <div class="dot-row">
            <div class="dot" style="background:{dot_color};"></div>
            <div class="dot" style="background:{dot_color};"></div>
            <div class="dot" style="background:{dot_color};"></div>
        </div>
    </div>"""


def round_header_html(rn: int, total: int) -> str:
    return f"""
    <div class="round-header">
        <div class="round-badge">ROUND {rn} OF {total}</div>
        <div class="round-line"></div>
    </div>"""


def judging_html() -> str:
    return """
    <div class="judging-box">
        <span class="scales-spin">⚖️</span>
        Judge is evaluating the debate&nbsp;
        <div class="dot-row">
            <div class="dot" style="background:#3b82f6;"></div>
            <div class="dot" style="background:#3b82f6;"></div>
            <div class="dot" style="background:#3b82f6;"></div>
        </div>
    </div>"""


def stream_card_html(name: str, palette: dict, text: str) -> str:
    accent = palette["accent"]
    bg     = palette["bg"]
    icon   = palette["icon"]
    glow   = palette["glow"]
    glow_sm = palette["glow_sm"]
    safe_text = text.replace("<", "&lt;").replace(">", "&gt;")
    return (
        f'<div style="background:{bg};border-left:5px solid {accent};border-radius:14px;'
        f'padding:1.2rem 1.4rem;margin:0.5rem 0;color:#111;'
        f'animation:custom-glow-{palette["accent"].strip("#")} 1.8s ease-in-out infinite;">'
        f'<style>@keyframes custom-glow-{palette["accent"].strip("#")} {{'
        f'0%,100%{{box-shadow:0 2px 12px {glow_sm};}} 50%{{box-shadow:0 4px 28px {glow};}}}}</style>'
        f'<strong>{icon} {name}</strong><br><br>{safe_text}<span class="cursor">|</span></div>'
    )


def agent_card_html(resp, name: str, palette: dict) -> str:
    accent  = palette["accent"]
    bg      = palette["bg"]
    glow_sm = palette["glow_sm"]
    icon    = palette["icon"]
    return (
        f'<div style="background:{bg};border-left:5px solid {accent};border-radius:14px;'
        f'padding:1.2rem 1.4rem;margin:0.5rem 0;color:#111;box-shadow:0 2px 12px {glow_sm};">'
        f'<strong>{icon} {name} — {resp.argument_type.title()}</strong></div>'
    )


# ─── Render helpers ───────────────────────────────────────────────────────────

def render_agent_card(resp, name: str, palette: dict):
    st.markdown(agent_card_html(resp, name, palette), unsafe_allow_html=True)
    st.markdown(resp.raw_text)
    with st.expander("Structured breakdown"):
        st.markdown("**Key Claims**")
        for c in resp.key_claims:
            st.markdown(f"- {c}")
        st.markdown("**Evidence & Reasoning**")
        for e in resp.evidence_or_reasoning:
            st.markdown(f"- {e}")
        if resp.attack_on_opponent:
            st.markdown(f"**Rebuttal:** {resp.attack_on_opponent}")
        if resp.closing_line:
            st.markdown(f"**Closing:** *{resp.closing_line}*")


def render_score_chart(state: DebateState, debater_styles: dict):
    v = state.verdict
    criteria = ["Coherence", "Evidence", "Persuasiveness", "Rebuttal Quality", "Overall"]
    fields   = ["coherence", "evidence", "persuasiveness", "rebuttal_quality", "overall"]

    fig = go.Figure()
    for d in state.config.debaters:
        style  = debater_styles[d.id]
        scores = v.scores.get(d.id)
        vals   = [getattr(scores, f) if scores else 5.0 for f in fields]
        fig.add_trace(go.Bar(
            name=d.name,
            x=criteria,
            y=vals,
            marker_color=style["accent"],
            marker_line_color=style["accent"],
            marker_line_width=1,
            text=[f"{s:.1f}" for s in vals],
            textposition="outside",
        ))

    fig.update_layout(
        barmode="group",
        yaxis=dict(range=[0, 12], title="Score (0–10)", gridcolor="#f1f5f9", tickfont=dict(size=11)),
        xaxis=dict(tickfont=dict(size=12)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                    font=dict(size=12), bgcolor="rgba(0,0,0,0)"),
        margin=dict(t=50, b=10, l=10, r=10),
        height=380,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif"),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridwidth=1)
    st.plotly_chart(fig, use_container_width=True)


def render_verdict(state: DebateState, debater_styles: dict):
    v = state.verdict
    debater_names = {d.id: d.name for d in state.config.debaters}
    winner_name = debater_names.get(v.winner_id, v.winner_id)
    winner_style = debater_styles.get(v.winner_id, PALETTE[0])

    st.markdown(
        f'<div class="winner-banner">{winner_style["icon"]} {winner_name.upper()} WINS</div>',
        unsafe_allow_html=True,
    )
    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown(
        f'<div style="background:linear-gradient(135deg,#eff6ff,#dbeafe);border-left:5px solid #3b82f6;'
        f'border-radius:14px;padding:1.2rem 1.4rem;margin:0.5rem 0;color:#111;'
        f'box-shadow:0 2px 12px rgba(59,130,246,0.10);">⚖️ <strong>Judge\'s Summary</strong>'
        f'<br><br>{v.summary}</div>',
        unsafe_allow_html=True,
    )
    st.markdown("<br>", unsafe_allow_html=True)

    render_score_chart(state, debater_styles)

    # Score table
    fields = [("Coherence","coherence"),("Evidence","evidence"),
              ("Persuasiveness","persuasiveness"),("Rebuttal Quality","rebuttal_quality"),("Overall","overall")]
    n = len(state.config.debaters)
    cols = st.columns([2] + [1] * n)
    cols[0].markdown("**Criterion**")
    for i, d in enumerate(state.config.debaters):
        style = debater_styles[d.id]
        cols[i + 1].markdown(f"**{style['icon']} {d.name}**")
    for label, field in fields:
        cols = st.columns([2] + [1] * n)
        cols[0].markdown(f'<span class="score-label">{label}</span>', unsafe_allow_html=True)
        for i, d in enumerate(state.config.debaters):
            score = v.scores.get(d.id)
            val   = getattr(score, field) if score else 5.0
            cols[i + 1].progress(val / 10, text=f"{val:.1f}")

    st.markdown("<br>", unsafe_allow_html=True)

    # Per-debater analysis cards
    analysis_cols = st.columns(n)
    for i, d in enumerate(state.config.debaters):
        style     = debater_styles[d.id]
        accent    = style["accent"]
        bg        = style["bg"]
        glow_sm   = style["glow_sm"]
        icon      = style["icon"]
        reasoning = v.reasonings.get(d.id, "")
        strength  = v.notable_strengths.get(d.id, "")
        weakness  = v.notable_weaknesses.get(d.id, "")
        with analysis_cols[i]:
            st.markdown(
                f'<div style="background:{bg};border-left:5px solid {accent};border-radius:14px;'
                f'padding:1.2rem 1.4rem;margin:0.5rem 0;color:#111;box-shadow:0 2px 12px {glow_sm};">'
                f'{icon} <strong>{d.name} Analysis</strong><br><br>'
                f'{reasoning}'
                + (f'<br><br>✅ <em>Strength:</em> {strength}' if strength else '')
                + (f'<br>⚠️ <em>Weakness:</em> {weakness}' if weakness else '')
                + '</div>',
                unsafe_allow_html=True,
            )


def render_export(state: DebateState):
    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("Export Transcript")
    t1, t2, t3 = st.tabs(["Plain Text", "JSON", "Markdown"])
    with t1:
        txt = to_plain_text(state)
        st.download_button("⬇ Download .txt", data=txt, file_name="debate_transcript.txt", mime="text/plain")
        st.code(txt[:4000] + ("..." if len(txt) > 4000 else ""), language=None)
    with t2:
        j = to_json(state)
        st.download_button("⬇ Download .json", data=j, file_name="debate_transcript.json", mime="application/json")
        st.code(j[:4000] + ("..." if len(j) > 4000 else ""), language="json")
    with t3:
        md = to_markdown(state)
        st.download_button("⬇ Download .md", data=md, file_name="debate_transcript.md", mime="text/markdown")
        st.markdown(md)


# ─── Rotating example topics component ───────────────────────────────────────

EXAMPLE_TOPICS = [
    "AI will replace most human jobs within 20 years",
    "Social media does more harm than good",
    "Universal Basic Income should be implemented globally",
    "Space exploration is worth the cost",
    "Remote work is better than office work",
    "Nuclear energy is essential for fighting climate change",
    "College education is no longer worth the cost",
    "Cryptocurrencies will replace traditional banking",
    "Genetic engineering of humans should be permitted",
    "The 4-day work week should become the global standard",
    "Standardized testing does more harm than good",
    "Surveillance cameras in public spaces reduce crime",
    "Video games have a net positive effect on society",
    "Billionaires should not exist in a just society",
    "Zoos are unethical and should be abolished",
]

_TOPICS_HTML = """
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: Inter, -apple-system, sans-serif; }
  body { background: transparent; }
  #wrap { display: flex; flex-wrap: wrap; gap: 8px; transition: opacity 0.45s ease; }
  #wrap.hidden { opacity: 0; }
  .pill {
    display: inline-flex; align-items: center; gap: 8px;
    background: #1e293b; border: 1px solid #334155;
    border-radius: 20px; padding: 6px 8px 6px 14px;
    font-size: 13px; color: #94a3b8;
  }
  .copy-btn {
    background: #334155; border: none; border-radius: 12px;
    padding: 3px 10px; cursor: pointer; color: #94a3b8;
    font-size: 11px; font-weight: 600; letter-spacing: 0.3px;
    transition: background 0.15s, color 0.15s; white-space: nowrap;
  }
  .copy-btn:hover { background: #475569; color: #e2e8f0; }
  .copy-btn.ok { background: #14532d; color: #86efac; }
</style>
<div id="wrap"></div>
<script>
const topics = __TOPICS__;
const SHOW = 5;
let idx = 0;

function render(start) {
  const wrap = document.getElementById('wrap');
  const slice = [];
  for (let i = 0; i < SHOW; i++) slice.push(topics[(start + i) % topics.length]);
  wrap.innerHTML = slice.map((t, i) =>
    '<div class="pill"><span>' + t + '</span>' +
    '<button class="copy-btn" data-t="' + t.replace(/"/g,'&quot;') + '" data-i="' + i + '">Copy</button></div>'
  ).join('');
  wrap.querySelectorAll('.copy-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      navigator.clipboard.writeText(btn.dataset.t).then(() => {
        btn.textContent = '✓ Copied';
        btn.classList.add('ok');
        setTimeout(() => { btn.textContent = 'Copy'; btn.classList.remove('ok'); }, 1600);
      });
    });
  });
}

function rotate() {
  const wrap = document.getElementById('wrap');
  wrap.classList.add('hidden');
  setTimeout(() => {
    idx = (idx + SHOW) % topics.length;
    render(idx);
    wrap.classList.remove('hidden');
  }, 450);
}

render(idx);
setInterval(rotate, 10000);
</script>
"""

def render_rotating_topics():
    html = _TOPICS_HTML.replace("__TOPICS__", json.dumps(EXAMPLE_TOPICS))
    components.html(html, height=110, scrolling=False)


# ─── Session state init ────────────────────────────────────────────────────────

if "debate_state" not in st.session_state:
    st.session_state.debate_state = None

if "debaters_cfg" not in st.session_state:
    st.session_state.debaters_cfg = [
        {"name": "Pro",     "stance": "pro",  "model": settings.AVAILABLE_MODELS[0], "persona": ""},
        {"name": "Con",     "stance": "con",  "model": settings.AVAILABLE_MODELS[0], "persona": ""},
    ]

if "show_debaters" not in st.session_state:
    st.session_state.show_debaters = False

# ─── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## ⚖️ AI Debate System")
    st.caption("Multi-agent autonomous debate platform")
    st.divider()

    topic = st.text_area(
        "Debate Topic",
        placeholder="e.g. AI will do more harm than good to society",
        height=85,
    )

    c1, c2 = st.columns(2)
    num_rounds = c1.slider("Rounds", 1, settings.MAX_ROUNDS, 3)
    judge_model = c2.selectbox("Judge Model", settings.AVAILABLE_MODELS, 0)

    temperature = st.slider("Temperature", 0.0, 1.5, 0.8, 0.1,
                            help="Higher = more creative responses")

    complexity_labels = {1: "Simple", 2: "Accessible", 3: "Balanced", 4: "Advanced", 5: "Expert"}
    complexity = st.slider("Complexity", 1, 5, 3,
                           help="Low = plain language anyone can follow. High = in-depth technical analysis.")
    st.caption(f"**{complexity_labels[complexity]}** — {['everyday language, short & clear', 'clear with light evidence', 'balanced depth and clarity', 'technical depth, data & nuance', 'expert-level, dense & rigorous'][complexity-1]}")

    st.divider()

    # ── Edit Debaters toggle ──
    _n = len(st.session_state.debaters_cfg)
    _toggle_label = f"▼ Debaters ({_n})" if st.session_state.show_debaters else f"▶ Edit Debaters ({_n})"
    if st.button(_toggle_label, use_container_width=True):
        st.session_state.show_debaters = not st.session_state.show_debaters
        st.rerun()

    _STANCE_OPTS  = ["Pro", "Con", "Neutral"]
    _STANCE_VALS  = ["pro", "con", "neutral"]
    _STANCE_LABEL = {v: l for v, l in zip(_STANCE_VALS, _STANCE_OPTS)}

    if st.session_state.show_debaters:
        st.caption("Min 2 · max 4 debaters · each can have its own stance and model")
        to_remove = None

        for i, d in enumerate(st.session_state.debaters_cfg):
            icon = PALETTE[i % len(PALETTE)]["icon"]
            col_hdr, col_rm = st.columns([3, 1])
            col_hdr.markdown(f"**{icon} Debater {i + 1}**")
            if len(st.session_state.debaters_cfg) > 2:
                if col_rm.button("✕", key=f"remove_{i}", help="Remove this debater"):
                    to_remove = i

            d["name"] = st.text_input(
                "Name", value=d["name"], key=f"d_name_{i}",
                placeholder="e.g. Pro / Skeptic / Analyst",
            )

            current_stance_label = _STANCE_LABEL.get(d["stance"], _STANCE_OPTS[0])
            chosen_label = st.radio(
                "Stance", _STANCE_OPTS,
                index=_STANCE_OPTS.index(current_stance_label),
                key=f"d_stance_{i}",
                horizontal=True,
            )
            d["stance"] = _STANCE_VALS[_STANCE_OPTS.index(chosen_label)]

            d["model"] = st.selectbox(
                "Model", settings.AVAILABLE_MODELS,
                index=settings.AVAILABLE_MODELS.index(d["model"]) if d["model"] in settings.AVAILABLE_MODELS else 0,
                key=f"d_model_{i}",
            )
            d["persona"] = st.text_input(
                "Persona (optional)", value=d["persona"], key=f"d_persona_{i}",
                placeholder="e.g. Aggressive lawyer / Calm philosopher",
            )
            st.markdown("---")

        if to_remove is not None:
            st.session_state.debaters_cfg.pop(to_remove)
            st.session_state.show_debaters = True
            st.rerun()

        if len(st.session_state.debaters_cfg) < 4:
            if st.button("+ Add Debater", use_container_width=True):
                idx = len(st.session_state.debaters_cfg)
                default_stances = ["pro", "con", "neutral", "neutral"]
                st.session_state.debaters_cfg.append({
                    "name":    ["Pro", "Con", "Neutral", "Analyst"][idx],
                    "stance":  default_stances[idx],
                    "model":   settings.AVAILABLE_MODELS[0],
                    "persona": "",
                })
                st.session_state.show_debaters = True
                st.rerun()

    st.divider()
    start_btn = st.button("▶  Start Debate", type="primary", use_container_width=True)

    # ── History ──
    st.divider()
    st.markdown("#### Past Debates")
    saved = list_saved_debates()
    if not saved:
        st.caption("No debates yet. Run one to save it.")
    else:
        for entry in saved:
            winner_name = entry.get("winner_name") or ""
            label = f"🏆 {entry['display_time']}  ·  {entry['num_rounds']} rounds\n{entry['topic'][:42]}"
            if st.button(label, key=str(entry["path"]), use_container_width=True):
                st.session_state.debate_state = load_debate(entry["path"])
                st.rerun()

# ─── Main ─────────────────────────────────────────────────────────────────────

st.markdown("""
<div style="padding: 2rem 0 1rem 0;">
    <h1 style="font-size:2.6rem; font-weight:800; margin:0; letter-spacing:-0.5px;">
        ⚖️ Multi-Agent AI Debate
    </h1>
    <p style="font-size:1.1rem; color:#94a3b8; margin:0.4rem 0 0 0; font-weight:400;">
        Autonomous AI agents argue opposing sides. A judge decides who wins.
    </p>
</div>
""", unsafe_allow_html=True)

# ─── Run ──────────────────────────────────────────────────────────────────────

if start_btn:
    if not topic.strip():
        st.error("Please enter a debate topic.")
        st.stop()
    if not settings.OPENAI_API_KEY:
        st.error("OPENAI_API_KEY not found. Add it to your .env file.")
        st.stop()

    # Build DebaterConfig list from session state
    debaters = [
        DebaterConfig(
            id=f"debater_{i}",
            name=d["name"] or f"Debater {i+1}",
            stance=Stance(d["stance"]),
            model=d["model"],
            persona=d["persona"].strip() or None,
        )
        for i, d in enumerate(st.session_state.debaters_cfg)
    ]

    config = DebateConfig(
        topic=topic.strip(),
        num_rounds=num_rounds,
        temperature=temperature,
        complexity=complexity,
        debaters=debaters,
        judge_model=judge_model,
    )

    # Build style lookup (debater_id -> palette entry)
    debater_styles = {d.id: PALETTE[i % len(PALETTE)] for i, d in enumerate(debaters)}

    st.session_state.debate_state = None
    orchestrator = DebateOrchestrator(config)

    progress_bar = st.progress(0, text="Initialising…")
    status_ph    = st.empty()
    total_steps  = num_rounds * len(debaters) + 1
    step         = 0

    rounds_ui   = {}   # rn -> {debater_id -> {thinking, stream, card}}
    stream_text = {}   # (rn, debater_id) -> accumulated str
    debater_ids = [d.id for d in debaters]

    for event in orchestrator.run():
        etype = event["event"]
        rn    = event.get("round")

        if etype == "round_start":
            st.markdown(round_header_html(rn, num_rounds), unsafe_allow_html=True)
            rounds_ui[rn] = {
                did: {"thinking": st.empty(), "stream": st.empty(), "card": st.empty()}
                for did in debater_ids
            }
            stream_text[rn] = {did: "" for did in debater_ids}

            first_id = debater_ids[0]
            first_name = debaters[0].name
            rounds_ui[rn][first_id]["thinking"].markdown(
                thinking_html(first_name, debater_styles[first_id]),
                unsafe_allow_html=True,
            )
            status_ph.markdown(
                f'<div class="status-bar"><div class="status-live-dot" style="background:{debater_styles[first_id]["accent"]};"></div>{first_name} writing…</div>',
                unsafe_allow_html=True,
            )

        elif etype == "agent_chunk":
            did   = event["debater_id"]
            chunk = event["chunk"]
            if not stream_text[rn][did]:
                rounds_ui[rn][did]["thinking"].empty()
            stream_text[rn][did] += chunk
            d_obj = next(d for d in debaters if d.id == did)
            rounds_ui[rn][did]["stream"].markdown(
                stream_card_html(d_obj.name, debater_styles[did], stream_text[rn][did]),
                unsafe_allow_html=True,
            )

        elif etype == "agent_done":
            did      = event["debater_id"]
            response = event["response"]
            rounds_ui[rn][did]["thinking"].empty()
            rounds_ui[rn][did]["stream"].empty()
            d_obj = next(d for d in debaters if d.id == did)
            with rounds_ui[rn][did]["card"].container():
                render_agent_card(response, d_obj.name, debater_styles[did])

            step += 1
            # Show thinking for next debater in this round
            idx_done = debater_ids.index(did)
            if idx_done + 1 < len(debater_ids):
                next_id   = debater_ids[idx_done + 1]
                next_name = debaters[idx_done + 1].name
                rounds_ui[rn][next_id]["thinking"].markdown(
                    thinking_html(next_name, debater_styles[next_id]),
                    unsafe_allow_html=True,
                )
                progress_bar.progress(step / total_steps, text=f"Round {rn}: {next_name} writing…")
                status_ph.markdown(
                    f'<div class="status-bar"><div class="status-live-dot" style="background:{debater_styles[next_id]["accent"]};"></div>{next_name} writing…</div>',
                    unsafe_allow_html=True,
                )
            else:
                progress_bar.progress(step / total_steps, text=f"Round {rn} complete.")

        elif etype == "round_complete":
            pass  # progress already updated in agent_done

        elif etype == "judging":
            status_ph.markdown(judging_html(), unsafe_allow_html=True)
            progress_bar.progress(step / total_steps, text="Judging…")

        elif etype == "complete":
            st.session_state.debate_state = event["state"]
            # Store debater_styles too so verdict render can use them
            st.session_state.debater_styles = debater_styles
            save_debate(event["state"])
            step += 1
            progress_bar.progress(1.0, text="Complete!")
            status_ph.empty()

        elif etype == "error":
            st.error(f"Error: {event['message']}")
            st.stop()

# ─── Verdict ──────────────────────────────────────────────────────────────────

state: DebateState = st.session_state.debate_state

if state and state.verdict:
    # Rebuild debater_styles from state if not in session (e.g. loaded from history)
    if "debater_styles" not in st.session_state:
        st.session_state.debater_styles = {
            d.id: PALETTE[i % len(PALETTE)]
            for i, d in enumerate(state.config.debaters)
        }
    debater_styles = st.session_state.debater_styles

    st.divider()
    render_verdict(state, debater_styles)
    st.divider()
    render_export(state)

elif not start_btn and state is None:
    # ── Feature cards ──
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div style="background:linear-gradient(135deg,#1e1b4b,#312e81);border-radius:16px;padding:1.4rem 1.6rem;min-height:150px;">
            <div style="font-size:1.8rem;margin-bottom:0.6rem;">🤖</div>
            <div style="font-weight:700;font-size:1rem;color:#e0e7ff;margin-bottom:0.4rem;">Multi-Agent</div>
            <div style="font-size:0.83rem;color:#a5b4fc;line-height:1.6;">2–4 debaters with pro, con, or neutral stances argue across configurable rounds</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div style="background:linear-gradient(135deg,#052e16,#14532d);border-radius:16px;padding:1.4rem 1.6rem;min-height:150px;">
            <div style="font-size:1.8rem;margin-bottom:0.6rem;">📡</div>
            <div style="font-weight:700;font-size:1rem;color:#dcfce7;margin-bottom:0.4rem;">Live Streaming</div>
            <div style="font-size:0.83rem;color:#86efac;line-height:1.6;">Watch each argument appear word by word in real time</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div style="background:linear-gradient(135deg,#1e3a5f,#1e40af);border-radius:16px;padding:1.4rem 1.6rem;min-height:150px;">
            <div style="font-size:1.8rem;margin-bottom:0.6rem;">⚖️</div>
            <div style="font-weight:700;font-size:1rem;color:#dbeafe;margin-bottom:0.4rem;">AI Judge</div>
            <div style="font-size:0.83rem;color:#93c5fd;line-height:1.6;">Scored on coherence, evidence, persuasion & rebuttal quality</div>
        </div>""", unsafe_allow_html=True)

    # ── How it works ──
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<p style="font-size:0.75rem;font-weight:700;letter-spacing:2px;color:#64748b;text-transform:uppercase;margin-bottom:1rem;">HOW IT WORKS</p>', unsafe_allow_html=True)
    s1, s2, s3 = st.columns(3)
    for col, num, title, desc in [
        (s1, "01", "Choose a topic", "Enter any debatable resolution — the more specific, the better the arguments"),
        (s2, "02", "Watch the debate", "Agents take turns arguing. Each round builds on the last"),
        (s3, "03", "See the verdict",  "The judge scores all sides and declares a winner with full reasoning"),
    ]:
        with col:
            st.markdown(f"""
            <div style="display:flex;gap:14px;align-items:flex-start;padding:0.2rem 0;">
                <div style="font-size:1.5rem;font-weight:800;color:#334155;min-width:32px;line-height:1;">{num}</div>
                <div>
                    <div style="font-weight:600;color:#e2e8f0;font-size:0.95rem;margin-bottom:0.25rem;">{title}</div>
                    <div style="font-size:0.82rem;color:#64748b;line-height:1.5;">{desc}</div>
                </div>
            </div>""", unsafe_allow_html=True)

    # ── Sample topics ──
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<p style="font-size:0.75rem;font-weight:700;letter-spacing:2px;color:#64748b;text-transform:uppercase;margin-bottom:0.8rem;">EXAMPLE TOPICS</p>', unsafe_allow_html=True)
    render_rotating_topics()
