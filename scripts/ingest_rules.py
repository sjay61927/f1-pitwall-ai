"""Day 9: Load the FIA Sporting Regulations into pgvector."""
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

from f1_pitwall_ai.db import DB_URL

PDF = Path("data/fia_sporting_2024.pdf")
CHUNK, OVERLAP = 800, 150


def chunk_text(text: str):
    """Scene 2: page ko ~800 characters ke tukdon mein kaato (150 overlap)."""
    text = " ".join(text.split())
    for start in range(0, len(text), CHUNK - OVERLAP):
        piece = text[start:start + CHUNK]
        if len(piece) > 100:
            yield piece


reader = PdfReader(PDF)
rows = [(i + 1, c) for i, page in enumerate(reader.pages)
        for c in chunk_text(page.extract_text() or "")]
print(f"Pages: {len(reader.pages)} | Chunks: {len(rows)}")

# Scene 3: har tukde ko 384 numbers (embedding)
model = SentenceTransformer("all-MiniLM-L6-v2")
embeddings = model.encode([c for _, c in rows], normalize_embeddings=True, show_progress_bar=True)

# Scene 4: pgvector mein save
with psycopg.connect(DB_URL) as conn:
    register_vector(conn)
    with conn.cursor() as cur:
        cur.execute("TRUNCATE rule_chunks")  # idempotent: dobara chalao, duplicate nahi
        cur.executemany(
            "INSERT INTO rule_chunks (page, content, embedding) VALUES (%s, %s, %s)",
            [(p, c, e) for (p, c), e in zip(rows, embeddings)],
        )
print("Loaded into rule_chunks ✅")
