"""Claim verification: LLM verdict + deterministic numeric and risk checks."""
import json
import re

from src.llm import chat

MIN_SCORE = 0.3
VERDICTS = {"SUPPORTED", "CONTRADICTED", "NOT_ENOUGH_EVIDENCE"}

SYSTEM = """You are a strict fact-checker for embedded-systems documentation.
Given a CLAIM and numbered SOURCES, decide:
- SUPPORTED: the sources explicitly state the claim (all numbers, units and conditions match).
- CONTRADICTED: the sources state something that conflicts with the claim.
- NOT_ENOUGH_EVIDENCE: the sources do not clearly confirm or refute it.
Be strict: if a number, unit or condition is not in the sources, it is not supported.
Reply with ONLY a JSON object:
{"verdict": "SUPPORTED|CONTRADICTED|NOT_ENOUGH_EVIDENCE", "evidence_index": <source number or null>, "reason": "<one sentence>"}"""

UNITS = r"GHz|MHz|kHz|Hz|mV|mA|mW|µA|uA|µs|us|ms|dBm|ksps|Msps|KB|MB|°C|°F|V|A|W|s|%|Ω"
NUM_UNIT = re.compile(rf"[-+]?\d+(?:\.\d+)?\s*(?:{UNITS})(?![A-Za-z])")
NUM_ANY = re.compile(r"(?<![A-Za-z\d.])[-+]?\d+(?:\.\d+)?")
RISKY_WORDS = re.compile(
    r"\b(always|never|guaranteed?|safe|unlimited|no limit|any condition|all conditions)\b", re.I
)


def normalize(text: str) -> str:
    """Unify dash characters and thousand separators so numbers compare cleanly."""
    for ch in "–−—‑":
        text = text.replace(ch, "-")
    return re.sub(r"(?<=\d),(?=\d{3})", "", text)


def extract_numbers(text: str) -> set[float]:
    """Absolute numeric values in the text (sign ignored to tolerate dash variants)."""
    return {abs(float(m)) for m in NUM_ANY.findall(normalize(text))}


def parse_verdict(raw: str) -> dict:
    m = re.search(r"\{.*\}", raw, re.S)
    try:
        data = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        data = {}
    verdict = str(data.get("verdict", "")).upper()
    if verdict not in VERDICTS:
        verdict = "NOT_ENOUGH_EVIDENCE"
        data.setdefault("reason", "Model reply could not be parsed.")
    idx = data.get("evidence_index")
    return {
        "verdict": verdict,
        "evidence_index": idx if isinstance(idx, int) else None,
        "reason": str(data.get("reason", "")),
    }


def assess_risk(verdict: str, claim: str, evidence_text: str) -> dict:
    """Deterministic checks that do not trust the LLM."""
    missing = sorted(extract_numbers(claim) - extract_numbers(evidence_text))
    has_electrical = bool(NUM_UNIT.search(normalize(claim)))
    risky = sorted({m.lower() for m in RISKY_WORDS.findall(claim)})

    reasons = []
    if missing:
        reasons.append("Numbers in the claim not found in the retrieved evidence: "
                       + ", ".join(f"{n:g}" for n in missing))
        if verdict == "SUPPORTED":
            reasons.append("The model said SUPPORTED, but the numeric check disagrees.")
    if verdict != "SUPPORTED" and has_electrical:
        reasons.append("Unverified electrical/physical value: check the datasheet manually.")
    if risky:
        reasons.append("Absolute wording used: " + ", ".join(risky))

    if missing or (verdict != "SUPPORTED" and has_electrical):
        level = "HIGH"
    elif verdict != "SUPPORTED" or risky:
        level = "MEDIUM"
    else:
        level = "LOW"
    return {"risk": level, "missing_numbers": missing, "risky_words": risky, "risk_reasons": reasons}


def verify_claim(store, claim: str, k: int = 5) -> dict:
    hits = [h for h in store.query(claim, k=k) if h["score"] >= MIN_SCORE]

    if hits:
        context = "\n\n".join(
            f"[{i}] ({h['doc_id']}, page {h['page']})\n{h['text']}" for i, h in enumerate(hits, 1)
        )
        parsed = parse_verdict(chat(SYSTEM, f"CLAIM: {claim}\n\nSOURCES:\n{context}"))
    else:
        parsed = {"verdict": "NOT_ENOUGH_EVIDENCE", "evidence_index": None,
                  "reason": "No relevant passages were retrieved."}

    evidence_text = "\n".join(h["text"] for h in hits)
    return {"claim": claim, "sources": hits, **parsed, **assess_risk(parsed["verdict"], claim, evidence_text)}
