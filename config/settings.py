import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    DEFAULT_MODEL: str = os.getenv("DEFAULT_MODEL", "gpt-4o-mini")
    DEFAULT_TEMPERATURE: float = float(os.getenv("DEFAULT_TEMPERATURE", "0.8"))
    MAX_ROUNDS: int = int(os.getenv("MAX_ROUNDS", "6"))
    MIN_ROUNDS: int = 1
    REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "60"))
    MAX_RETRIES: int = 2

    AVAILABLE_MODELS: list = [
        "gpt-4o-mini",
        "gpt-4o",
        "gpt-4-turbo",
    ]

    DEFAULT_PRO_PERSONA: str = "Confident policy expert who argues with structured logic and real-world evidence"
    DEFAULT_CON_PERSONA: str = "Sharp critical thinker who challenges assumptions and highlights unintended consequences"


settings = Settings()
