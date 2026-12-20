# Security and Robustness
 
This document explains what SafetyRAGEval checks to stay safe and stable when inputs are hostile, broken or unexpected. Every item below is covered by an automated test that runs in CI, with no real API calls and no API key.
 
## How to run the tests
 
```bash
pytest tests/test_security.py tests/test_robustness.py tests/test_secrets_scan.py
```
 
CI installs only `pytest`, `pymupdf` and `fpdf2`. Tests that need heavy libraries (such as ChromaDB) are skipped in CI instead of failing, and all Groq calls are mocked.
 
## 1. Security
 
| Risk | What could go wrong | How we handle it | Test file |
|---|---|---|---|
| Leaked API key | A Groq key is committed to the repository or shown in the UI | `.env` and `.streamlit/secrets.toml` are in `.gitignore`. A scan test fails if a key-like string appears in any repository text file | `tests/test_secrets_scan.py` |
| Key shown in errors or logs | An error message prints the key | A redaction helper in `src/security.py` masks key-like strings before text is shown or logged | `tests/test_security.py` |
| Unsafe upload | A non-PDF, oversized or disguised file is uploaded | Upload validation checks the file extension, the `%PDF` header and a maximum size. The Documents page shows a friendly error | `tests/test_security.py` |
| Path traversal in file names | A name such as `../../x.pdf` writes outside the data folder | A file name sanitiser removes path parts and unsafe characters | `tests/test_security.py` |
| Prompt injection | Text inside a datasheet tells the model to ignore its instructions | A heuristic detector flags suspicious phrases so they can be shown as a warning. Document text is treated as data, not as instructions | `tests/test_security.py` |
| SQL injection | Document names or claims with quotes or SQL fragments break or alter database queries | Names and claims containing SQL-like strings are stored and read back unchanged through the existing parameterised SQLite code | `tests/test_robustness.py` |
 
## 2. Robustness
 
| Situation | Expected behaviour | Test file |
|---|---|---|
| Empty, corrupt or truncated PDF | No crash; a clear message that the file cannot be read | `tests/test_robustness.py` |
| PDF with no extractable text (scanned) | No crash; the user is told no text was found | `tests/test_robustness.py` |
| Empty, whitespace-only or very long question | No crash; a clear message or a safe truncation | `tests/test_robustness.py` |
| Non-English or special-character question | No crash | `tests/test_robustness.py` |
| Question with no matching evidence | The system says the evidence is missing and does not invent an answer | `tests/test_robustness.py` |
| Groq timeout, rate limit, empty response or malformed JSON | A friendly error message, no traceback, and the API key is never printed | `tests/test_robustness.py` |
| Numeric claims with units, ranges, negatives, decimals, scientific notation, comma decimals or mismatched units | Parsed or rejected safely, without crashing | `tests/test_robustness.py` |
 
## 3. Design choices
 
- **Pure helpers.** The checks live in small pure-Python functions in `src/security.py` (standard library only), so they are fast to test and easy to explain.
- **Public behaviour only.** Robustness tests call the existing public functions and check that nothing crashes and the message is clear. They do not depend on internal details, so they keep passing when other parts of the project change.
- **No real services.** Tests never call the real Groq API and never need a key. Temporary SQLite databases are created in a temporary folder, never in `data/`.
 
## 4. Known limitations
 
- **Prompt-injection detection is a heuristic.** It catches common phrases and shows a warning. It cannot guarantee that every injection attempt is detected, and it is not a replacement for keeping document text clearly separated from the system instructions.
- **Key-pattern scanning** looks for known key formats. A secret in an unusual format could be missed.
- **File validation** checks the extension, header and size. It does not scan PDF contents for malware.
- **Scanned PDFs** are detected but not read: there is no OCR.
- **Tests marked `xfail`** record problems found in code owned by the evidence traceability task (Task 2). Each one states its reason in the test file.
 
## 5. Follow-up work
 
After the evidence traceability task (Task 2) is merged, a small follow-up change will:
- call the injection detector on document chunks inside the question-answering and verification code,
- fix the issues behind any `xfail` tests and remove those marks.
 
