"""FastAPI interface for extractive policy answers and guarded refusals."""
from __future__ import annotations

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from src.app.service import ask

app = FastAPI(
    title="Campus Policy Assistant",
    description="Extractive, cited answers with evidence-based refusal. Not official advice.",
    version="0.2.0",
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    mode: Literal["live", "demo"] = "live"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "campus-policy-assistant"}


@app.post("/ask")
def ask_endpoint(request: AskRequest) -> dict:
    return ask(request.question, mode=request.mode)
