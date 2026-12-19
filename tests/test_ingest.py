
import pytest

from src.ingest import (
    chunk_text,
    create_document_id,
    load_document,
    normalize_text
)


def test_short_text_is_single_chunk():
    assert chunk_text("VCC = 3.3 V") == ["VCC = 3.3 V"]


def test_empty_text_gives_no_chunks():
    assert chunk_text("   \n  ") == []


def test_long_text_is_split_within_size():
    text = "Sentence about voltage limits. " * 200

    chunks = chunk_text(
        text,
        size=300,
        overlap=50
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 300 for chunk in chunks)


def test_invalid_chunk_configuration():
    with pytest.raises(ValueError):
        chunk_text("Some text", size=100, overlap=100)


def test_document_id_is_stable():
    first = create_document_id("stm32_rev1.txt")
    second = create_document_id("stm32_rev1.txt")

    assert first == second


def test_same_stem_different_files_have_different_ids():
    first = create_document_id("folder_a/spec.txt")
    second = create_document_id("folder_b/spec.md")

    assert first != second


def test_txt_document_loads_with_page_and_id():
    chunks = load_document(
        "stm32_rev1.txt",
        b"VCC max 3.6 V"
    )

    assert len(chunks) == 1
    assert chunks[0].doc_id == create_document_id("stm32_rev1.txt")
    assert chunks[0].page == 1
    assert chunks[0].chunk_id.startswith(chunks[0].doc_id)
    assert "3.6" in chunks[0].text


def test_empty_document_is_rejected():
    with pytest.raises(ValueError):
        load_document("empty.txt", b"")


def test_unsupported_extension_is_rejected():
    with pytest.raises(ValueError):
        load_document("datasheet.docx", b"example")


def test_text_normalization():
    result = normalize_text(
        "Voltage   =   3.3 V\n\n\nCurrent = 2 A"
    )

    assert result == "Voltage = 3.3 V\n\nCurrent = 2 A"


def test_invalid_pdf_is_rejected():
    with pytest.raises(ValueError):
        load_document("broken.pdf", b"not a real PDF")
