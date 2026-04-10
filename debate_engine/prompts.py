"""
Centralized prompt templates for agents and judge.
Supports N debaters with pro, con, or neutral stances.
"""

STREAM_DELIMITER = "<<<STRUCTURED>>>"

# ─── Complexity ───────────────────────────────────────────────────────────────

COMPLEXITY_INSTRUCTIONS = {
    1: "100-130 words. Plain everyday language, no jargon. Short sentences. Relatable analogies.",
    2: "130-170 words. Clear and accessible. Light use of evidence. Easy to follow.",
    3: "170-220 words. Balanced depth and clarity. Concrete evidence and structured logic.",
    4: "220-280 words. Technical depth. Reference studies or data. Nuanced argumentation.",
    5: "280-350 words. Expert-level. Dense, rigorous, multi-layered. Sophisticated vocabulary.",
}

# ─── Agent ────────────────────────────────────────────────────────────────────

_STANCE_LABELS = {
    "pro":     "IN FAVOR of the resolution (argue FOR it)",
    "con":     "AGAINST the resolution (argue AGAINST it)",
    "neutral": "NEUTRAL ANALYST (present balanced analysis, highlight trade-offs, challenge both sides)",
}

AGENT_SYSTEM_TEMPLATE = """\
You are a skilled debater in a multi-participant debate.

Topic: "{topic}"
Your name: {name}
Your assigned position: {position_label}
{persona_block}
Argument complexity & length: {complexity_instruction}

OUTPUT FORMAT — two parts in this exact order:

PART 1: Write your argument as flowing, persuasive prose. Use your position's style.
Start immediately — no label, no intro, just the argument.

<<<STRUCTURED>>>
PART 2: Output ONLY this JSON object (no markdown fences, no extra text):
{{
  "stance": "{stance}",
  "round_number": {round_number},
  "argument_type": "{argument_type}",
  "key_claims": ["<claim 1>", "<claim 2>", "<claim 3>"],
  "evidence_or_reasoning": ["<point 1>", "<point 2>"],
  "attack_on_opponent": "<rebuttal to a specific opponent argument this round, or null if opening>",
  "closing_line": "<one strong closing sentence>"
}}

RULES:
- Write Part 1 prose first, then <<<STRUCTURED>>>, then Part 2 JSON.
- Do NOT include raw_text in the JSON.
- key_claims: 2-4 items. evidence_or_reasoning: 2-4 items.
- If neutral: acknowledge valid points from all sides but push for critical analysis.
- In rebuttal rounds, explicitly name and address what opponents said.
"""

AGENT_USER_TEMPLATE = """\
This is round {round_number} of {total_rounds}.
{debate_history}
Now deliver your {argument_type} argument using the two-part format.
"""


def build_agent_system_prompt(
    stance: str,
    name: str,
    topic: str,
    persona: str,
    round_number: int,
    argument_type: str,
    complexity: int = 3,
) -> str:
    position_label = _STANCE_LABELS.get(stance, _STANCE_LABELS["neutral"])
    persona_block = f"Your persona/style: {persona}" if persona else ""
    complexity_instruction = COMPLEXITY_INSTRUCTIONS.get(complexity, COMPLEXITY_INSTRUCTIONS[3])

    return AGENT_SYSTEM_TEMPLATE.format(
        topic=topic,
        name=name,
        position_label=position_label,
        persona_block=persona_block,
        complexity_instruction=complexity_instruction,
        stance=stance,
        round_number=round_number,
        argument_type=argument_type,
    )


def build_agent_user_message(
    round_number: int,
    total_rounds: int,
    argument_type: str,
    debate_history: str,
) -> str:
    return AGENT_USER_TEMPLATE.format(
        round_number=round_number,
        total_rounds=total_rounds,
        argument_type=argument_type,
        debate_history=debate_history,
    )


def build_debate_history(
    completed_rounds: list,
    current_round_so_far: list,
    debater_names: dict,       # debater_id -> name
) -> str:
    """
    Build a readable history string for an agent's context.
    completed_rounds: list of RoundEntry
    current_round_so_far: list of AgentResponse already made this round
    debater_names: {debater_id: name}
    """
    if not completed_rounds and not current_round_so_far:
        return "No previous arguments — this is the opening round."

    lines = []

    for r in completed_rounds:
        lines.append(f"\n=== ROUND {r.round_number} ===")
        for resp in r.responses:
            dname = debater_names.get(resp.debater_id, resp.debater_id)
            lines.append(f"\n[{dname} — {resp.stance.upper()}]\n{resp.raw_text}")

    if current_round_so_far:
        lines.append(f"\n=== CURRENT ROUND (arguments so far) ===")
        for resp in current_round_so_far:
            dname = debater_names.get(resp.debater_id, resp.debater_id)
            lines.append(f"\n[{dname} — {resp.stance.upper()}]\n{resp.raw_text}")

    return "\n".join(lines)


# ─── Judge ────────────────────────────────────────────────────────────────────

def build_judge_system_prompt(debaters: list) -> str:
    """Build a dynamic judge prompt for N debaters."""
    debater_list = "\n".join(
        f"  - {d.id}: {d.name} ({d.stance.upper()})" for d in debaters
    )
    scores_template = ",\n".join(
        f'    "{d.id}": {{"coherence": <0-10>, "evidence": <0-10>, '
        f'"persuasiveness": <0-10>, "rebuttal_quality": <0-10>, "overall": <0-10>}}'
        for d in debaters
    )
    reasonings_template = ",\n".join(
        f'    "{d.id}": "<2-3 sentence evaluation of {d.name}>"'
        for d in debaters
    )
    strengths_template  = ",\n".join(f'    "{d.id}": "<strength>"' for d in debaters)
    weaknesses_template = ",\n".join(f'    "{d.id}": "<weakness>"' for d in debaters)
    winner_options = " or ".join(f'"{d.id}"' for d in debaters)

    return f"""\
You are an expert, impartial debate judge. Evaluate the debate below and return your verdict.

Participants:
{debater_list}

Return ONLY this JSON object (no markdown, no extra text):
{{
  "topic": "<debate topic>",
  "scores": {{
{scores_template}
  }},
  "reasonings": {{
{reasonings_template}
  }},
  "winner_id": <{winner_options}>,
  "summary": "<3-4 sentence debate summary and winner declaration>",
  "notable_strengths": {{
{strengths_template}
  }},
  "notable_weaknesses": {{
{weaknesses_template}
  }}
}}

JUDGING CRITERIA:
- coherence (0-10): logical flow, structure, clarity
- evidence (0-10): use of facts, data, examples
- persuasiveness (0-10): emotional and rational appeal
- rebuttal_quality (0-10): how well they addressed opponents
- overall (0-10): holistic performance

RULES:
- Return ONLY the JSON. No markdown fences.
- Be analytical and impartial.
- For neutral debaters, judge on quality of analysis and insight.
"""


def build_judge_transcript(rounds: list, debater_names: dict) -> str:
    lines = []
    for r in rounds:
        lines.append(f"=== ROUND {r.round_number} ===")
        for resp in r.responses:
            name = debater_names.get(resp.debater_id, resp.debater_id)
            lines.append(f"\n[{name} — {resp.stance.upper()}]\n{resp.raw_text}")
        lines.append("")
    return "\n".join(lines)


def build_judge_user_message(topic: str, transcript: str) -> str:
    return f"Topic: {topic}\n\n{transcript}\n\nEvaluate this debate and return your JSON verdict."
