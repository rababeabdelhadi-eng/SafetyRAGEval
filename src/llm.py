"""Thin Groq wrapper used by Q&A, verification and drift modules."""
import os

import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL = "llama-3.3-70b-versatile"


def get_api_key() -> str | None:
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return os.getenv("GROQ_API_KEY")


def chat(system: str, user: str, temperature: float = 0.0, max_tokens: int = 700) -> str:
    key = get_api_key()
    if not key:
        raise RuntimeError("GROQ_API_KEY is not set. Add it in Streamlit Settings -> Secrets.")
    resp = Groq(api_key=key).chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return resp.choices[0].message.content.strip()
