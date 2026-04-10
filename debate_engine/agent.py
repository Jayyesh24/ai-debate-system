"""
DebateAgent: one debater (pro, con, or neutral).
Takes a DebaterConfig and produces streaming AgentResponse objects.
"""

import logging
from debate_engine.schemas import AgentResponse, DebaterConfig, ArgumentType
from debate_engine.prompts import (
    build_agent_system_prompt,
    build_agent_user_message,
    build_debate_history,
    STREAM_DELIMITER,
)
from utils.openai_client import stream_chat_completion
from utils.parser import parse_agent_response

logger = logging.getLogger(__name__)


class DebateAgent:
    def __init__(
        self,
        config: DebaterConfig,
        topic: str,
        temperature: float,
        total_rounds: int,
        complexity: int,
        debater_names: dict,   # {debater_id: name} for history rendering
    ):
        self.config = config
        self.topic = topic
        self.temperature = temperature
        self.total_rounds = total_rounds
        self.complexity = complexity
        self.debater_names = debater_names

    def _get_argument_type(self, round_number: int) -> ArgumentType:
        if round_number == 1:
            return ArgumentType.OPENING
        if round_number == self.total_rounds:
            return ArgumentType.CLOSING
        return ArgumentType.REBUTTAL

    def argue_streaming(
        self,
        round_number: int,
        completed_rounds: list,
        current_round_so_far: list,
    ):
        """
        Generator. Yields:
          str  — prose chunks to display word-by-word
          dict — {"done": True, "response": AgentResponse} when finished
        """
        argument_type = self._get_argument_type(round_number)

        history = build_debate_history(
            completed_rounds=completed_rounds,
            current_round_so_far=current_round_so_far,
            debater_names=self.debater_names,
        )

        system_prompt = build_agent_system_prompt(
            stance=self.config.stance.value,
            name=self.config.name,
            topic=self.topic,
            persona=self.config.persona or "",
            round_number=round_number,
            argument_type=argument_type.value,
            complexity=self.complexity,
        )
        user_message = build_agent_user_message(
            round_number=round_number,
            total_rounds=self.total_rounds,
            argument_type=argument_type.value,
            debate_history=history,
        )

        logger.info(
            "Agent [%s / %s] streaming round %d…",
            self.config.name, self.config.stance.value, round_number,
        )

        accumulated   = ""
        yielded_up_to = 0
        prose_done    = False
        delim_len     = len(STREAM_DELIMITER)

        for chunk in stream_chat_completion(
            system_prompt=system_prompt,
            user_message=user_message,
            model=self.config.model,
            temperature=self.temperature,
        ):
            accumulated += chunk

            if not prose_done:
                if STREAM_DELIMITER in accumulated:
                    delim_pos = accumulated.index(STREAM_DELIMITER)
                    if delim_pos > yielded_up_to:
                        yield accumulated[yielded_up_to:delim_pos]
                    prose_done = True
                else:
                    safe_end = max(yielded_up_to, len(accumulated) - delim_len)
                    if safe_end > yielded_up_to:
                        yield accumulated[yielded_up_to:safe_end]
                        yielded_up_to = safe_end

        # Parse
        parts     = accumulated.split(STREAM_DELIMITER, 1)
        prose     = parts[0].strip()
        json_part = parts[1].strip() if len(parts) > 1 else accumulated

        parsed = parse_agent_response(json_part, self.config.stance.value, round_number)
        parsed["debater_id"]   = self.config.id
        parsed["stance"]       = self.config.stance.value
        parsed["round_number"] = round_number
        parsed["argument_type"] = argument_type.value
        parsed["raw_text"]     = prose or parsed.get("raw_text", accumulated[:2000])

        try:
            response = AgentResponse(**parsed)
        except Exception as e:
            logger.error("AgentResponse validation failed: %s", e)
            parsed.setdefault("key_claims", ["[Error]"])
            parsed.setdefault("evidence_or_reasoning", ["[Error]"])
            parsed.setdefault("closing_line", "")
            response = AgentResponse(**parsed)

        yield {"done": True, "response": response}
