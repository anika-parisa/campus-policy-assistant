"""Launch the Gradio student interface on Render or a local computer."""
import os
from src.app.frontend import build_app

if __name__ == "__main__":
    build_app().launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", "7860")),
    )
