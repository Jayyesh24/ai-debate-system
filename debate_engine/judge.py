"""
JudgeAgent: evaluates the full debate transcript and returns a structured verdict.
Runs once, after all debate rounds are complete.
"""

import logging
from debate_engine.schemas import JudgeVerdict
from debate_engine.prompts import (
    JUDGE_SYSTEM_PROMPT,
    build_judge_user_message,
    build_judge_transcript,
)
from utils.openai_client import chat_completion
from utils.parser import parse_judge_verdict

logger = logging.getLogger(__name__)


class JudgeAgent:
    def __init__(self, model: str, topic: str):
        self.model = model
        self.topic = topic

    def evaluate(self, rounds: list) -> JudgeVerdict:
        """
        Takes all completed RoundEntry objects, builds a transcript,
        calls the judge model, and returns a validated JudgeVerdict.
        """
        transcript = build_judge_transcript(rounds)
        user_message = build_judge_user_message(self.topic, transcript)

        logger.info("Judge evaluating debate (%d rounds)...", len(rounds))

        raw = chat_completion(
            system_prompt=JUDGE_SYSTEM_PROMPT,
            user_message=user_message,
            model=self.model,
            temperature=0.3,  # Low temp for consistent, analytical scoring
            max_tokens=1800,
        )

        parsed = parse_judge_verdict(raw, self.topic)

        try:
            return JudgeVerdict(**parsed)
        except Exception as e:
            logger.error("JudgeVerdict validation failed: %s", e)
            # Rebuild with safe defaults
            from debate_engine.schemas import AgentScores, Stance
            return JudgeVerdict(
                topic=self.topic,
                pro_scores=AgentScores(coherence=5, evidence=5, persuasiveness=5, rebuttal_quality=5, overall=5),
                con_scores=AgentScores(coherence=5, evidence=5, persuasiveness=5, rebuttal_quality=5, overall=5),
                pro_reasoning="[Evaluation error]",
                con_reasoning="[Evaluation error]",
                winner=Stance.PRO,
                summary=f"Judging encountered an error: {e}",
                notable_strengths={"pro": "", "con": ""},
                notable_weaknesses={"pro": "", "con": ""},
            )
