"""Anika: extract and highlight supporting sentence; tune refusal threshold on development data."""
def extract_answer(question, hits):
    raise NotImplementedError("Implement extractive answer layer")

def refuse(hits, threshold):
    raise NotImplementedError("Implement and validate threshold")
