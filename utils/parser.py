"""
Robust JSON parser with multiple fallback strategies.
Handles clean JSON, markdown-fenced JSON, and partially malformed responses.
"""

import json
import re
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


def extract_json(raw: str) -> Optional[dict]:
    """
    Try to extract a JSON object from a string using layered strategies:
    1. Direct parse (clean JSON)
    2. Strip markdown code fences, then parse
    3. Regex extraction of first {...} block
    4. Return None if all fail
    """
    if not raw or not raw.strip():
        return None

    text = raw.strip()

    # Strategy 1: direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strategy 2: strip markdown fences
    fenced = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
    fenced = re.sub(r"```\s*$", "", fenced, flags=re.MULTILINE).strip()
    try:
        return json.loads(fenced)
    except json.JSONDecodeError:
        pass

    # Strategy 3: extract first {...} block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            # Try to fix common issues: trailing commas before } or ]
            fixed = _fix_trailing_commas(match.group())
            try:
                return json.loads(fixed)
            except json.JSONDecodeError:
                pass

    logger.warning("All JSON extraction strategies failed. Raw output:\n%s", raw[:500])
    return None


def _fix_trailing_commas(text: str) -> str:
    """Remove trailing commas before closing braces/brackets."""
    text = re.sub(r",\s*}", "}", text)
    text = re.sub(r",\s*]", "]", text)
    return text


def parse_agent_response(raw: str, stance: str, round_number: int) -> Optional[dict]:
    """
    Parse an agent's raw response into a dict.
    Falls back to a minimal valid structure if parsing fails entirely.
    """
    data = extract_json(raw)

    if data is not None:
        # Ensure required fields exist
        data.setdefault("stance", stance)
        data.setdefault("round_number", round_number)
        data.setdefault("argument_type", "rebuttal" if round_number > 1 else "opening")
        data.setdefault("key_claims", ["Argument point not parsed"])
        data.setdefault("evidence_or_reasoning", ["Reasoning not parsed"])
        data.setdefault("attack_on_opponent", None)
        data.setdefault("closing_line", "")
        data.setdefault("raw_text", raw[:1000])  # use raw as fallback prose
        return data

    # Hard fallback: construct minimal valid response from raw text
    logger.error("Agent response could not be parsed. Using fallback for %s round %d", stance, round_number)
    return {
        "stance": stance,
        "round_number": round_number,
        "argument_type": "rebuttal" if round_number > 1 else "opening",
        "key_claims": ["[Parse error — see raw_text]"],
        "evidence_or_reasoning": ["[Parse error — see raw_text]"],
        "attack_on_opponent": None,
        "closing_line": "",
        "raw_text": raw[:2000] if raw else "[No response received]",
    }


def parse_judge_verdict(raw: str, topic: str, debaters: list) -> Optional[dict]:
    """
    Parse the judge's raw response into a dict.
    Returns a minimal error verdict if parsing fails entirely.
    debaters: list of DebaterConfig objects
    """
    data = extract_json(raw)
    debater_ids = [d.id for d in debaters]

    def default_score_dict():
        return {did: _default_scores() for did in debater_ids}

    if data is not None:
        data.setdefault("topic", topic)

        # Ensure scores dict exists and has all debater IDs
        if "scores" not in data or not isinstance(data["scores"], dict):
            data["scores"] = default_score_dict()
        else:
            for did in debater_ids:
                if did not in data["scores"]:
                    data["scores"][did] = _default_scores()
                elif isinstance(data["scores"][did], dict):
                    for field in ("coherence", "evidence", "persuasiveness", "rebuttal_quality", "overall"):
                        data["scores"][did].setdefault(field, 5.0)

        # Ensure reasonings dict
        if "reasonings" not in data or not isinstance(data["reasonings"], dict):
            data["reasonings"] = {did: "[Reasoning not available]" for did in debater_ids}
        else:
            for did in debater_ids:
                data["reasonings"].setdefault(did, "[Reasoning not available]")

        # winner_id
        data.setdefault("winner_id", debater_ids[0] if debater_ids else "debater_0")

        # summary
        data.setdefault("summary", "[Summary not available]")

        # notable_strengths / notable_weaknesses
        if "notable_strengths" not in data or not isinstance(data["notable_strengths"], dict):
            data["notable_strengths"] = {did: "" for did in debater_ids}
        else:
            for did in debater_ids:
                data["notable_strengths"].setdefault(did, "")

        if "notable_weaknesses" not in data or not isinstance(data["notable_weaknesses"], dict):
            data["notable_weaknesses"] = {did: "" for did in debater_ids}
        else:
            for did in debater_ids:
                data["notable_weaknesses"].setdefault(did, "")

        return data

    logger.error("Judge verdict could not be parsed. Raw: %s", raw[:500])
    return {
        "topic": topic,
        "scores": default_score_dict(),
        "reasonings": {did: "[Parse error]" for did in debater_ids},
        "winner_id": debater_ids[0] if debater_ids else "debater_0",
        "summary": f"Judging failed due to parse error. Raw response: {raw[:300]}",
        "notable_strengths": {did: "" for did in debater_ids},
        "notable_weaknesses": {did: "" for did in debater_ids},
    }


def _default_scores() -> dict:
    return {
        "coherence": 5.0,
        "evidence": 5.0,
        "persuasiveness": 5.0,
        "rebuttal_quality": 5.0,
        "overall": 5.0,
    }
