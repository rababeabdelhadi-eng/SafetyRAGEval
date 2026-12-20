"""Thin Groq wrapper used by Q&A, verification and drift modules."""
import os
import re

import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from src.security import redact_secrets

load_dotenv()

DEFAULT_MODEL = "openai/gpt-oss-20b"  # override via secret GROQ_MODEL if needed


class LLMError(RuntimeError):
    """A short, friendly and key-free message about an AI service problem."""


def _secret(name: str) -> str | None:
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name)


def _friendly_error(error: Exception) -> str:
    """Turn a Groq/network exception into a short message the user can act on."""
    name = type(error).__name__.lower()
    text = str(error)
    low = text.lower()
    if "timeout" in name or "timed out" in low:
        return "The AI service timed out. Please try again in a moment."
    if "authentication" in name or re.search(r"\b401\b", low) or "invalid api key" in low:
        return "The AI service rejected the API key. Check GROQ_API_KEY in Settings -> Secrets."
    # keep "429" and "rate" in this text: the benchmark retry looks for them
    if "ratelimit" in name or re.search(r"\b429\b", low) or "rate limit" in low or "rate_limit" in low:
        return "The AI service is rate-limited (error 429). Please wait a minute and try again."
    if "connection" in name:
        return "Could not reach the AI service. Check the internet connection and try again."
    return "The AI service request failed: " + redact_secrets(text)[:200]


def chat(system: str, user: str, temperature: float = 0.0, max_tokens: int = 1500,
         raise_on_empty: bool = False) -> str:
    key = _secret("GROQ_API_KEY")
    if not key:
        raise LLMError("GROQ_API_KEY is not set. Add it in Streamlit Settings -> Secrets.")
    model = _secret("GROQ_MODEL") or DEFAULT_MODEL
    try:
        resp = Groq(api_key=key).chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
            max_tokens=max_tokens,  # reasoning tokens count toward this limit
            extra_body={"reasoning_effort": "low"},
        )
        choices = getattr(resp, "choices", None) or []
        text = ((choices[0].message.content if choices else "") or "").strip()
    except Exception as error:
        message = redact_secrets(_friendly_error(error)).replace(key, "[REDACTED]")
        raise LLMError(message) from None  # hide the original error (it may contain the key)
    if not text and raise_on_empty:
        raise LLMError("The AI service returned an empty response. Please try again.")
    return text
