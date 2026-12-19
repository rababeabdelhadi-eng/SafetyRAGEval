
"""Document extraction and chunking for SafetyRAG-Eval."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import PurePath

import fitz


@dataclass
class Chunk:
    """A searchable piece of a technical document."""

    doc_id: str
    page: int
    chunk_id: str
    text: str


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


def create_document_id(filename: str) -> str:
    """
    Create a stable ID from the filename.

    Re-uploading the same filename produces the same ID.
    Different filenames with the same stem remain distinct.
    """

    name = PurePath(filename).name
    stem = PurePath(name).stem

    safe_stem = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        stem
    ).strip("_") or "document"

    normalized_filename = str(filename).replace(
    "\\", "/"
    ).casefold()

    digest = hashlib.sha256(
    normalized_filename.encode("utf-8")
    ).hexdigest()[:10]

    return f"{safe_stem}_{digest}"


def normalize_text(text: str) -> str:
    """Clean extracted text without removing meaningful line breaks."""

    text = text.replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_pages(pdf_bytes: bytes) -> list[tuple[int, str]]:
    """
    Extract text from a PDF.

    Returns actual page numbers and their extracted text.
    Empty pages are skipped.
    """

    if not pdf_bytes:
        raise ValueError("The PDF file is empty.")

    try:
        with fitz.open(
            stream=pdf_bytes,
            filetype="pdf"
        ) as document:

            if document.is_encrypted:
                raise ValueError(
                    "Encrypted PDFs are not supported."
                )

            pages = []

            for page_number, page in enumerate(
                document,
                start=1
            ):

                text = normalize_text(
                    page.get_text("text")
                )

                if text:
                    pages.append((page_number, text))

            return pages

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            f"Unable to read PDF: {error}"
        ) from error


def chunk_text(
    text: str,
    size: int = 900,
    overlap: int = 150
) -> list[str]:
    """
    Split text into overlapping chunks.

    Prefer natural text boundaries when possible.
    Every chunk respects the maximum character size.
    """

    if size <= 0:
        raise ValueError("Chunk size must be positive.")

    if overlap < 0 or overlap >= size:
        raise ValueError(
            "Overlap must be non-negative and smaller than chunk size."
        )

    text = normalize_text(text)

    if not text:
        return []

    if len(text) <= size:
        return [text]

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + size, len(text))

        if end < len(text):

            minimum_cut = start + size // 2

            boundaries = [
                text.rfind("\n", minimum_cut, end),
                text.rfind(". ", minimum_cut, end),
                text.rfind("; ", minimum_cut, end),
                text.rfind(" ", minimum_cut, end),
            ]

            cut = max(boundaries)

            if cut > start:
                end = cut + 1

        piece = text[start:end].strip()

        if piece:
            chunks.append(piece)

        if end >= len(text):
            break

        next_start = max(
            end - overlap,
            start + 1
        )

        start = next_start

    return chunks


def load_document(
    filename: str,
    data: bytes
) -> list[Chunk]:
    """
    Extract and chunk a PDF, TXT or Markdown document.

    Each chunk preserves its document ID and page number.
    """

    extension = PurePath(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    if not data:
        raise ValueError("The uploaded document is empty.")

    doc_id = create_document_id(filename)

    if extension == ".pdf":

        pages = extract_pages(data)

    else:

        try:
            text = data.decode("utf-8-sig")

        except UnicodeDecodeError as error:
            raise ValueError(
                "Text document must use UTF-8 encoding."
            ) from error

        pages = [(1, normalize_text(text))]

    chunks = []

    for page_number, page_text in pages:

        pieces = chunk_text(page_text)

        for index, piece in enumerate(pieces):

            chunks.append(
                Chunk(
                    doc_id=doc_id,
                    page=page_number,
                    chunk_id=(
                        f"{doc_id}-p{page_number}-c{index}"
                    ),
                    text=piece
                )
            )

    return chunks
