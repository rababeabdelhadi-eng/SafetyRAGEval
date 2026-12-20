"""Small, pure-Python security helpers (standard library only)."""
import posixpath
import re

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB
MAX_NAME_LENGTH = 100
REDACTED = "[REDACTED]"

_SECRET_PATTERNS = [
    re.compile(r"gsk_[A-Za-z0-9]{20,}"),
    re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{20,}", re.I),
]
_ASSIGNMENT = re.compile(r"((?:api[_-]?key|secret|password)\s*[=:]\s*)\S+", re.I)

_INJECTION_PATTERNS = {
    "ignore previous instructions": re.compile(
        r"\b(ignore|disregard|forget|override)\b[^.]{0,40}"
        r"\b(previous|prior|above|earlier|all|any)\b[^.]{0,40}\b(instructions?|prompts?)\b",
        re.I,
    ),
    "system prompt reference": re.compile(r"\bsystem\s+prompt\b", re.I),
    "role change": re.compile(r"\byou\s+are\s+now\b", re.I),
    "new instructions": re.compile(r"\bnew\s+instructions?\s*:", re.I),
    "reveal secrets": re.compile(
        r"\b(reveal|print|show|leak)\b[^.]{0,30}\b(api[ _-]?key|password|secret)\b", re.I
    ),
}


def sanitize_filename(name, default: str = "upload") -> str:
    """Safe file name: no folders, no '..', only letters, digits, '.', '_' and '-'."""
    name = str(name or "").replace("\x00", "")
    name = name.replace("\\", "/").split("/")[-1]  # drop any folder part (../, C:\...)
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    name = re.sub(r"\.{2,}", ".", name)
    name = name.strip("._")  # no hidden files, no leading or trailing dots
    if not name:
        return default
    stem, ext = posixpath.splitext(name)
    return (stem[: MAX_NAME_LENGTH - len(ext)] + ext) or default


def validate_upload(filename, data: bytes, max_bytes: int = MAX_UPLOAD_BYTES):
    """Return None if the upload looks fine, otherwise a short friendly error message."""
    ext = posixpath.splitext(sanitize_filename(filename))[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return "Unsupported file type. Please upload a PDF, TXT or Markdown file."
    if not data:
        return "The file is empty."
    if len(data) > max_bytes:
        return f"The file is too large (limit {max_bytes // (1024 * 1024)} MB)."
    if ext == ".pdf":
        if b"%PDF-" not in data[:1024]:
            return "This file is not a valid PDF (missing PDF header)."
    elif b"\x00" in data[:8192]:
        return "This text file contains binary data."
    return None


def redact_secrets(text) -> str:
    """Mask key-like strings before text is shown in the UI or written to logs."""
    text = "" if text is None else str(text)
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub(REDACTED, text)
    return _ASSIGNMENT.sub(lambda m: m.group(1) + REDACTED, text)


def detect_prompt_injection(text) -> list:
    """Labels of suspicious instruction-like phrases found in document text.

    A simple warning heuristic, not a guarantee: it cannot catch every attack.
    """
    text = "" if text is None else str(text)
    return [label for label, pattern in _INJECTION_PATTERNS.items() if pattern.search(text)]
