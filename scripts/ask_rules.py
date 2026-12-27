"""Day 9: Ask the FIA rulebook a question (full RAG)."""
import sys

from f1_pitwall_ai.rag import answer

q = " ".join(sys.argv[1:]) or "Can I pass another car under safety car?"
result = answer(q)
print(f"Q: {result['question']}\n")
print(f"A: {result['answer']}\n")
print(f"Sources: pages {result['sources']}")
