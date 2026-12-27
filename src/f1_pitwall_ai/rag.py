"""RAG over the FIA Sporting Regulations: retrieve -> augment -> generate."""
import os
from functools import lru_cache

import httpx
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from f1_pitwall_ai.db import DB_URL

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:3b")  # baad mein switch karna ho toh bas yeh badlo

SYSTEM = (
    "You are an F1 race steward assistant. Answer ONLY using the rule excerpts provided. "
    "Cite the page number like (page 62) for every claim. "
    "If the excerpts do not contain the answer, reply exactly: "
    "\"I couldn't find this in the regulations.\" Keep the answer under 120 words."
)


@lru_cache  # embedding model ek hi baar load hoga (Day 8 wali caching!)
def get_embedder() -> SentenceTransformer:
    return SentenceTransformer("all-MiniLM-L6-v2")


def retrieve(question: str, k: int = 4) -> list[dict]:
    """[R] Scene 5-6: sawaal ko vector banao, sabse paas ke k tukde lao."""
    q = get_embedder().encode(question, normalize_embeddings=True)
    with psycopg.connect(DB_URL) as conn:
        register_vector(conn)
        rows = conn.execute(
            """SELECT page, content, 1 - (embedding <=> %s) AS score
               FROM rule_chunks ORDER BY embedding <=> %s LIMIT %s""",
            (q, q, k),
        ).fetchall()
    return [{"page": p, "content": c, "score": round(float(s), 3)} for p, c, s in rows]


def build_prompt(question: str, chunks: list[dict]) -> str:
    """[A] Scene 7: tukde + sawaal ko ek prompt mein jodo."""
    excerpts = "\n\n".join(f"[page {c['page']}] {c['content']}" for c in chunks)
    return f"Rule excerpts:\n{excerpts}\n\nQuestion: {question}"


def ask_llm(prompt: str) -> str:
    """[G] Scene 8: LLM se jawab likhwao."""
    r = httpx.post(
        OLLAMA_URL,
        json={
            "model": LLM_MODEL,
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": 0},  # rules ke liye creativity nahi chahiye
        },
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def answer(question: str) -> dict:
    chunks = retrieve(question)
    reply = ask_llm(build_prompt(question, chunks))
    return {"question": question, "answer": reply,
            "sources": sorted({c["page"] for c in chunks})}
