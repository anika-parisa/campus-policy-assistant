from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class Passage:
    passage_id: str
    document_id: str
    source_url: str
    page_section: str
    text: str

@dataclass(frozen=True)
class Hit:
    passage: Passage
    score: float

@dataclass(frozen=True)
class Intent:
    category: str
    confidence: float | None = None

class Retriever(Protocol):
    def search(self, question: str, k: int = 5) -> list[Hit]: ...

class Classifier(Protocol):
    def predict(self, question: str) -> Intent: ...
