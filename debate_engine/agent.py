"""
DebateAgent: one opinionated debater (pro or con).
Responsible for building its own prompts and returning validated AgentResponse objects.
"""

import logging
from debate_engine.schemas import AgentResponse, Stance, ArgumentType
from debate_engine.prompts import (
    build_agent_system_prompt,
    build_agent_user_message,
    build_debate_history,
)
from utils.openai_client import chat_completion
from utils.parser import parse_agent_response

logger = logging.getLogger(__name__)


class DebateAgent:
    def __init__(
        self,
        stance: Stance,
        topic: str,
        persona: str,
        model: str,
        temperature: float,
        total_rounds: int,
    ):
        self.stance = stance
        self.topic = topic
        self.persona = persona
        self.model = model
        self.temperature = temperature
        self.total_rounds = total_rounds

    def _get_argument_type(self, round_number: int) -> ArgumentType:
        if round_number == 1:
            return ArgumentType.OPENING
        if round_number == self.total_rounds:
            return ArgumentType.CLOSING
        return ArgumentType.REBUTTAL

    def argue(self, round_number: int, prior_rounds: list) -> AgentResponse:
        """
        Generate an argument for the given round.
        prior_rounds: list of RoundEntry objects already completed.
        """
        argument_type = self._get_argument_type(round_number)
        history = build_debate_history(prior_rounds)

        system_prompt = build_agent_system_prompt(
            stance=self.stance.value,
            topic=self.topic,
            persona=self.persona,
            round_number=round_number,
            argument_type=argument_type.value,
        )
        user_message = build_agent_user_message(
            round_number=round_number,
            total_rounds=self.total_rounds,
            argument_type=argument_type.value,
            debate_history=history,
        )

        logger.info("Agent [%s] generating round %d (%s)...", self.stance.value, round_number, argument_type.value)

        raw = chat_completion(
            system_prompt=system_prompt,
            user_message=user_message,
            model=self.model,
            temperature=self.temperature,
        )

        parsed = parse_agent_response(raw, self.stance.value, round_number)

        # Validate and construct the Pydantic model (coerces types, raises on invalid)
        try:
            return AgentResponse(**parsed)
        except Exception as e:
            logger.error("AgentResponse validation failed for %s round %d: %s", self.stance.value, round_number, e)
            # Force a safe fallback
            parsed["stance"] = self.stance.value
            parsed["round_number"] = round_number
            parsed["argument_type"] = argument_type.value
            parsed["key_claims"] = parsed.get("key_claims", ["[Error]"])
            parsed["evidence_or_reasoning"] = parsed.get("evidence_or_reasoning", ["[Error]"])
            parsed["closing_line"] = parsed.get("closing_line", "")
            parsed["raw_text"] = parsed.get("raw_text", "[Response unavailable]")
            return AgentResponse(**parsed)
