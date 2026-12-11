"""Anika: replace explicit starter refusal with integrated model inference."""
def ask(question: str) -> dict:
    return {"answer": "", "intent": None, "passages": [], "refused": True,
            "refusal_message": "Starter scaffold: real models are not connected.",
            "disclaimer": "Not official advice. Check the original source.",
            "mode": "starter"}
