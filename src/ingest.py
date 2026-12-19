"""PDF/text ingestion: extract pages and split into overlapping chunks."""
import re
from dataclasses import dataclass
from pathlib import PurePath

import fitz  # PyMuPDF


@dataclass
class Chunk:
    doc_id: str
    page: int
    chunk_id: str
    text: str


def extract_pages(pdf_bytes: bytes) -> list[tuple[int, str]]:
    """Return [(page_number, text)] for non-empty pages."""
    pages = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        for i, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if text:
                pages.append((i, text))
    return pages


def chunk_text(text: str, size: int = 900, overlap: int = 150) -> list[str]:
    """Split text into chunks of at most `size` chars, preferring line/sentence breaks."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]

    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = max(text.rfind("\n", start + size // 2, end),
                      text.rfind(". ", start + size // 2, end))
            if cut != -1:
                end = cut + 1
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def load_document(filename: str, data: bytes) -> list[Chunk]:
    """Parse a PDF or .txt/.md file into page-tagged chunks."""
    doc_id = PurePath(filename).stem
    if filename.lower().endswith(".pdf"):
        pages = extract_pages(data)
    else:
        pages = [(1, data.decode("utf-8", errors="ignore"))]

    chunks = []
    for page_no, text in pages:
        for i, piece in enumerate(chunk_text(text)):
            chunks.append(Chunk(doc_id, page_no, f"{doc_id}-p{page_no}-c{i}", piece))
    return chunks
