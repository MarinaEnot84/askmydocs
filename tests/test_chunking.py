from app.rag.chunking import chunk_text

def test_short_text_single_chunk():
    assert chunk_text("hello world", chunk_size=100) == ["hello world"]

def test_long_paragraph_split_by_sentences():
    text = " ".join(["Это предложение номер один."] * 30)
    chunks = chunk_text(text, chunk_size=120, overlap=0)
    assert len(chunks) > 1
    assert all(len(c) <= 130 for c in chunks)

def test_overlap_added():
    chunks = chunk_text("A" * 100 + "\n\n" + "B" * 100, chunk_size=110, overlap=20)
    assert len(chunks) == 2
    assert chunks[1].startswith("A" * 20)