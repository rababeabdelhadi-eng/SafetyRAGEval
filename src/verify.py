"""Claim verification: LLM verdict + deterministic numeric and risk checks."""
import json
import re

from src.evidence import build_evidence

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
QUANTITY = re.compile(rf"([-+]?\d+(?:\.\d+)?)\s*({UNITS})(?![A-Za-z])")
UNIT_TOKEN = re.compile(rf"(?<![A-Za-z])({UNITS})(?![A-Za-z])")
NUM_ANY = re.compile(r"(?<![A-Za-z\d.])[-+]?\d+(?:\.\d+)?")
RISKY_WORDS = re.compile(
    r"\b(always|never|guaranteed?|safe|unlimited|no limit|any condition|all conditions)\b", re.I
)
UNIT_WINDOW = 25  # chars after a number in which its unit must appear (table layouts split them)


def normalize(text: str) -> str:
    """Unify dash characters and thousand separators so numbers compare cleanly."""
    for ch in "–−—‑":
        text = text.replace(ch, "-")
    return re.sub(r"(?<=\d),(?=\d{3})", "", text)


def extract_numbers(text: str) -> set[float]:
    """Absolute numeric values in the text (sign ignored to tolerate dash variants)."""
    return {abs(float(m)) for m in NUM_ANY.findall(normalize(text))}


def quantities(text: str) -> set[tuple[float, str]]:
    """(value, unit) pairs such as (3.6, 'V')."""
    return {(abs(float(v)), u) for v, u in QUANTITY.findall(normalize(text))}


def quantity_in_evidence(value: float, unit: str, evidence: str) -> bool:
    """True if `value` appears in the evidence with `unit` shortly after it."""
    ev = normalize(evidence)
    for m in NUM_ANY.finditer(ev):
        if abs(float(m.group())) != value:
            continue
        window = ev[m.end(): m.end() + UNIT_WINDOW]
        if any(u.group(1) == unit for u in UNIT_TOKEN.finditer(window)):
            return True
    return False


def find_missing(claim: str, evidence: str) -> list[str]:
    """Claim values (with units where given) that the evidence does not contain."""
    q = quantities(claim)
    missing = [f"{v:g} {u}" for v, u in sorted(q) if not quantity_in_evidence(v, u, evidence)]
    bare = extract_numbers(claim) - {v for v, _ in q}
    missing += [f"{n:g}" for n in sorted(bare - extract_numbers(evidence))]
    return missing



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
        "evidence_index": (
            idx if isinstance(idx, int) and not isinstance(idx, bool)
            else None
        ),
        "reason": str(data.get("reason", "")),
    }



def assess_risk(verdict: str, claim: str, evidence_text: str) -> dict:
    """Deterministic checks that do not trust the LLM."""
    missing = find_missing(claim, evidence_text)
    has_electrical = bool(quantities(claim))
    risky = sorted({m.lower() for m in RISKY_WORDS.findall(claim)})

    reasons = []
    if missing:
        reasons.append("Values in the claim not found in the retrieved evidence: " + ", ".join(missing))
        if verdict == "SUPPORTED":
            reasons.append("The model said SUPPORTED, but the numeric check disagrees.")
    if verdict == "CONTRADICTED":
        reasons.append("The retrieved evidence contradicts this claim.")
    elif verdict == "NOT_ENOUGH_EVIDENCE" and has_electrical:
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
    """Verify a claim against retrieved document evidence."""

    if not isinstance(claim, str) or not claim.strip():
        raise ValueError("claim must not be empty.")

    if k <= 0:
        raise ValueError("k must be positive.")

    hits = [
        h for h in store.query(claim, k=k)
        if h["score"] >= MIN_SCORE
    ]

    if hits:
        from src.llm import chat

        context = "\n\n".join(
            f"[{i}] ({h['doc_id']}, page {h['page']})\n{h['text']}"
            for i, h in enumerate(hits, 1)
        )

        parsed = parse_verdict(
            chat(SYSTEM, f"CLAIM: {claim}\n\nSOURCES:\n{context}")
        )

        idx = parsed["evidence_index"]

        if idx is not None and not 1 <= idx <= len(hits):
            parsed["verdict"] = "NOT_ENOUGH_EVIDENCE"
            parsed["evidence_index"] = None
            parsed["reason"] = "The model returned an invalid evidence reference."

    else:
        parsed = {
            "verdict": "NOT_ENOUGH_EVIDENCE",
            "evidence_index": None,
            "reason": "No relevant passages were retrieved.",
        }

    evidence_text = "\n".join(h["text"] for h in hits)

    cited = {parsed["evidence_index"]} if parsed["evidence_index"] is not None else set()

    return {
        "claim": claim,
        "sources": hits,
        **parsed,
        **assess_risk(parsed["verdict"], claim, evidence_text),
        "evidence": build_evidence(hits, cited),
    }
