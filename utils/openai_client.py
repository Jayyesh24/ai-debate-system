"""
Thin wrapper around the OpenAI Python SDK (v1+).
Handles retries and surfaces clean errors.
"""

import logging
import time
from typing import Optional, Generator

from openai import OpenAI, APIError, RateLimitError, APITimeoutError
from config.settings import settings

logger = logging.getLogger(__name__)

_client: Optional[OpenAI] = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        if not settings.OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY is not set. Add it to your .env file or environment."
            )
        _client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            timeout=settings.REQUEST_TIMEOUT,
        )
    return _client


def chat_completion(
    system_prompt: str,
    user_message: str,
    model: str = None,
    temperature: float = None,
    max_tokens: int = 1500,
) -> str:
    """
    Make a chat completion call. Returns the assistant's message content as a string.
    Retries on transient errors (rate limit, timeout) up to MAX_RETRIES times.
    """
    model = model or settings.DEFAULT_MODEL
    temperature = temperature if temperature is not None else settings.DEFAULT_TEMPERATURE
    client = get_client()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]

    last_error = None
    for attempt in range(1, settings.MAX_RETRIES + 2):  # +2: initial + retries
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            content = response.choices[0].message.content
            if not content:
                raise ValueError("OpenAI returned an empty response.")
            return content.strip()

        except RateLimitError as e:
            wait = 2 ** attempt
            logger.warning("Rate limited. Retrying in %ds (attempt %d)...", wait, attempt)
            last_error = e
            time.sleep(wait)

        except APITimeoutError as e:
            logger.warning("Request timed out (attempt %d).", attempt)
            last_error = e
            time.sleep(2)

        except APIError as e:
            logger.error("OpenAI API error: %s", e)
            raise RuntimeError(f"OpenAI API error: {e}") from e

    raise RuntimeError(
        f"OpenAI request failed after {settings.MAX_RETRIES + 1} attempts. Last error: {last_error}"
    )


def stream_chat_completion(
    system_prompt: str,
    user_message: str,
    model: str = None,
    temperature: float = None,
    max_tokens: int = 1500,
) -> Generator[str, None, None]:
    """
    Stream a chat completion. Yields text chunks as they arrive from the API.
    Raises RuntimeError on API errors.
    """
    model = model or settings.DEFAULT_MODEL
    temperature = temperature if temperature is not None else settings.DEFAULT_TEMPERATURE
    client = get_client()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]

    try:
        stream = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
    except RateLimitError as e:
        raise RuntimeError(f"Rate limited: {e}") from e
    except APITimeoutError as e:
        raise RuntimeError(f"Request timed out: {e}") from e
    except APIError as e:
        raise RuntimeError(f"OpenAI API error: {e}") from e
