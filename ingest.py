"""
RAG ingestion script.
Run this once (and whenever you add new past reviews) to index them into ChromaDB.

Usage:
    uv run python ingest.py

Add past review files (markdown or text) to requirements_store/reviews/ and re-run.
"""
import os
from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer

REVIEWS_DIR = Path(__file__).parent / "requirements_store" / "reviews"
INDEX_DIR = Path(__file__).parent / "requirements_store" / "index"
CHUNK_SIZE = 400  # characters per chunk


def chunk_text(text: str, size: int = CHUNK_SIZE) -> list[str]:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end].strip())
        start += size - 50  # 50-char overlap
    return [c for c in chunks if len(c) > 50]


def ingest():
    REVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(INDEX_DIR))
    collection = client.get_or_create_collection("past_reviews")
    embedder = SentenceTransformer("all-MiniLM-L6-v2")

    review_files = list(REVIEWS_DIR.glob("*.md")) + list(REVIEWS_DIR.glob("*.txt"))

    if not review_files:
        print("No review files found in requirements_store/reviews/")
        print("Add .md or .txt past review files there and re-run.")
        # Add a sample review so RAG works out of the box
        sample = REVIEWS_DIR / "sample_review.md"
        sample.write_text("""# Past Review: Auth Service
## Issue: Hardcoded secret key
File: auth.py:83
Severity: critical
The JWT secret key was hardcoded as a string literal.
Fix: Move to environment variable os.getenv('JWT_SECRET')
Rule: security_checklist.md#secrets

## Issue: Missing input validation
File: auth.py:22
Severity: major
User email was not validated before database query — SQL injection risk.
Fix: Use parameterized queries and validate email format with a regex or Pydantic validator.
Rule: security_checklist.md#injection

## Issue: Bare except clause
File: auth.py:105
Severity: major
except: pass was silently swallowing authentication errors.
Fix: except ValueError as e: logger.error(f"Auth error: {e}"); raise
Rule: python_standards.md#error-handling
""")
        review_files = [sample]
        print(f"Created sample review at {sample}")

    total_chunks = 0
    for file in review_files:
        text = file.read_text(encoding="utf-8")
        chunks = chunk_text(text)
        vectors = embedder.encode(chunks).tolist()
        ids = [f"{file.stem}_{i}" for i in range(len(chunks))]
        metadatas = [{"source": file.name} for _ in chunks]

        # Upsert (safe to re-run)
        collection.upsert(ids=ids, embeddings=vectors, documents=chunks, metadatas=metadatas)
        total_chunks += len(chunks)
        print(f"  Indexed {file.name}: {len(chunks)} chunks")

    print(f"\nDone. Total chunks in index: {collection.count()}")


if __name__ == "__main__":
    ingest()
