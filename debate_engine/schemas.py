from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class Stance(str, Enum):
    PRO = "pro"
    CON = "con"
    NEUTRAL = "neutral"


class ArgumentType(str, Enum):
    OPENING = "opening"
    REBUTTAL = "rebuttal"
    CLOSING = "closing"


class DebaterConfig(BaseModel):
    id: str                        # e.g. "debater_0"
    name: str                      # display name e.g. "Pro", "Con", "Analyst"
    stance: Stance
    model: str
    persona: Optional[str] = None


class AgentResponse(BaseModel):
    debater_id: str
    stance: Stance
    round_number: int
    argument_type: ArgumentType
    key_claims: list[str]
    evidence_or_reasoning: list[str]
    attack_on_opponent: Optional[str] = None
    closing_line: str
    raw_text: str


class AgentScores(BaseModel):
    coherence: float = Field(ge=0, le=10)
    evidence: float = Field(ge=0, le=10)
    persuasiveness: float = Field(ge=0, le=10)
    rebuttal_quality: float = Field(ge=0, le=10)
    overall: float = Field(ge=0, le=10)


class JudgeVerdict(BaseModel):
    topic: str
    scores: dict[str, AgentScores]       # debater_id -> scores
    reasonings: dict[str, str]            # debater_id -> evaluation text
    winner_id: str
    summary: str
    notable_strengths: dict[str, str]     # debater_id -> strength
    notable_weaknesses: dict[str, str]    # debater_id -> weakness


class DebateConfig(BaseModel):
    topic: str
    num_rounds: int = 3
    temperature: float = 0.8
    complexity: int = 3
    debaters: list[DebaterConfig]
    judge_model: str = "gpt-4o-mini"


class RoundEntry(BaseModel):
    round_number: int
    responses: list[AgentResponse]   # ordered by debater turn


class DebateState(BaseModel):
    config: DebateConfig
    rounds: list[RoundEntry] = []
    verdict: Optional[JudgeVerdict] = None
    status: str = "pending"


def default_debaters(model: str) -> list[DebaterConfig]:
    """Standard 2-debater Pro vs Con setup."""
    return [
        DebaterConfig(id="debater_0", name="Pro",  stance=Stance.PRO, model=model),
        DebaterConfig(id="debater_1", name="Con",  stance=Stance.CON, model=model),
    ]
