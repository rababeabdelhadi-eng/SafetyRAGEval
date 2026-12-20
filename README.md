# SafetyRAGEval 
AI Trust &amp; Safety and Specification-Drift Auditor for Embedded Engineering

<badge>Live Demo</badge> https://safetyrageval.streamlit.app/

<badge>exemple file </badge> [ESP32_datasheet_en.pdf](https://github.com/user-attachments/files/36597573/ESP32_datasheet_en.pdf)
query : 
1. What are the absolute maximum ratings of the ESP32?
2. What is the recommended operating temperature range?
3. What is the recommended operating voltage range?
4. What is the maximum cumulative IO output current?

<img width="1347" height="538" alt="c2" src="https://github.com/user-attachments/assets/449d0bc2-d9c3-4942-af27-1ba42ffd740c" />
<img width="1298" height="513" alt="c1" src="https://github.com/user-attachments/assets/0a655f3f-8885-4e78-b2cd-e64e5ec48467" />
<img width="1337" height="559" alt="c3" src="https://github.com/user-attachments/assets/4e134daa-af8a-4e73-a221-9828bfb92fae" />



<badge>exemple for comparison testing  </badge> [Uploading STM32F103 (2018).pdf…]()  and  [Uploading STM32F103 (2025).pdf…]()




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
# SafetyRAGEval
 
AI Trust & Safety and Specification-Drift Auditor for Embedded Engineering
 
**Live Demo:** [https://safetyrageval.streamlit.app/](https://safetyrageval.streamlit.app/)
 
Example file: [ESP32_datasheet_en.pdf](https://github.com/user-attachments/files/36597573/ESP32_datasheet_en.pdf)
 
Example queries:
 
1. What are the absolute maximum ratings of the ESP32?
2. What is the recommended operating temperature range?
3. What is the recommended operating voltage range?
4. What is the maximum cumulative IO output current?
 
## Overview
 
Engineers rely on hardware datasheets to make safety-critical decisions, and a wrong voltage, current or temperature value can damage a board or create a hazard. SafetyRAGEval lets you upload datasheets (PDF) and then ask questions, verify claims, compare revisions and measure how trustworthy the answers are. Every answer is grounded in the uploaded document, and the app says so when the evidence is missing.
 
## Features
 
| Page | What it does |
|---|---|
| **Documents** | Upload and manage datasheets (PDF). Uploads are validated for type and size. |
| **Ask** | Ask a question and get an answer grounded in the datasheet, with the supporting evidence (document, page and text) shown next to it. |
| **Verify** | Check a claim against the datasheet and flag risky numeric claims, such as a wrong voltage, current or temperature. Supporting evidence is shown with each result. |
| **Drift** | Compare two revisions of a specification and highlight what changed. |
| **Benchmark** | Run a small question set and compute RAG evaluation metrics: retrieval hit rate, MRR, groundedness, answer correctness, abstention accuracy and latency. |
| **Dashboard** | Charts of the results, and a downloadable PDF audit report. |
 
### Highlights
 
- **Evidence traceability:** answers and verification results point back to the source document, page and text.
- **Evaluation metrics:** simple, explainable metrics that run without extra API calls, so the quality of the RAG pipeline can be measured and compared over time.
- **PDF audit report:** export the results as a PDF from the dashboard.
- **Security and robustness checks:** upload validation, file name sanitising, secret redaction, prompt-injection warnings and friendly error handling, all covered by automated tests. See [docs/security_robustness.md](docs/security_robustness.md).
 
## Tech stack
 
Python, Streamlit, Groq API (LLM inference, model `openai/gpt-oss-20b`), Sentence Transformers (embeddings), ChromaDB (vector store), PyMuPDF (PDF reading), Pandas, Plotly, SQLite, fpdf2 (PDF reports), python-dotenv, Pytest.
 
Everything runs on free tiers.
 
## Project structure
 
```
.
├── app.py                 # Streamlit entry point
├── pages/                 # Streamlit pages
│   ├── 1_Documents.py
│   ├── 2_Ask.py
│   ├── 3_Verify.py
│   ├── 4_Drift.py
│   ├── 5_Benchmark.py
│   └── 6_Dashboard.py
├── src/                   # Core logic
│   ├── ingest.py          # PDF reading and chunking
│   ├── store.py           # Vector store (ChromaDB)
│   ├── qa.py              # Question answering (RAG)
│   ├── verify.py          # Claim verification
│   ├── drift.py           # Specification drift comparison
│   ├── bench.py           # Benchmark runner
│   ├── metrics.py         # Evaluation metrics
│   ├── report.py          # PDF audit report
│   ├── security.py        # Upload, file name, secret and injection checks
│   ├── llm.py             # Groq client with error handling
│   └── db.py              # SQLite storage
├── tests/                 # Pytest test suite
├── docs/                  # Extra documentation
├── data/                  # Local data
├── samples/               # Sample files
├── .github/workflows/     # CI
└── requirements.txt
```
 
## Getting started
 
1. Clone the repository and open the folder:
 
   ```bash
   git clone https://github.com/rababeabdelhadi-eng/SafetyRAGEval.git
   cd SafetyRAGEval
   ```
 
2. Create a virtual environment and install the dependencies:
 
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
 
3. Add your Groq API key. Create a `.env` file in the project root:
 
   ```
   GROQ_API_KEY=your_key_here
   ```
 
   On Streamlit Cloud, add the same key in the app's secrets instead. Never commit `.env` or `.streamlit/secrets.toml`; both are listed in `.gitignore`.
 
4. Run the app:
 
   ```bash
   streamlit run app.py
   ```
 
5. Open the **Documents** page, upload a datasheet (for example the ESP32 file above), then try the example queries on the **Ask** page.
 
## Tests and CI
 
Run the test suite with:
 
```bash
pytest
```
 
GitHub Actions runs the tests on every push and pull request. The CI environment installs only `pytest`, `pymupdf` and `fpdf2`, so the tests do not call the Groq API, need no API key, and skip anything that requires heavy libraries.
 
## Security
 
The project treats uploaded documents and model output as untrusted input. The checks, what each test proves and the known limitations are described in [docs/security_robustness.md](docs/security_robustness.md).
 
## Known limitations
 
- Prompt-injection detection is a heuristic. It shows a warning for common patterns but cannot guarantee that every attempt is caught.
- Scanned PDFs without a text layer are detected but not read (no OCR).
- Evaluation metrics are lexical proxies for answer quality, not a full replacement for human review.
 
## Future work
 
- Wire the security helpers directly into the question-answering and verification code.
- Add evidence-based metrics such as citation coverage and page-level hit rate.
- Improve audit history and integration across pages.
