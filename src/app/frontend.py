"""Accessible yellow-and-maroon research interface; student-friendly explanations were added."""
from __future__ import annotations

import html
import re
import gradio as gr
from src.app.service import answer, sample_questions, source_list, status, DISCLAIMER

CSS = """
:root {--gold:#ffdf72;--paper:#fff1b4;--deep:#4b1627;--plum:#672137;--plum2:#7b3046;--ink:#28171b;--line:#c88e59;--cream:#fff8df}
.gradio-container {max-width:1120px!important;margin:auto!important;padding:26px 20px 72px!important;background:#ffed9f!important;color:var(--ink)!important;font-family:Inter,Arial,sans-serif!important;line-height:1.55!important}
body{background:#ffed9f!important}
#masthead{background:var(--deep);color:#fff2b0;border:3px solid #a9654e;border-radius:20px;padding:24px 28px;margin-bottom:20px;box-shadow:7px 7px 0 #e7b858}
#masthead h1{color:#fff2b0!important;font-size:clamp(25px,3.8vw,40px)!important;letter-spacing:-.03em;line-height:1.15!important;margin:0 0 10px!important}
#masthead p{color:#ffe7b0!important;font-size:15px!important;max-width:730px;margin:0}
#masthead svg{image-rendering:pixelated;max-width:130px;flex-shrink:0}
.gradio-container .tabs{background:transparent!important}
.gradio-container .tab-nav{gap:9px!important;border-bottom:2px solid #be7756!important;padding-bottom:10px!important;flex-wrap:wrap!important}
.gradio-container .tab-nav button{background:#fff8d8!important;color:#592638!important;border:1.5px solid #c8906b!important;border-radius:10px!important;padding:10px 15px!important;font-weight:700!important}
.gradio-container .tab-nav button.selected{background:#641e37!important;color:#ffe9a7!important}
.panel {border:2px solid #a76854;border-radius:18px;background:var(--cream);padding:24px;margin-top:18px}
.panel h2,.panel h3{color:#542031!important;margin-top:0!important}
#ask-workspace{border:2px solid #a76854!important;border-radius:18px!important;background:#fff8db!important;padding:22px!important}
#ask-workspace .form{background:transparent!important}
#ask-workspace label,#ask-workspace .label-wrap{font-weight:750!important;color:#4f1d2d!important}
#student-question textarea {background:#fffdf2!important;color:#2d1720!important;border:1.5px solid #be8c6b!important;border-radius:12px!important;font-size:16px!important;min-height:110px!important}
#question-examples{background:#fffdf2!important;color:#2d1720!important;border:1px solid #be8c6b!important}
#ask-button{background:#671d36!important;color:#ffedab!important;border:0!important;border-radius:11px!important;min-height:49px!important;font-size:16px!important;font-weight:800!important}
#ask-button:hover{background:#853247!important}
.result{background:#56192d;border:2px solid #8e4e53;border-radius:16px;padding:22px 24px;color:#ffe8b7;margin-top:12px;overflow-wrap:anywhere;box-shadow:4px 4px 0 #d9af66}
.result h3{color:#fff4c6!important;font-size:20px!important;margin:0 0 10px!important;line-height:1.4}
.result p{color:#ffe8c7!important;margin:0 0 12px!important;font-size:15px!important;line-height:1.75}
.tag{display:inline-block;color:#562033;background:#ffe69a;border-radius:7px;font-size:11px;font-weight:800;letter-spacing:.09em;padding:5px 9px;margin-bottom:12px}
.tag.warn{background:#ffd2b5;color:#682423}
.tag.neutral{background:#fff4d8;color:#51273a}
.evidence{background:#fff8e4;border:1.5px solid #c88d64;border-radius:13px;padding:15px 18px;margin:12px 0;overflow-wrap:anywhere}
.evidence strong{color:#52182d!important}
.evidence p,.evidence small{color:#463039!important;line-height:1.7}
.evidence mark{background:#ffe27e;color:#321b1f;border-radius:3px;padding:1px 3px}
.evidence a,.source-list a{color:#76243c!important;font-weight:800!important;text-decoration:underline!important}
.source-button{display:inline-block!important;background:#f9dd8e!important;border:1px solid #c48152;border-radius:8px;color:#50192c!important;text-decoration:none!important;padding:8px 12px;margin:7px 0}
.smallnote{font-size:13px!important;color:#6b4351!important;line-height:1.7!important}
#notes-footer{font-size:13px;color:#652f42;margin-top:24px;border-top:1px solid #ad8062;padding-top:14px}
#source-index{max-height:490px;overflow:auto;background:#fff9e7;border:1px solid #c88d64;border-radius:12px;padding:16px}
footer{display:none!important}
@media (max-width:680px){.gradio-container{padding:10px!important}#masthead{padding:18px!important}.panel{padding:16px!important}#ask-workspace{padding:13px!important}}
"""

ROBOT = '''<svg width="112" height="112" viewBox="0 0 88 88" aria-label="Pixel robot" role="img" xmlns="http://www.w3.org/2000/svg">
<rect x="40" y="4" width="8" height="13" fill="#ebc86b"/><rect x="36" y="0" width="16" height="7" fill="#ffe39b"/>
<rect x="16" y="19" width="56" height="8" fill="#ffce79"/><rect x="8" y="27" width="72" height="42" fill="#da8b65"/>
<rect x="15" y="34" width="58" height="28" fill="#40192a"/><rect x="24" y="41" width="13" height="12" fill="#ffdf88"/>
<rect x="51" y="41" width="13" height="12" fill="#ffdf88"/><rect x="39" y="56" width="10" height="3" fill="#ffeda9"/>
<rect x="0" y="36" width="8" height="19" fill="#ffe1a1"/><rect x="80" y="36" width="8" height="19" fill="#ffe1a1"/>
<rect x="20" y="69" width="48" height="11" fill="#ab5f4b"/><rect x="26" y="80" width="12" height="7" fill="#e6aa6a"/>
<rect x="50" y="80" width="12" height="7" fill="#e6aa6a"/></svg>'''


def escape(v):
    return html.escape(str(v if v is not None else ''), quote=True)


def safe_url(url):
    text = str(url or '').strip()
    return escape(text) if re.match(r'^https?://', text, flags=re.I) else ''


def answer_card(result):
    if result['refused']:
        return ('<section class="result"><span class="tag warn">NO SUPPORTED ANSWER</span>'
                '<h3>Evidence was not sufficient</h3>'
                f'<p>{escape(result["refusal_message"])}</p>'
                '<p class="smallnote">A refusal prevents an unsupported answer from being presented.</p></section>')
    state = 'CANDIDATE · NOT YET FINALIZED' if result['status'] == 'candidate_unverified' else 'EVIDENCE-BACKED EXTRACT'
    cit = result['citation']
    url = safe_url(cit.get('source_url'))
    btn = f'<a class="source-button" href="{url}" target="_blank" rel="noopener noreferrer">Open original document ↗</a>' if url else ''
    return (f'<section class="result"><span class="tag">{escape(state)}</span>'
            f'<h3>{escape(result["answer"])}</h3>'
            f'<p><strong>Document:</strong> {escape(cit["document_id"])} · {escape(cit["page_section"])}</p>'
            f'{btn}</section>')


def evidence_card(result):
    records = result.get('passages', [])
    if not records:
        return '<div class="evidence">No source passages were available.</div>'
    found = []
    for item in records:
        passage_text = str(item['text'])
        highlight = result.get('highlight')
        cite = result.get('citation') or {}
        if cite.get('passage_id') == item['passage_id'] and highlight:
            start, end = highlight['start'], highlight['end']
            if 0 <= start < end <= len(passage_text):
                contents = escape(passage_text[:start]) + '<mark>' + escape(passage_text[start:end]) + '</mark>' + escape(passage_text[end:])
            else:
                contents = escape(passage_text)
        else:
            contents = escape(passage_text)
        found.append(f'<section class="evidence"><strong>Result {item["rank"]} · {escape(item["document_id"])}</strong>'
                     f'<p class="smallnote">Text match score: {item["score"]} · {escape(item["page_section"])}</p>'
                     f'<p>{contents}</p></section>')
    return ''.join(found)


def meta_card(result):
    intent = result.get('intent') or {}
    category = intent.get('category') or 'Unknown'
    conf = intent.get('confidence')
    score = f' ({float(conf):.1%} model confidence)' if isinstance(conf, (int, float)) else ''
    return (f'<div class="panel"><h3>What happened?</h3>'
            f'<p><strong>Question category:</strong> {escape(category)}{score}</p>'
            f'<p><strong>Status:</strong> {escape(result["evaluation_state"])}</p>'
            '<p class="smallnote">The matching score measures how strongly the search method matched text. '
            'It is not the probability that the answer is correct. The threshold must be selected using '
            'the tuning set before the final test is run.</p>'
            f'<p class="smallnote">{escape(DISCLAIMER)}</p></div>')


def run_query(question, example):
    if not str(question or '').strip() and example:
        question = str(example).split(' · ', 1)[-1]
    try:
        result = answer(question)
    except (ValueError, RuntimeError) as exc:
        return '<div class="result"><h3>Question required</h3><p>'+escape(exc)+'</p></div>', '', ''
    return answer_card(result), evidence_card(result), meta_card(result)


def list_documents():
    records = source_list()
    return '<div id="source-index">'+''.join(
        f'<div class="evidence"><strong>{escape(r.get("docID"))}</strong> — {escape(r.get("file"))}'
        + (f'<p><a href="{safe_url(r.get("url"))}" target="_blank" rel="noopener noreferrer">View original source ↗</a></p>' if safe_url(r.get('url')) else '')
        + '</div>' for r in records
    )+'</div>' if records else '<div class="evidence">No source register was loaded.</div>'


def build_app():
    """Creates a multi-page student demonstration with source visibility and no fabricated policy mode."""
    with gr.Blocks(css=CSS, title='Campus Policy Assistant') as ui:
        gr.HTML(f'<header id="masthead"><div style="display:flex;align-items:center;gap:22px;justify-content:space-between;flex-wrap:wrap"><div style="flex:1;min-width:230px"><h1>Campus Policy Assistant</h1><p>Questions were matched to real VILNIUS TECH policy documents. Source text and references were displayed together so the answer could be checked.</p></div>{ROBOT}</div></header>')
        tabs = gr.Tabs(selected='intro')
        with tabs:
            with gr.Tab('Welcome', id='intro'):
                gr.HTML('<div class="panel"><h2>Policy questions, with sources</h2><p>A question was searched in a collection of university documents. A sentence was extracted when a usable match was found; otherwise an answer was withheld.</p><p><strong>Current research status:</strong> Retrieval indexes were loaded from Kevser’s updated handoff. Final score calibration and complete classifier integration remain pending.</p></div>')
                forward = gr.Button('Start exploring →', variant='primary')
            with gr.Tab('Ask a question', id='ask'):
                with gr.Group(elem_id='ask-workspace'):
                    gr.Markdown('### Find an answer')
                    question = gr.Textbox(label='Type your question', lines=3, placeholder='For example: How do I apply for student housing?', elem_id='student-question')
                    examples = gr.Dropdown(choices=sample_questions(), label='Or select a sample question', value=None, allow_custom_value=False, elem_id='question-examples', info='Sample questions were selected from the development set, not the held-out final evaluation set.')
                    gr.Markdown('<small>**Answerable:** a relevant source may be found. **Unanswerable:** a supported answer should be withheld. The system may still make errors; this is evaluated manually.</small>')
                    submit = gr.Button('SEARCH UNIVERSITY DOCUMENTS', elem_id='ask-button')
                    gr.Markdown('The result below is a provisional extract until refusal thresholds are calibrated and models are frozen.')
                response = gr.HTML('<div class="result"><span class="tag neutral">READY</span><h3>Enter a question to begin.</h3></div>')
                with gr.Accordion('Search results · passages and scores', open=False):
                    passages = gr.HTML('<div class="evidence">Search results will appear after a question is submitted.</div>')
                analysis = gr.HTML('')
                submit.click(run_query, inputs=[question,examples], outputs=[response,passages,analysis])
                question.submit(run_query, inputs=[question,examples], outputs=[response,passages,analysis])
                examples.change(lambda s: str(s or '').split(' · ',1)[-1], inputs=examples, outputs=question)
                next_docs = gr.Button('Browse source documents →')
            with gr.Tab('Source library', id='documents'):
                gr.HTML('<div class="panel"><h2>Original source documents</h2><p>The public documents used in the project were listed below. Links open the original university sources when a URL was available.</p></div>')
                gr.HTML(list_documents())
                back_ask = gr.Button('← Back to questions')
            with gr.Tab('How it works', id='method'):
                gr.HTML('<div class="panel"><h2>The process, in plain language</h2><p><strong>1.</strong> The topic of a question was estimated by a trained question-sorting model, when its saved files were available.</p><p><strong>2.</strong> University documents were searched for the closest matching paragraphs.</p><p><strong>3.</strong> A sentence was copied from the best-matching text without rewriting it.</p><p><strong>4.</strong> A refusal was displayed if a useful sentence could not be found or a calibrated evidence score was too low.</p><p><strong>5.</strong> The original source link and search scores were shown for checking.</p><h3>What does a score mean?</h3><p>The BM25 score reflects how closely the words in a question match the words in a document. It can be larger than 1. It is not a percentage of accuracy.</p></div>')
                back_intro = gr.Button('← Back to welcome')
            with gr.Tab('Finish', id='finish'):
                gr.HTML('<div class="panel"><h2>Thank you for exploring</h2><p>This university-policy assistant is a research prototype. It is not a replacement for official VILNIUS TECH guidance.</p><p>The final demonstration will report real test results, including questions that could not be answered reliably.</p></div>')
                again = gr.Button('Ask another question')
        forward.click(lambda: gr.Tabs(selected='ask'), outputs=tabs)
        next_docs.click(lambda: gr.Tabs(selected='documents'), outputs=tabs)
        back_ask.click(lambda: gr.Tabs(selected='ask'), outputs=tabs)
        back_intro.click(lambda: gr.Tabs(selected='intro'), outputs=tabs)
        again.click(lambda: gr.Tabs(selected='ask'), outputs=tabs)
        gr.HTML('<div id="notes-footer">VILNIUS TECH · FMISB21501 · Source-linked research prototype. Not official advice.</div>')
    return ui

if __name__ == '__main__':
    build_app().launch()