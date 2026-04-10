"""
Export utilities: convert DebateState into plain text, JSON, and Markdown.
Also handles saving/loading debate history to disk.
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path
from debate_engine.schemas import DebateState

DEBATES_DIR = Path(__file__).parent.parent / "debates"


def _ensure_debates_dir():
    DEBATES_DIR.mkdir(exist_ok=True)


def _topic_slug(topic: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower())
    return slug[:40].strip("-")


def save_debate(state: DebateState) -> Path:
    """Save a completed DebateState to the debates/ directory. Returns the file path."""
    _ensure_debates_dir()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = _topic_slug(state.config.topic)
    filename = f"{ts}_{slug}.json"
    path = DEBATES_DIR / filename
    path.write_text(state.model_dump_json(indent=2))
    return path


def load_debate(path: Path) -> DebateState:
    """Load a DebateState from a saved JSON file."""
    return DebateState.model_validate_json(path.read_text())


def list_saved_debates() -> list[dict]:
    """
    Return metadata for all saved debates, newest first.
    Each dict has: path, topic, winner_id, winner_name, num_rounds, display_time
    """
    _ensure_debates_dir()
    entries = []
    for f in sorted(DEBATES_DIR.glob("*.json"), reverse=True):
        try:
            data = json.loads(f.read_text())
            topic = data.get("config", {}).get("topic", "Unknown topic")
            num_rounds = data.get("config", {}).get("num_rounds", "?")
            winner_id = None
            winner_name = None
            if data.get("verdict"):
                winner_id = data["verdict"].get("winner_id")
                # Try to resolve winner name from debaters list
                debaters = data.get("config", {}).get("debaters", [])
                for d in debaters:
                    if d.get("id") == winner_id:
                        winner_name = d.get("name")
                        break
            # Parse timestamp from filename: YYYYMMDD_HHMMSS_...
            parts = f.stem.split("_")
            if len(parts) >= 2:
                try:
                    dt = datetime.strptime(f"{parts[0]}_{parts[1]}", "%Y%m%d_%H%M%S")
                    display_time = dt.strftime("%b %d, %H:%M")
                except ValueError:
                    display_time = f.stem
            else:
                display_time = f.stem
            entries.append({
                "path": f,
                "topic": topic,
                "winner_id": winner_id,
                "winner_name": winner_name,
                "num_rounds": num_rounds,
                "display_time": display_time,
            })
        except Exception:
            continue
    return entries


def _timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def to_plain_text(state: DebateState) -> str:
    lines = []
    lines.append("=" * 60)
    lines.append("AI DEBATE SYSTEM — TRANSCRIPT")
    lines.append(f"Generated: {_timestamp()}")
    lines.append("=" * 60)
    lines.append(f"\nTOPIC: {state.config.topic}")
    lines.append(f"ROUNDS: {state.config.num_rounds}  |  DEBATERS: {len(state.config.debaters)}")
    for d in state.config.debaters:
        persona_note = f" ({d.persona})" if d.persona else ""
        lines.append(f"  • {d.name} [{d.stance.upper()}]{persona_note} — {d.model}")
    lines.append("")

    debater_names = {d.id: d.name for d in state.config.debaters}

    for entry in state.rounds:
        lines.append(f"\n{'─'*60}")
        lines.append(f"ROUND {entry.round_number}")
        lines.append(f"{'─'*60}")
        for resp in entry.responses:
            name = debater_names.get(resp.debater_id, resp.debater_id)
            lines.append(f"\n[{name} — {resp.stance.upper()} / {resp.argument_type.upper()}]")
            lines.append(resp.raw_text)

    if state.verdict:
        v = state.verdict
        lines.append(f"\n{'='*60}")
        lines.append("JUDGE'S VERDICT")
        lines.append(f"{'='*60}")
        winner_name = debater_names.get(v.winner_id, v.winner_id)
        lines.append(f"\nWINNER: {winner_name.upper()}")
        lines.append(f"\nSUMMARY:\n{v.summary}")
        lines.append("\n-- SCORES --")
        header = f"{'Criterion':<22}"
        for d in state.config.debaters:
            header += f" {d.name:>8}"
        lines.append(header)
        lines.append("-" * (22 + 9 * len(state.config.debaters)))
        for field in ("coherence", "evidence", "persuasiveness", "rebuttal_quality", "overall"):
            row = f"{field.replace('_', ' ').title():<22}"
            for d in state.config.debaters:
                score = v.scores.get(d.id)
                val = getattr(score, field) if score else 5.0
                row += f" {val:>8.1f}"
            lines.append(row)
        lines.append("\n-- ANALYSIS --")
        for d in state.config.debaters:
            name = d.name
            reasoning = v.reasonings.get(d.id, "")
            strength = v.notable_strengths.get(d.id, "")
            weakness = v.notable_weaknesses.get(d.id, "")
            lines.append(f"\n{name.upper()} REASONING:\n{reasoning}")
            lines.append(f"{name} STRENGTH: {strength}")
            lines.append(f"{name} WEAKNESS: {weakness}")

    return "\n".join(lines)


def to_json(state: DebateState) -> str:
    return state.model_dump_json(indent=2)


def to_markdown(state: DebateState) -> str:
    lines = []
    lines.append("# AI Debate Transcript")
    lines.append(f"*Generated: {_timestamp()}*\n")
    lines.append(f"## Topic\n> {state.config.topic}\n")
    lines.append(f"**Rounds:** {state.config.num_rounds} | **Debaters:** {len(state.config.debaters)}\n")
    for d in state.config.debaters:
        persona_note = f" — *{d.persona}*" if d.persona else ""
        lines.append(f"- **{d.name}** `[{d.stance.upper()}]`{persona_note} (`{d.model}`)")
    lines.append("\n---\n")

    debater_names = {d.id: d.name for d in state.config.debaters}

    for entry in state.rounds:
        lines.append(f"## Round {entry.round_number}\n")
        for resp in entry.responses:
            name = debater_names.get(resp.debater_id, resp.debater_id)
            lines.append(f"### {name} — *{resp.argument_type.title()}* `[{resp.stance.upper()}]`\n")
            lines.append(f"{resp.raw_text}\n")
            lines.append(f"**Key Claims:** {' · '.join(resp.key_claims)}\n")
        lines.append("---\n")

    if state.verdict:
        v = state.verdict
        winner_name = debater_names.get(v.winner_id, v.winner_id)
        lines.append("## Judge's Verdict\n")
        lines.append(f"### Winner: **{winner_name}**\n")
        lines.append(f"{v.summary}\n")
        lines.append("### Scores\n")
        header = "| Criterion |"
        sep = "|-----------|"
        for d in state.config.debaters:
            header += f" {d.name} |"
            sep += "-------|"
        lines.append(header)
        lines.append(sep)
        for field in ("coherence", "evidence", "persuasiveness", "rebuttal_quality", "overall"):
            row = f"| {field.replace('_', ' ').title()} |"
            for d in state.config.debaters:
                score = v.scores.get(d.id)
                val = getattr(score, field) if score else 5.0
                row += f" {val} |"
            lines.append(row)
        lines.append("\n### Analysis\n")
        for d in state.config.debaters:
            reasoning = v.reasonings.get(d.id, "")
            strength = v.notable_strengths.get(d.id, "")
            weakness = v.notable_weaknesses.get(d.id, "")
            lines.append(f"**{d.name}:** {reasoning}  ")
            if strength:
                lines.append(f"- Strength: {strength}")
            if weakness:
                lines.append(f"- Weakness: {weakness}")
            lines.append("")

    return "\n".join(lines)
