"""RAG over the FIA Sporting Regulations: retrieve -> augment -> generate -> check."""
import os
import re
from functools import lru_cache

import httpx
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from f1_pitwall_ai.db import DB_URL

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:3b")
REFUSAL = "I couldn't find this in the regulations."

SYSTEM = (
    "You are an F1 race steward assistant. Answer ONLY using the rule excerpts provided. "
    "Cite the page number like (page 62) for every claim. "
    f"If the excerpts do not contain the answer, reply exactly: \"{REFUSAL}\" "
    "Keep the answer under 120 words."
)

PAGE_RE = re.compile(r"pages? (\d+)", re.I)                    # "page 62"
ART_PAGE_RE = re.compile(r"(\d+\.\d+)\D{0,30}?pages? (\d+)", re.I)  # "55.8 (page 66)"


@lru_cache
def get_embedder() -> SentenceTransformer:
    return SentenceTransformer("all-MiniLM-L6-v2")


def retrieve(question: str, k: int = 4) -> list[dict]:
    """[R] sawaal ko vector banao, sabse paas ke k tukde lao."""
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
    """[A] tukde + sawaal ko ek prompt mein jodo."""
    excerpts = "\n\n".join(f"[page {c['page']}] {c['content']}" for c in chunks)
    return f"Rule excerpts:\n{excerpts}\n\nQuestion: {question}"


def ask_llm(prompt: str) -> str:
    """[G] LLM se jawab likhwao."""
    r = httpx.post(
        OLLAMA_URL,
        json={
            "model": LLM_MODEL,
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": 0},
        },
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def check_citations(reply: str, chunks: list[dict]) -> dict:
    """LLM ke citations ko code se verify karo. LLM pe aankh band karke bharosa nahi!"""
    if "couldn't find this in the regulations" in reply.lower().replace("’", "'"):
        return {"status": "refused", "issues": []}

    cited = {int(p) for p in PAGE_RE.findall(reply)}
    if not cited:
        return {"status": "missing", "issues": ["Answer has no page citation"]}

    retrieved = {c["page"] for c in chunks}
    issues = [f"Page {p} was never retrieved" for p in sorted(cited - retrieved)]

    for article, page in ART_PAGE_RE.findall(reply):
        page_text = " ".join(c["content"] for c in chunks if c["page"] == int(page))
        if article not in page_text:
            issues.append(f"Article {article} not found on page {page}")

    return {"status": "suspicious" if issues else "ok", "issues": issues}


def answer(question: str) -> dict:
    chunks = retrieve(question)
    reply = ask_llm(build_prompt(question, chunks))
    return {"question": question, "answer": reply,
            "sources": sorted({c["page"] for c in chunks}),
            "check": check_citations(reply, chunks)}
