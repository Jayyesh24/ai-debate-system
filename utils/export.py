"""
Export utilities: convert DebateState into plain text, JSON, and Markdown.
"""

import json
from datetime import datetime
from debate_engine.schemas import DebateState


def _timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def to_plain_text(state: DebateState) -> str:
    lines = []
    lines.append("=" * 60)
    lines.append("AI DEBATE SYSTEM — TRANSCRIPT")
    lines.append(f"Generated: {_timestamp()}")
    lines.append("=" * 60)
    lines.append(f"\nTOPIC: {state.config.topic}")
    lines.append(f"MODEL: {state.config.model}  |  ROUNDS: {state.config.num_rounds}")
    if state.config.pro_persona:
        lines.append(f"PRO PERSONA: {state.config.pro_persona}")
    if state.config.con_persona:
        lines.append(f"CON PERSONA: {state.config.con_persona}")
    lines.append("")

    for entry in state.rounds:
        lines.append(f"\n{'─'*60}")
        lines.append(f"ROUND {entry.round_number}")
        lines.append(f"{'─'*60}")
        lines.append(f"\n[PRO — {entry.pro_response.argument_type.upper()}]")
        lines.append(entry.pro_response.raw_text)
        lines.append(f"\n[CON — {entry.con_response.argument_type.upper()}]")
        lines.append(entry.con_response.raw_text)

    if state.verdict:
        v = state.verdict
        lines.append(f"\n{'='*60}")
        lines.append("JUDGE'S VERDICT")
        lines.append(f"{'='*60}")
        lines.append(f"\nWINNER: {v.winner.upper()}")
        lines.append(f"\nSUMMARY:\n{v.summary}")
        lines.append("\n-- SCORES --")
        lines.append(f"{'Criterion':<20} {'PRO':>6} {'CON':>6}")
        lines.append("-" * 34)
        for field in ("coherence", "evidence", "persuasiveness", "rebuttal_quality", "overall"):
            pro_s = getattr(v.pro_scores, field)
            con_s = getattr(v.con_scores, field)
            lines.append(f"{field.replace('_', ' ').title():<20} {pro_s:>6.1f} {con_s:>6.1f}")
        lines.append(f"\nPRO REASONING:\n{v.pro_reasoning}")
        lines.append(f"\nCON REASONING:\n{v.con_reasoning}")
        lines.append(f"\nPRO STRENGTH: {v.notable_strengths.get('pro', '')}")
        lines.append(f"CON STRENGTH: {v.notable_strengths.get('con', '')}")
        lines.append(f"PRO WEAKNESS: {v.notable_weaknesses.get('pro', '')}")
        lines.append(f"CON WEAKNESS: {v.notable_weaknesses.get('con', '')}")

    return "\n".join(lines)


def to_json(state: DebateState) -> str:
    return state.model_dump_json(indent=2)


def to_markdown(state: DebateState) -> str:
    lines = []
    lines.append(f"# AI Debate Transcript")
    lines.append(f"*Generated: {_timestamp()}*\n")
    lines.append(f"## Topic\n> {state.config.topic}\n")
    lines.append(f"**Model:** `{state.config.model}` | **Rounds:** {state.config.num_rounds}\n")

    if state.config.pro_persona:
        lines.append(f"**Pro Persona:** {state.config.pro_persona}  ")
    if state.config.con_persona:
        lines.append(f"**Con Persona:** {state.config.con_persona}\n")

    lines.append("---\n")

    for entry in state.rounds:
        lines.append(f"## Round {entry.round_number}\n")
        lines.append(f"### 🟢 PRO — *{entry.pro_response.argument_type.title()}*\n")
        lines.append(f"{entry.pro_response.raw_text}\n")
        lines.append(f"**Key Claims:** {' · '.join(entry.pro_response.key_claims)}\n")
        lines.append(f"### 🔴 CON — *{entry.con_response.argument_type.title()}*\n")
        lines.append(f"{entry.con_response.raw_text}\n")
        lines.append(f"**Key Claims:** {' · '.join(entry.con_response.key_claims)}\n")
        lines.append("---\n")

    if state.verdict:
        v = state.verdict
        lines.append(f"## Judge's Verdict\n")
        lines.append(f"### 🏆 Winner: **{v.winner.upper()}**\n")
        lines.append(f"{v.summary}\n")
        lines.append("### Scores\n")
        lines.append(f"| Criterion | PRO | CON |")
        lines.append(f"|-----------|-----|-----|")
        for field in ("coherence", "evidence", "persuasiveness", "rebuttal_quality", "overall"):
            pro_s = getattr(v.pro_scores, field)
            con_s = getattr(v.con_scores, field)
            lines.append(f"| {field.replace('_', ' ').title()} | {pro_s} | {con_s} |")
        lines.append(f"\n**Pro:** {v.pro_reasoning}  ")
        lines.append(f"\n**Con:** {v.con_reasoning}")

    return "\n".join(lines)
