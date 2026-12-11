"""Accessible pastel-teal, sage and cream research interface."""
from __future__ import annotations

import html
import re
import gradio as gr
from src.app.service import answer, sample_questions, source_list, status, DISCLAIMER

CSS = """
:root {
  --sage:#D7EBDD; --mint:#D6F1E4; --pale:#EDF8EF; --deep:#08695F;
  --teal:#138879; --teal2:#0B756B; --ink:#143C3B; --line:#87C8B9;
  --cream:#FFF9ED; --paper:#FFFCF3; --yellow:#FFE8A2; --warn:#FFF1CF;
}
html,body{background:#F3F8EE!important}
.gradio-container{max-width:1120px!important;margin:auto!important;padding:26px 20px 72px!important;
 background:linear-gradient(180deg,#EFF8F1 0%,#FFF9ED 32%,#FFF9ED 90%,#E6F3E9 100%)!important;
 color:var(--ink)!important;font-family:Inter,Arial,sans-serif!important;line-height:1.55!important}
#masthead{background:linear-gradient(110deg,#188A7C 0%,#107B71 52%,#08665E 100%);color:#FFFAEB;
 border:3px solid #E5EFCF;border-radius:22px;padding:24px 28px;margin-bottom:20px;
 box-shadow:6px 6px 0 #E8DEB6}
#masthead h1{color:#FFFAEB!important;font-size:clamp(25px,3.8vw,40px)!important;
 letter-spacing:-.03em;line-height:1.15!important;margin:0 0 10px!important}
#masthead p{color:#F6FFF1!important;font-size:15px!important;max-width:740px;margin:0}
#masthead svg{image-rendering:pixelated;max-width:130px;flex-shrink:0}
.gradio-container .tabs{background:transparent!important}
.gradio-container .tab-nav{gap:9px!important;border-bottom:2px solid #92CEC0!important;
 padding-bottom:10px!important;flex-wrap:wrap!important}
.gradio-container .tab-nav button{background:#F9FCF2!important;color:#12534F!important;
 border:1.5px solid #AED9CB!important;border-radius:11px!important;padding:10px 15px!important;font-weight:700!important}
.gradio-container .tab-nav button:hover{background:#E4F3E7!important}
.gradio-container .tab-nav button.selected{background:#FFE6A5!important;color:#075E54!important;
 border-color:#DBD19C!important;box-shadow:0 2px 0 #D7C984}
.panel{border:1.6px solid #87C8B9;border-radius:18px;background:#FFFCF4;padding:24px;margin-top:18px;
 box-shadow:0 3px 0 #DCEBDD}
.panel h2,.panel h3{color:#075C55!important;margin-top:0!important}
#ask-workspace{border:1.8px solid #88C9B9!important;border-radius:19px!important;
 background:linear-gradient(180deg,#EBF7EC,#FFFCF3 35%)!important;padding:22px!important;
 box-shadow:0 4px 0 #DEEDE2!important}
#ask-workspace .form{background:transparent!important}
#ask-workspace label,#ask-workspace .label-wrap{font-weight:750!important;color:#174943!important}
#student-question textarea{background:#FFFEF8!important;color:#173834!important;
 border:1.5px solid #98CDBD!important;border-radius:12px!important;font-size:16px!important;
 min-height:110px!important}
#question-examples{background:#FFFEF8!important;color:#173834!important;border:1.5px solid #A7D4C7!important}
#ask-button{background:linear-gradient(100deg,#178F7D,#086E64)!important;color:#FFFAEA!important;
 border:0!important;border-radius:12px!important;min-height:49px!important;
 font-size:16px!important;font-weight:800!important;box-shadow:0 3px 0 #B9D7C9!important}
#ask-button:hover{background:linear-gradient(100deg,#27A38F,#0F8074)!important}
.result{background:#FFFCF2;border:1.7px solid #79BFAF;border-radius:16px;padding:22px 24px;
 color:#163D3A;margin-top:12px;overflow-wrap:anywhere;box-shadow:0 4px 0 #DAE9D9}
.result h3{color:#075F58!important;font-size:20px!important;margin:0 0 10px!important;line-height:1.4}
.result p{color:#28504C!important;margin:0 0 12px!important;font-size:15px!important;line-height:1.75}
.tag{display:inline-block;color:#07574F;background:#CDECDC;border-radius:9px;font-size:11px;
 font-weight:800;letter-spacing:.07em;padding:5px 9px;margin-bottom:12px}
.tag.warn{background:#FFE3B2;color:#68461B}
.tag.neutral{background:#E3F3DF;color:#185B52}
.evidence{background:#FFFCF4;border:1.4px solid #8FCABB;border-radius:14px;padding:15px 18px;
 margin:12px 0;overflow-wrap:anywhere}
.evidence strong{color:#0B635B!important}
.evidence p,.evidence small{color:#294A46!important;line-height:1.7}
.evidence mark{background:#FFE8A1;color:#283D36;border-radius:4px;padding:1px 3px}
.evidence a,.source-list a{color:#087A6C!important;font-weight:800!important;text-decoration:underline!important}
.source-button{display:inline-block!important;background:#DCF3E6!important;border:1px solid #8ACBB9;
 border-radius:9px;color:#0A665C!important;text-decoration:none!important;padding:8px 12px;margin:7px 0}
.source-button:hover{background:#CCECDD!important}
.smallnote{font-size:13px!important;color:#52756F!important;line-height:1.7!important}
#notes-footer{font-size:13px;color:#4D756F;margin-top:24px;border-top:1px solid #A6D3C7;padding-top:14px}
#source-index{max-height:490px;overflow:auto;background:#FFFCF4;border:1px solid #9CCDBF;
 border-radius:13px;padding:16px}
.gradio-container .accordion,.gradio-container .block{border-color:#A2D2C6!important}
footer{display:none!important}
@media (max-width:680px){
  .gradio-container{padding:10px!important}
  #masthead{padding:18px!important}
  .panel{padding:16px!important}
  #ask-workspace{padding:13px!important}
}
"""

ROBOT = '''<svg width="112" height="112" viewBox="0 0 88 88" aria-label="Pixel robot" role="img" xmlns="http://www.w3.org/2000/svg">
<rect x="40" y="4" width="8" height="13" fill="#FFE7A3"/><rect x="36" y="0" width="16" height="7" fill="#F4F7CA"/>
<rect x="16" y="19" width="56" height="8" fill="#B8E5C5"/><rect x="8" y="27" width="72" height="42" fill="#65BFA9"/>
<rect x="15" y="34" width="58" height="28" fill="#075C53"/><rect x="24" y="41" width="13" height="12" fill="#FFF2B6"/>
<rect x="51" y="41" width="13" height="12" fill="#FFF2B6"/><rect x="39" y="56" width="10" height="3" fill="#FFF9D7"/>
<rect x="0" y="36" width="8" height="19" fill="#D7EFD6"/><rect x="80" y="36" width="8" height="19" fill="#D7EFD6"/>
<rect x="20" y="69" width="48" height="11" fill="#168B78"/><rect x="26" y="80" width="12" height="7" fill="#76CDB5"/>
<rect x="50" y="80" width="12" height="7" fill="#76CDB5"/></svg>'''


def escape(v):
    return html.escape(str(v if v is not None else ''), quote=True)


def safe_url(url):
    text = str(url or '').strip()
    return escape(text) if re.match(r'^https?://', text, flags=re.I) else ''


def answer_card(result):
    if result['refused']:
        related = result.get('related_source') or {}
        excerpt = result.get('related_excerpt')
        url = safe_url(related.get('source_url'))
        related_html = ''
        if excerpt:
            link = (
                f'<a class="source-button" href="{url}" target="_blank" '
                'rel="noopener noreferrer">Check original document</a>'
                if url else ''
            )
            related_html = (
                '<h3>Closest relevant university passage</h3>'
                '<p class="smallnote">Context only — this excerpt is not a verified answer.</p>'
                f'<p>{escape(excerpt)}</p>{link}'
            )
        return ('<section class="result"><span class="tag warn">ANSWER NOT VERIFIED</span>'
                '<h3>Here is what I could find</h3>'
                f'<p>{escape(result["refusal_message"])}</p>'
                f'{related_html}'
                '<p class="smallnote">The original policy document is the authoritative source. '
                'CPA does not invent deadlines, eligibility or legal requirements.</p></section>')
    state = 'SOURCE-BACKED EXTRACT · PROVISIONAL'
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
            'It is not the probability that the answer is correct. The revised evidence rule needs recalibration on '
            'development questions only and cannot guarantee factual correctness.</p>'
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
        gr.HTML(f'<header id="masthead"><div style="display:flex;align-items:center;gap:22px;justify-content:space-between;flex-wrap:wrap"><div style="flex:1;min-width:230px"><h1>Campus Policy Assistant (CPA)</h1><p>CPA searches public VILNIUS TECH documents to help students find answers, shows supporting source text, and indicates when a reliable answer cannot be found.</p></div>{ROBOT}</div></header>')
        tabs = gr.Tabs(selected='intro')
        with tabs:
            with gr.Tab('Welcome', id='intro'):
                gr.HTML('<div class="panel"><h2>Policy questions, with sources</h2><p>Ask a university-related question. CPA recognizes its topic, searches university documents, and displays a relevant passage with a link to the original source. When supporting information is missing, CPA explains why no answer was returned.</p><p><strong>Research status:</strong> Real topic classification and document search are connected. Refusal behaviour is calibrated using development questions; a final human evaluation is still required.</p></div>')
                forward = gr.Button('Start exploring →', variant='primary')
            with gr.Tab('Ask a question', id='ask'):
                with gr.Group(elem_id='ask-workspace'):
                    gr.Markdown('### Find an answer')
                    question = gr.Textbox(label='Type your question', lines=3, placeholder='For example: How do I apply for student housing?', elem_id='student-question')
                    examples = gr.Dropdown(choices=sample_questions(), label='Or select a sample question', value=None, allow_custom_value=False, elem_id='question-examples', info='Includes classification examples and tuning-only refusal examples verified on the current system; no held-out final questions.')
                    gr.Markdown('<small>Choose a **Refusal example (tuning)** to see CPA withhold an answer when it cannot verify enough evidence. Refusal does not imply the information does not exist. The system may still make errors.</small>')
                    submit = gr.Button('SEARCH UNIVERSITY DOCUMENTS', elem_id='ask-button')
                    gr.Markdown('Answer selection is provisional after retrieval improvements; extracted answers require manual evaluation against official sources.')
                response = gr.HTML('<div class="result"><span class="tag neutral">READY</span><h3>Enter a question to begin.</h3></div>')
                with gr.Accordion('Search results · passages and scores', open=False):
                    passages = gr.HTML('<div class="evidence">Search results will appear after a question is submitted.</div>')
                analysis = gr.HTML('')
                submit.click(run_query, inputs=[question,examples], outputs=[response,passages,analysis])
                question.submit(run_query, inputs=[question,examples], outputs=[response,passages,analysis])
                examples.change(lambda s: str(s or '').split(' · ',1)[-1], inputs=examples, outputs=question)
                next_docs = gr.Button('Browse source documents →')
            with gr.Tab('Source library', id='documents'):
                gr.HTML('<div class="panel"><h2>Original source documents</h2><p>Browse the public documents used by CPA. Select a link to open the original source when one is available.</p></div>')
                gr.HTML(list_documents())
                back_ask = gr.Button('← Back to questions')
            with gr.Tab('How it works', id='method'):
                gr.HTML('<div class="panel"><h2>The process, in plain language</h2><p><strong>1.</strong> CPA identifies the topic of the student question.</p><p><strong>2.</strong> It searches university documents for relevant passages.</p><p><strong>3.</strong> It copies a matching sentence from the document, without inventing a new answer.</p><p><strong>4.</strong> If evidence is insufficient, it explains why an answer cannot be provided.</p><p><strong>5.</strong> It displays the original document link and search scores for checking.</p><h3>What does a score mean?</h3><p>The BM25 score reflects how closely the words in a question match the words in a document. It can be larger than 1. It is not a percentage of accuracy.</p></div>')
                back_intro = gr.Button('← Back to welcome')
            with gr.Tab('Finish', id='finish'):
                gr.HTML('<div class="panel"><h2>Thank you for exploring</h2><p>This university-policy assistant is a research prototype. It is not a replacement for official VILNIUS TECH guidance.</p><p>The final evaluation will measure supported answers and appropriate refusals using the held-out questions.</p></div>')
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