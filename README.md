## SafetyRAGEval
AI Trust &amp; Safety and Specification-Drift Auditor for Embedded Engineering

<badge>Live Demo</badge> https://safetyrageval.streamlit.app/

<badge>exemple file </badge> [ESP32_datasheet_en.pdf](https://github.com/user-attachments/files/36597573/ESP32_datasheet_en.pdf)
query : 
1. What are the absolute maximum ratings of the ESP32?
2. What is the recommended operating temperature range?
3. What is the recommended operating voltage range?
4. What is the maximum cumulative IO output current?


<badge>exemple for comparison testing  </badge> [AUTOSAR Classic Platform 4.4.0 (2018).pdf](https://github.com/user-attachments/files/36604566/AUTOSAR.Classic.Platform.4.4.0.2018.pdf)  and [UTOSAR Classic Platform R25-11 (2025)UTOSAR Classic Platform R25-11 (2025).pdf](https://github.com/user-attachments/files/36604567/UTOSAR.Classic.Platform.R25-11.2025.UTOSAR.Classic.Platform.R25-11.2025.pdf)



# 🛡️ SafetyRAG-Eval

**AI Trust & Safety and Specification-Drift Auditor for Embedded Systems**

[![tests](https://github.com/rababeabdelhadi-eng/SafetyRAGEval/actions/workflows/tests.yml/badge.svg)](https://github.com/rababeabdelhadi-eng/SafetyRAGEval/actions)

**[Live demo](https://safetyrageval.streamlit.app/)** · Sample document: [ESP32 datasheet](https://github.com/user-attachments/files/36597573/ESP32_datasheet_en.pdf)

Embedded engineers rely on datasheets where one wrong number (a voltage limit, a temperature range) can damage hardware. SafetyRAG-Eval answers questions from the documentation with citations, verifies individual claims against the evidence, flags risky numbers, and detects parameter changes between specification revisions.

## Features

| Page | What it does |
|---|---|
| **Documents** | Upload PDF/TXT specs; parsed with PyMuPDF and indexed with page-level provenance |
| **Ask** | Evidence-grounded Q&A with inline citations; answers "Not found" when evidence is missing |
| **Verify** | Verdict (supported / contradicted / not enough evidence) plus a risk level |
| **Drift** | Compares two revisions: supply voltage, absolute maximum ratings, temperature, current, clock, RF power, memory |
| **Benchmark** | 14 labelled claims measure verdict accuracy and how many unsupported claims are flagged |
| **Dashboard** | Plotly charts of verdicts, risk levels, confusion matrix and the SQLite audit log |

## Screenshots

<!-- Drag and drop your screenshots here while editing this file. -->

## Architecture

```
PDF / TXT → PyMuPDF → overlapping chunks → Sentence Transformers → ChromaDB
                                                         │
          question / claim ──► retrieve top-k evidence ──┤
                                                         ▼
                                   Groq LLM (openai/gpt-oss-20b)
                                                         │
                                   deterministic numeric guardrail
                                                         ▼
                              verdict + risk level → SQLite audit log → Plotly dashboard
```

**Design choice: a numeric guardrail the LLM cannot override.** After the model gives a verdict, plain Python checks that every value and unit in the claim appears in the retrieved evidence. A claim the model calls *supported* but whose numbers are missing is escalated to HIGH risk.

## Benchmark results

14 labelled claims (7 supported, 4 contradicted, 3 unsupported) on a synthetic datasheet, using `openai/gpt-oss-20b` via Groq.

| Metric | Result |
|---|---|
| Verdict accuracy | XX% |
| Unsupported claims flagged | XX% |
| False alarms on supported claims | XX% |
| Unsafe passes | X |
| Numeric-guard catches | X |

## Tech stack

Streamlit · Groq API · Sentence Transformers (all-MiniLM-L6-v2) · ChromaDB · PyMuPDF · SQLite · Plotly · Pytest · GitHub Actions · Streamlit Community Cloud

## Run locally

```bash
pip install -r requirements.txt
# create .streamlit/secrets.toml containing: GROQ_API_KEY = "your_key"
streamlit run app.py
pytest -q
```

## Limitations

- The benchmark is small (14 claims, one synthetic document), so treat metrics as indicative, not statistically robust.
- The numeric check is a heuristic: it matches values and units within a short text window and can miss or over-flag in unusual table layouts.
- Documents and the vector index live in memory per session; the audit log resets when the hosted app restarts.
- Drift detection compares retrieved passages for a fixed list of key parameters, not every line of a document.
- Built to run on free tiers, so Groq rate limits apply.
