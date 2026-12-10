"""Convenient launch point for the student-facing Gradio app."""
from src.app.frontend import build_app

if __name__ == '__main__':
    build_app().launch(server_name='0.0.0.0')