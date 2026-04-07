from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class Stance(str, Enum):
    PRO = "pro"
    CON = "con"


class ArgumentType(str, Enum):
    OPENING = "opening"
    REBUTTAL = "rebuttal"
    CLOSING = "closing"


class AgentResponse(BaseModel):
    stance: Stance
    round_number: int
    argument_type: ArgumentType
    key_claims: list[str]
    evidence_or_reasoning: list[str]
    attack_on_opponent: Optional[str] = None
    closing_line: str
    raw_text: str  # Full prose argument for display


class AgentScores(BaseModel):
    coherence: float = Field(ge=0, le=10)
    evidence: float = Field(ge=0, le=10)
    persuasiveness: float = Field(ge=0, le=10)
    rebuttal_quality: float = Field(ge=0, le=10)
    overall: float = Field(ge=0, le=10)


class JudgeVerdict(BaseModel):
    topic: str
    pro_scores: AgentScores
    con_scores: AgentScores
    pro_reasoning: str
    con_reasoning: str
    winner: Stance
    summary: str
    notable_strengths: dict[str, str]   # {"pro": "...", "con": "..."}
    notable_weaknesses: dict[str, str]  # {"pro": "...", "con": "..."}


class DebateConfig(BaseModel):
    topic: str
    num_rounds: int = 3
    model: str = "gpt-4o-mini"
    temperature: float = 0.8
    pro_persona: Optional[str] = None
    con_persona: Optional[str] = None


class RoundEntry(BaseModel):
    round_number: int
    pro_response: AgentResponse
    con_response: AgentResponse


class DebateState(BaseModel):
    config: DebateConfig
    rounds: list[RoundEntry] = []
    verdict: Optional[JudgeVerdict] = None
    # pending | running | judging | complete | error
    status: str = "pending"
