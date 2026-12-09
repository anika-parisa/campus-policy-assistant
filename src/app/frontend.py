"""Pixel-inspired Gradio interface for the extractive Campus Policy Assistant."""
from __future__ import annotations

import html
import os

import gradio as gr

from src.app.service import ask

STYLES = """
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');
:root {--ink:#dce7ff;--muted:#a9b8d7;--panel:#17233c;--edge:#34466c;--accent:#92f2db;}
.gradio-container {background:radial-gradient(circle at 8% 5%,#223456 0%,transparent 34%),linear-gradient(145deg,#0b1428,#111b33 58%,#0b1428)!important; color:var(--ink)!important;font-family:'DM Sans',sans-serif!important;max-width:1220px!important;padding:22px 22px 60px!important;}
#pixel-hero {background:linear-gradient(120deg,#172e4b,#16213b);border:1px solid #3e5076;border-radius:22px;padding:27px 28px;margin-bottom:19px;box-shadow:0 12px 35px #06102433;}
#pixel-hero h1{font-family:'Space Grotesk',sans-serif!important;color:#f2f7ff!important;font-size:clamp(25px,3vw,39px)!important;font-weight:700;letter-spacing:-.04em;margin:0;}
#pixel-hero p{color:#bac9e5!important;font-size:14px;max-width:640px;margin:9px 0 0;}
#badge-line{display:inline-block;background:#224a57;color:#a6f1dc;font-size:11px;border:1px solid #477c7d;padding:5px 10px;border-radius:7px;letter-spacing:.11em;font-weight:800;margin-bottom:14px;}
#pixel-hero svg{image-rendering:pixelated;filter:drop-shadow(0 5px 0 #070e24);}
#workspace {border:1px solid #364766!important;border-radius:20px!important;background:#152039!important;padding:22px!important;}
#workspace label,#workspace .label-wrap{color:#e8efff!important;font-weight:700!important;}
#prompt-area textarea{background:#0d1830!important;border:1px solid #42577b!important;border-radius:13px!important;color:#f2f8ff!important;font-size:16px!important;}
#mode-choice{background:#0f1b33!important;border-radius:10px!important;}
#ask-button{background:#94efda!important;border:0!important;color:#09253a!important;font-weight:800!important;box-shadow:4px 4px 0 #317b7b!important;border-radius:8px!important;min-height:48px!important;}
#ask-button:hover{background:#b1ffe9!important;transform:translateY(-1px);}
#response-pane{min-height:180px;}
.result-card{background:#182845;border:1px solid #375477;border-radius:15px;padding:20px;margin-top:8px;color:#e5eeff;}
.result-card h3{margin:0 0 10px;font-size:19px;color:#f5fbff;}
.result-card p{color:#d8e6ff;line-height:1.75;}
.result-chip{display:inline-flex;padding:5px 10px;border-radius:7px;font-size:11px;font-weight:800;letter-spacing:.08em;background:#244b4a;color:#a4f6df;margin-bottom:12px;}
.result-chip.warning{background:#523c32;color:#ffceae;}
.evidence-item{background:#111e36;border:1px solid #36496b;border-radius:12px;padding:14px;margin:10px 0;}
.evidence-item strong{color:#e8f4ff;}
.evidence-item small{color:#afc3e3;}
.evidence-item mark{background:#ffd878;color:#1c2332;padding:1px 3px;border-radius:3px;}
.evidence-item a{color:#9fe9dd!important;overflow-wrap:anywhere;}
.pixel-foot{font-size:12px;color:#a8b8d5;margin-top:16px;}
footer{display:none!important}
"""

_ROBOT = """
<svg width="106" height="106" viewBox="0 0 96 96" role="img" aria-label="Pixel robot assistant" xmlns="http://www.w3.org/2000/svg">
<rect x="44" y="6" width="8" height="12" fill="#9cf2da"/><rect x="40" y="2" width="16" height="7" fill="#d2fff3"/>
<rect x="20" y="20" width="56" height="8" fill="#75c5ca"/><rect x="12" y="28" width="72" height="44" fill="#7fd6dc"/>
<rect x="20" y="36" width="56" height="28" fill="#1e3d59"/><rect x="28" y="42" width="12" height="12" fill="#a5fae7"/>
<rect x="56" y="42" width="12" height="12" fill="#a5fae7"/><rect x="40" y="57" width="16" height="4" fill="#e1fff6"/>
<rect x="4" y="39" width="8" height="20" fill="#d3fff2"/><rect x="84" y="39" width="8" height="20" fill="#d3fff2"/>
<rect x="24" y="72" width="48" height="14" fill="#4a8f9b"/><rect x="32" y="86" width="12" height="7" fill="#9ef7e0"/>
<rect x="52" y="86" width="12" height="7" fill="#9ef7e0"/>
</svg>"""

HERO = f"""
<div id="pixel-hero">
  <div style="display:flex;align-items:center;gap:26px;justify-content:space-between;flex-wrap:wrap">
   <div style="flex:1;min-width:250px">
     <span id="badge-line">◈ VILNIUS TECH · STUDENT POLICY TOOLS</span>
     <h1>Answers. With evidence.</h1>
     <p>Explore university-policy questions through an extractive answer engine. Relevant source passages are shown alongside each answer, with visible refusal when evidence is insufficient.</p>
   </div>
   <div style="flex:0 0 auto">{_ROBOT}</div>
  </div>
</div>"""


def _escape(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def _response_html(result: dict) -> str:
    mode = result.get("mode", "live")
    if result.get("refused"):
        label = "NOT CONNECTED" if result.get("status") == "not_connected" else "NO RELIABLE EVIDENCE"
        message = _escape(result.get("refusal_message", "No supported answer was found."))
        return f'<div class="result-card"><span class="result-chip warning">{label}</span><h3>No supported answer available</h3><p>{message}</p></div>'
    citation = result.get("citation") or {}
    doc = _escape(citation.get("document_id", "Unspecified source"))
    section = _escape(citation.get("page_section", ""))
    answer = _escape(result.get("answer", ""))
    kind = "ILLUSTRATIVE DEMO" if mode == "demo" else "EXTRACTED FROM SOURCE"
    return f'<div class="result-card"><span class="result-chip">{kind}</span><h3>{answer}</h3><p><strong>Source:</strong> {doc} · {section}</p></div>'


def _evidence_html(result: dict) -> str:
    passages = result.get("passages") or []
    if not passages:
        return '<div class="evidence-item"><small>No evidence passages to display.</small></div>'
    highlight = result.get("highlight") or {}
    citation = result.get("citation") or {}
    output = []
    for hit in passages:
        text = str(hit.get("text", ""))
        if citation.get("passage_id") == hit.get("passage_id"):
            start, end = highlight.get("start"), highlight.get("end")
            if isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= len(text):
                body = _escape(text[:start]) + "<mark>" + _escape(text[start:end]) + "</mark>" + _escape(text[end:])
            else:
                body = _escape(text)
        else:
            body = _escape(text)
        url = str(hit.get("source_url") or "")
        link = (
            f' · <a href="{_escape(url)}" target="_blank" rel="noopener noreferrer">Original source ↗</a>'
            if url.startswith(("https://", "http://")) else ""
        )
        output.append(
            '<div class="evidence-item">'
            f'<strong>{_escape(hit.get("document_id"))}</strong> · {_escape(hit.get("page_section"))}<br>'
            f'<small>Passage {_escape(hit.get("passage_id"))} · Retrieval score {_escape(hit.get("score"))}{link}</small>'
            f'<p>{body}</p></div>'
        )
    return "".join(output)


def _meta_html(result: dict) -> str:
    intent = result.get("intent") or {}
    category = intent.get("category") or "Pending model integration"
    mode = result.get("mode", "live")
    return (
        f'<div class="pixel-foot"><strong>Intent:</strong> {_escape(category)} '
        f' · <strong>Mode:</strong> {_escape(mode)}'
        f'<br>{_escape(result.get("disclaimer", ""))}</div>'
    )


def answer_ui(question: str, mode: str) -> tuple[str, str, str]:
    try:
        result = ask(question, mode=mode)
    except ValueError as exc:
        result = {"refused": True, "refusal_message": str(exc), "status": "refused",
                  "mode": mode, "passages": [], "disclaimer": "Not official advice."}
    return _response_html(result), _evidence_html(result), _meta_html(result)


def build_app() -> gr.Blocks:
    """Creates a student-facing UI with a clearly separated demonstration mode."""
    with gr.Blocks(css=STYLES, title="Campus Policy Assistant") as interface:
        gr.HTML(HERO)
        with gr.Group(elem_id="workspace"):
            with gr.Row():
                with gr.Column(scale=3, min_width=320):
                    gr.Markdown("### Ask about student policies")
                    prompt = gr.Textbox(
                        label="Your question",
                        placeholder="Type a question about admissions, fees, exams or study procedures…",
                        lines=3, elem_id="prompt-area",
                    )
                    mode = gr.Radio(
                        choices=[("Actual university policies", "live"),
                                 ("Illustrative test", "demo")],
                        value="live",
                        label="Evidence source",
                        elem_id="mode-choice",
                    )
                    submit = gr.Button("FIND EVIDENCE  ▸", variant="primary", elem_id="ask-button")
                    gr.Markdown("**Example for illustrative test:** When does the library desk close on Fridays?")
                    gr.Markdown("The illustrative test uses invented example text, not an actual VILNIUS TECH policy.")
                with gr.Column(scale=4, min_width=320):
                    gr.Markdown("### Extracted answer")
                    response = gr.HTML(
                        '<div class="result-card"><span class="result-chip">READY</span>'
                        '<h3>Evidence first.</h3><p>Enter a question to examine a cited answer or an explicit refusal.</p></div>',
                        elem_id="response-pane",
                    )
                    with gr.Accordion("View source evidence and scores", open=True):
                        evidence = gr.HTML('<div class="evidence-item"><small>No question submitted yet.</small></div>')
                    metadata = gr.HTML('<div class="pixel-foot">Not official advice. Check original university policies.</div>')
            submit.click(answer_ui, inputs=[prompt, mode], outputs=[response, evidence, metadata])
            prompt.submit(answer_ui, inputs=[prompt, mode], outputs=[response, evidence, metadata])
        gr.HTML('<div class="pixel-foot">CAMPUS POLICY ASSISTANT · EXTRACTIVE RESEARCH PROTOTYPE · MODEL INTEGRATION PENDING</div>')
    return interface


if __name__ == "__main__":
    build_app().launch(server_name="127.0.0.1")
