from fastapi import FastAPI
from pydantic import BaseModel, Field
from src.app.service import ask

app = FastAPI(title="Campus Policy Assistant — starter")

class AskRequest(BaseModel):
    question: str = Field(min_length=1)

@app.post("/ask")
def ask_endpoint(request: AskRequest):
    return ask(request.question)
