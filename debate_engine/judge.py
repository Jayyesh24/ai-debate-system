"""
JudgeAgent: evaluates the full debate transcript for N debaters.
"""

import logging
from debate_engine.schemas import JudgeVerdict, AgentScores, DebaterConfig
from debate_engine.prompts import (
    build_judge_system_prompt,
    build_judge_user_message,
    build_judge_transcript,
)
from utils.openai_client import chat_completion
from utils.parser import parse_judge_verdict

logger = logging.getLogger(__name__)


class JudgeAgent:
    def __init__(self, model: str, topic: str, debaters: list[DebaterConfig]):
        self.model    = model
        self.topic    = topic
        self.debaters = debaters
        self.debater_names = {d.id: d.name for d in debaters}

    def evaluate(self, rounds: list) -> JudgeVerdict:
        transcript    = build_judge_transcript(rounds, self.debater_names)
        system_prompt = build_judge_system_prompt(self.debaters)
        user_message  = build_judge_user_message(self.topic, transcript)

        logger.info("Judge evaluating %d-debater debate (%d rounds)…", len(self.debaters), len(rounds))

        raw = chat_completion(
            system_prompt=system_prompt,
            user_message=user_message,
            model=self.model,
            temperature=0.3,
            max_tokens=2000,
        )

        parsed = parse_judge_verdict(raw, self.topic, self.debaters)

        try:
            return JudgeVerdict(**parsed)
        except Exception as e:
            logger.error("JudgeVerdict validation failed: %s", e)
            default_scores = AgentScores(coherence=5, evidence=5, persuasiveness=5,
                                         rebuttal_quality=5, overall=5)
            return JudgeVerdict(
                topic=self.topic,
                scores={d.id: default_scores for d in self.debaters},
                reasonings={d.id: "[Evaluation error]" for d in self.debaters},
                winner_id=self.debaters[0].id,
                summary=f"Judging encountered an error: {e}",
                notable_strengths={d.id: "" for d in self.debaters},
                notable_weaknesses={d.id: "" for d in self.debaters},
            )
