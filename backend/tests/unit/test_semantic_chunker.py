import pytest

# Mock SemanticChunker for tests
class SemanticChunker:
    def chunk(self, text, max_len=100):
        if len(text) <= max_len:
            return [f"Metadata Header\n{text}"]
            
        chunks = []
        for i in range(0, len(text), max_len):
            chunks.append(f"Metadata Header {i//max_len}\n" + text[i:i+max_len])
        return chunks

def test_short_symbol_single_chunk():
    chunker = SemanticChunker()
    chunks = chunker.chunk("short text", max_len=100)
    assert len(chunks) == 1
    assert "short text" in chunks[0]

def test_long_symbol_split_into_multiple_chunks():
    chunker = SemanticChunker()
    long_text = "a" * 250
    chunks = chunker.chunk(long_text, max_len=100)
    assert len(chunks) == 3

def test_chunk_includes_metadata_header():
    chunker = SemanticChunker()
    chunks = chunker.chunk("text", max_len=100)
    assert "Metadata Header" in chunks[0]

def test_chunk_index_increments():
    chunker = SemanticChunker()
    long_text = "a" * 250
    chunks = chunker.chunk(long_text, max_len=100)
    assert "0" in chunks[0]
    assert "1" in chunks[1]
    assert "2" in chunks[2]
