"""
DebateOrchestrator: manages the full debate lifecycle.

Flow:
  1. Receive DebateConfig
  2. Instantiate Pro agent, Con agent, Judge agent
  3. For each round: get Pro argument → get Con argument → append RoundEntry
  4. After all rounds: call Judge → attach verdict
  5. Yield progress events so the UI can update in real-time
"""

import logging
from typing import Generator

from config.settings import settings
from debate_engine.schemas import (
    DebateConfig,
    DebateState,
    RoundEntry,
    Stance,
)
from debate_engine.agent import DebateAgent
from debate_engine.judge import JudgeAgent

logger = logging.getLogger(__name__)


class DebateOrchestrator:
    def __init__(self, config: DebateConfig):
        self.config = config
        self.state = DebateState(config=config)

        pro_persona = config.pro_persona or settings.DEFAULT_PRO_PERSONA
        con_persona = config.con_persona or settings.DEFAULT_CON_PERSONA

        self.pro_agent = DebateAgent(
            stance=Stance.PRO,
            topic=config.topic,
            persona=pro_persona,
            model=config.model,
            temperature=config.temperature,
            total_rounds=config.num_rounds,
        )
        self.con_agent = DebateAgent(
            stance=Stance.CON,
            topic=config.topic,
            persona=con_persona,
            model=config.model,
            temperature=config.temperature,
            total_rounds=config.num_rounds,
        )
        self.judge = JudgeAgent(model=config.model, topic=config.topic)

    def run(self) -> Generator[dict, None, DebateState]:
        """
        Run the full debate, yielding progress events after each agent response.
        Consumers (e.g. Streamlit) iterate over this generator to update the UI.

        Yielded event shapes:
          {"event": "round_start",    "round": int}
          {"event": "pro_done",       "round": int, "response": AgentResponse}
          {"event": "con_done",       "round": int, "response": AgentResponse}
          {"event": "round_complete", "round": int, "entry": RoundEntry}
          {"event": "judging"}
          {"event": "complete",       "state": DebateState}
          {"event": "error",          "message": str}
        """
        self.state.status = "running"

        try:
            for round_num in range(1, self.config.num_rounds + 1):
                yield {"event": "round_start", "round": round_num}

                # Pro argues
                pro_response = self.pro_agent.argue(
                    round_number=round_num,
                    prior_rounds=self.state.rounds,
                )
                yield {"event": "pro_done", "round": round_num, "response": pro_response}

                # Con argues (has access to pro's response via updated history)
                # We pass rounds so far; con sees pro's current round arg via history
                con_response = self.con_agent.argue(
                    round_number=round_num,
                    prior_rounds=self.state.rounds + [
                        # Temporary entry so con sees pro's current argument
                        _partial_round(round_num, pro_response)
                    ],
                )
                yield {"event": "con_done", "round": round_num, "response": con_response}

                entry = RoundEntry(
                    round_number=round_num,
                    pro_response=pro_response,
                    con_response=con_response,
                )
                self.state.rounds.append(entry)
                yield {"event": "round_complete", "round": round_num, "entry": entry}

            # Judging phase
            self.state.status = "judging"
            yield {"event": "judging"}

            verdict = self.judge.evaluate(self.state.rounds)
            self.state.verdict = verdict
            self.state.status = "complete"

            yield {"event": "complete", "state": self.state}

        except Exception as e:
            self.state.status = "error"
            logger.error("Orchestrator error: %s", e, exc_info=True)
            yield {"event": "error", "message": str(e)}

        return self.state


def _partial_round(round_num: int, pro_response) -> object:
    """
    Create a minimal round-like object so Con can see Pro's current argument
    in the history builder, without yet having Con's response.
    """
    class PartialRound:
        def __init__(self):
            self.round_number = round_num
            self.pro_response = pro_response
            self.con_response = None  # not used by build_debate_history

    class PartialProResponse:
        def __init__(self):
            self.raw_text = pro_response.raw_text

    # Reuse build_debate_history's duck-typing: it accesses .round_number,
    # .pro_response.raw_text, .con_response.raw_text
    # We need a fake con_response too
    class FakeCon:
        raw_text = "[Con has not yet responded this round]"

    p = PartialRound()
    p.con_response = FakeCon()
    return p
