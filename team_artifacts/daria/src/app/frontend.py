import gradio as gr
import requests

def ask(question):
    response = requests.post("http://127.0.0.1:8000/ask", json={"question": question}, timeout=60)
    response.raise_for_status()
    return response.json()

if __name__ == "__main__":
    gr.Interface(fn=ask, inputs="text", outputs="json", title="Campus Policy Assistant — starter",
                 description="Not official advice. Check the original source.").launch(server_name="127.0.0.1")
