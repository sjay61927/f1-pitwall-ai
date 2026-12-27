"""Day 9: Semantic search over the rulebook."""
import sys

import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from f1_pitwall_ai.db import DB_URL

question = " ".join(sys.argv[1:]) or "Can drivers overtake under the safety car?"

# Scene 5: sawaal ko bhi SAME model se numbers
q = SentenceTransformer("all-MiniLM-L6-v2").encode(question, normalize_embeddings=True)

# Scene 6: sabse paas ke 3 tukde (<=> = cosine distance)
with psycopg.connect(DB_URL) as conn:
    register_vector(conn)
    results = conn.execute(
        """SELECT page, content, 1 - (embedding <=> %s) AS score
           FROM rule_chunks ORDER BY embedding <=> %s LIMIT 3""",
        (q, q),
    ).fetchall()

print(f"Q: {question}\n")
for page, content, score in results:
    print(f"[page {page} | similarity {score:.2f}]\n{content[:300]}...\n")
