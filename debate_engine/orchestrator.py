"""
DebateOrchestrator: manages the full N-debater debate lifecycle.

Flow per round:
  For each debater in order:
    - agent sees completed rounds + responses from earlier debaters THIS round
    - streams prose chunks, then yields final AgentResponse
  Round complete → append RoundEntry
After all rounds → JudgeAgent evaluates → attach verdict
"""

import logging
from typing import Generator

from debate_engine.schemas import DebateConfig, DebateState, RoundEntry
from debate_engine.agent import DebateAgent
from debate_engine.judge import JudgeAgent

logger = logging.getLogger(__name__)


class DebateOrchestrator:
    def __init__(self, config: DebateConfig):
        self.config = config
        self.state  = DebateState(config=config)

        debater_names = {d.id: d.name for d in config.debaters}

        self.agents = [
            DebateAgent(
                config=d,
                topic=config.topic,
                temperature=config.temperature,
                total_rounds=config.num_rounds,
                complexity=config.complexity,
                debater_names=debater_names,
            )
            for d in config.debaters
        ]

        self.judge = JudgeAgent(
            model=config.judge_model,
            topic=config.topic,
            debaters=config.debaters,
        )

    def run(self) -> Generator[dict, None, DebateState]:
        """
        Yields events:
          {"event": "round_start",      "round": int}
          {"event": "agent_chunk",      "round": int, "debater_id": str, "chunk": str}
          {"event": "agent_done",       "round": int, "debater_id": str, "response": AgentResponse}
          {"event": "round_complete",   "round": int}
          {"event": "judging"}
          {"event": "complete",         "state": DebateState}
          {"event": "error",            "message": str}
        """
        self.state.status = "running"

        try:
            for round_num in range(1, self.config.num_rounds + 1):
                yield {"event": "round_start", "round": round_num}

                round_responses = []   # responses collected so far this round

                for agent in self.agents:
                    for item in agent.argue_streaming(
                        round_number=round_num,
                        completed_rounds=self.state.rounds,
                        current_round_so_far=round_responses,
                    ):
                        if isinstance(item, str):
                            yield {
                                "event":      "agent_chunk",
                                "round":      round_num,
                                "debater_id": agent.config.id,
                                "chunk":      item,
                            }
                        else:
                            response = item["response"]
                            round_responses.append(response)
                            yield {
                                "event":      "agent_done",
                                "round":      round_num,
                                "debater_id": agent.config.id,
                                "response":   response,
                            }

                self.state.rounds.append(
                    RoundEntry(round_number=round_num, responses=round_responses)
                )
                yield {"event": "round_complete", "round": round_num}

            self.state.status = "judging"
            yield {"event": "judging"}

            verdict = self.judge.evaluate(self.state.rounds)
            self.state.verdict = verdict
            self.state.status  = "complete"
            yield {"event": "complete", "state": self.state}

        except Exception as e:
            self.state.status = "error"
            logger.error("Orchestrator error: %s", e, exc_info=True)
            yield {"event": "error", "message": str(e)}

        return self.state
