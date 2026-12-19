from src.ingest import chunk_text, load_document


def test_short_text_is_single_chunk():
    assert chunk_text("VCC = 3.3 V") == ["VCC = 3.3 V"]


def test_empty_text_gives_no_chunks():
    assert chunk_text("   \n  ") == []


def test_long_text_is_split_within_size():
    text = "Sentence about voltage limits. " * 200
    chunks = chunk_text(text, size=300, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 300 for c in chunks)


def test_txt_document_loads_with_page_and_id():
    chunks = load_document("stm32_rev1.txt", b"VCC max 3.6 V")
    assert chunks[0].doc_id == "stm32_rev1"
    assert chunks[0].page == 1
    assert chunks[0].chunk_id == "stm32_rev1-p1-c0"
    assert "3.6" in chunks[0].text
