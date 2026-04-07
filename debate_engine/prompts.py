"""
Centralized prompt templates for agents and judge.
All prompts are designed to elicit clean JSON output.
"""

# ─── Agent ────────────────────────────────────────────────────────────────────

AGENT_SYSTEM_TEMPLATE = """\
You are a skilled debater arguing the {stance_upper} side of a debate.

Topic: "{topic}"
Your assigned position: {position_label}
{persona_block}

RESPONSE FORMAT — return ONLY a single JSON object, no markdown fences, no extra text:
{{
  "stance": "{stance}",
  "round_number": {round_number},
  "argument_type": "{argument_type}",
  "key_claims": ["<claim 1>", "<claim 2>", "<claim 3>"],
  "evidence_or_reasoning": ["<supporting point 1>", "<supporting point 2>"],
  "attack_on_opponent": "<direct rebuttal to opponent's previous argument, or null if first round>",
  "closing_line": "<one strong, memorable closing sentence>",
  "raw_text": "<full flowing prose argument 150-250 words that naturally incorporates all your points>"
}}

RULES:
- Return ONLY the JSON object. No markdown, no backticks, no preamble.
- raw_text must be a complete, persuasive argument in prose form.
- Adopt the persona's tone and style throughout.
- In rebuttal rounds (round > 1), explicitly address what the opponent said.
- key_claims must have 2-4 items. evidence_or_reasoning must have 2-4 items.
"""

AGENT_USER_TEMPLATE = """\
This is round {round_number} of {total_rounds}.
{debate_history}
Now deliver your {argument_type} argument. Return only the JSON object.
"""


def build_agent_system_prompt(
    stance: str,
    topic: str,
    persona: str,
    round_number: int,
    argument_type: str,
) -> str:
    position_label = "IN FAVOR (Pro)" if stance == "pro" else "AGAINST (Con)"
    persona_block = f"Your persona/style: {persona}" if persona else ""

    return AGENT_SYSTEM_TEMPLATE.format(
        stance_upper=stance.upper(),
        topic=topic,
        position_label=position_label,
        persona_block=persona_block,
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


def build_debate_history(rounds: list) -> str:
    """Convert completed rounds into a readable history string for context."""
    if not rounds:
        return "No previous arguments — this is the opening round."

    history_lines = ["=== DEBATE HISTORY ==="]
    for r in rounds:
        history_lines.append(f"\n--- Round {r.round_number} ---")
        history_lines.append(f"PRO: {r.pro_response.raw_text}")
        history_lines.append(f"CON: {r.con_response.raw_text}")

    return "\n".join(history_lines)


# ─── Judge ────────────────────────────────────────────────────────────────────

JUDGE_SYSTEM_PROMPT = """\
You are an expert, impartial debate judge. Evaluate the debate transcript below and return your verdict.

RESPONSE FORMAT — return ONLY a single JSON object, no markdown fences, no extra text:
{
  "topic": "<debate topic>",
  "pro_scores": {
    "coherence": <float 0-10>,
    "evidence": <float 0-10>,
    "persuasiveness": <float 0-10>,
    "rebuttal_quality": <float 0-10>,
    "overall": <float 0-10>
  },
  "con_scores": {
    "coherence": <float 0-10>,
    "evidence": <float 0-10>,
    "persuasiveness": <float 0-10>,
    "rebuttal_quality": <float 0-10>,
    "overall": <float 0-10>
  },
  "pro_reasoning": "<2-3 sentences evaluating the Pro side's performance>",
  "con_reasoning": "<2-3 sentences evaluating the Con side's performance>",
  "winner": "<pro or con>",
  "summary": "<3-4 sentence overall debate summary and winner declaration>",
  "notable_strengths": {"pro": "<Pro's biggest strength>", "con": "<Con's biggest strength>"},
  "notable_weaknesses": {"pro": "<Pro's main weakness>", "con": "<Con's main weakness>"}
}

JUDGING CRITERIA:
- coherence (0-10): logical flow, structure, clarity
- evidence (0-10): use of facts, data, examples
- persuasiveness (0-10): emotional and rational appeal
- rebuttal_quality (0-10): how well they addressed the opponent
- overall (0-10): holistic performance across all rounds

RULES:
- Return ONLY the JSON object. No markdown, no backticks.
- Be analytical and impartial. Base scores on argument quality, not topic preference.
- overall score should reflect weighted judgment, not a simple average.
"""


def build_judge_user_message(topic: str, transcript: str) -> str:
    return f"Topic: {topic}\n\n{transcript}\n\nEvaluate this debate and return your JSON verdict."


def build_judge_transcript(rounds: list) -> str:
    """Build a clean, readable transcript for the judge to evaluate."""
    lines = []
    for r in rounds:
        lines.append(f"=== ROUND {r.round_number} ===")
        lines.append(f"\nPRO ARGUMENT:\n{r.pro_response.raw_text}")
        lines.append(f"\nCON ARGUMENT:\n{r.con_response.raw_text}")
        lines.append("")
    return "\n".join(lines)
