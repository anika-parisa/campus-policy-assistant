"""FastAPI endpoint for cited policy passages and refusals."""
from fastapi import FastAPI
from pydantic import BaseModel, Field
from src.app.service import answer, status

app = FastAPI(title='Campus Policy Assistant', version='0.3.0')

class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

@app.get('/health')
def health():
    return {'status':'ok', **status()}

@app.post('/ask')
def ask_endpoint(body: AskRequest):
    return answer(body.question)