"""Thin Groq wrapper used by Q&A, verification and drift modules."""
import os

import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

DEFAULT_MODEL = "openai/gpt-oss-20b"  # override via secret GROQ_MODEL if needed


def _secret(name: str) -> str | None:
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name)


def chat(system: str, user: str, temperature: float = 0.0, max_tokens: int = 1500) -> str:
    key = _secret("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is not set. Add it in Streamlit Settings -> Secrets.")
    model = _secret("GROQ_MODEL") or DEFAULT_MODEL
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
    return (resp.choices[0].message.content or "").strip()
