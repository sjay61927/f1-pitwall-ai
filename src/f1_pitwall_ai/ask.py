"""POST /ask: question the FIA rulebook through RAG."""
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from f1_pitwall_ai.rag import answer

router = APIRouter(tags=["rag"])


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=300)


class CitationCheck(BaseModel):
    status: str
    issues: list[str]


class AskResponse(BaseModel):
    question: str
    answer: str
    sources: list[int]
    check: CitationCheck


@router.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    try:
        return answer(req.question)
    except httpx.HTTPError:
        raise HTTPException(503, "LLM not available. Is Ollama running?")
