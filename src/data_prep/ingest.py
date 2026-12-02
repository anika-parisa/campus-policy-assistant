"""Raw documents -> cleaned text -> cleaned_passages.csv + two chunkings.
Raw files must be named by source ID, e.g. data/raw/DOC-003.html. To run: python -m src.data_prep.ingest"""
import json
import re
import sys
from collections import Counter
 
import pandas as pd
 
from pathlib import Path
 
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
ID_COL = "docID"  #header of the source-ID column in data/sources.csv
RIGHTS_COL = "reuse_note"  #reuse rights
 
HEAD = re.compile(r"^(#+\s|\d+(\.\d+)*[.)]?\s+[A-Z]|(?i:chapter|section|article|part|clause)\s+\d+)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w/])\+?\d[\d\s\-().]{7,}\d")
DATE = re.compile(r"^\d{1,2}[./-]\d{1,2}[./-]\d{2,4}")
MD_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
URL = re.compile(r"https?://\S+|www\.\S+")
 
 
def html_to_text(html):
    from bs4 import BeautifulSoup, NavigableString
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["nav", "header", "footer", "script", "style", "aside", "form"]):
        t.decompose()
    for t in soup(["a", "span", "b", "i", "strong", "em"]):
        t.unwrap()
    soup.smooth()
    for h in soup.find_all(["h1", "h2", "h3"]):
        h.replace_with(NavigableString("\n\n# " + h.get_text(" ", strip=True) + "\n"))
    return soup.get_text("\n")
 
 
def read_doc(path):
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        pages = PdfReader(str(path)).pages
        return "\n".join(f"[[PAGE {i}]]\n{p.extract_text() or ''}" for i, p in enumerate(pages, 1))
    text = path.read_text(encoding="utf-8", errors="ignore")
    is_html = re.search(r"<(html|body|div|p|a|h[1-6]|br|span|li|ul|table)\b", text, re.I)
    return html_to_text(text) if path.suffix.lower() in (".html", ".htm") or is_html else text
 
 
def _phone(m):
    s = m.group(0)
    digits = sum(c.isdigit() for c in s)
    return s if DATE.match(s) or not (s.startswith("+") or 9 <= digits <= 13) else "[phone]"
 
 
def scrub(text):
    """Remove links, replace emails and phone numbers with placeholders."""
    text = URL.sub("", MD_LINK.sub(r"\1", text))
    return PHONE.sub(_phone, EMAIL.sub("[email]", text))
 
 
def clean_docs(raw):
    """Drop menus/footers/page numbers (repeated lines), then scrub personal contact details."""
    n = len(raw)
    df = Counter(l for t in raw.values() for l in {x.strip() for x in t.splitlines()} if l)
    out = {}
    for name, t in raw.items():
        lines = [l.strip() for l in t.splitlines()]
        within = Counter(l for l in lines if l)
 
        def drop(l):
            return bool(l) and len(l) < 120 and not l.startswith("[[PAGE") and (
                (n >= 5 and df[l] >= 0.3 * n) or within[l] >= 3 or re.fullmatch(r"\d{1,3}", l))
 
        out[name] = scrub("\n".join(l for l in lines if not drop(l)))
    return out
 
 
def parse(text):
    """Text -> paragraphs, each with page, section number and section title."""
    paras, page, sec, title, buf, bpage = [], 1, 0, "", [], 1
    for line in text.splitlines() + [""]:
        m = re.fullmatch(r"\[\[PAGE (\d+)\]\]", line)
        if m:
            page = int(m.group(1))
            continue
        heading = (bool(HEAD.match(line)) and len(line.split()) <= 15
                   and (line.startswith("#") or not line.endswith((".", ";", ","))))
        if (not line or heading) and buf:
            paras.append(dict(text=" ".join(buf), page=bpage, sec=sec, title=title))
            buf = []
        if heading:
            sec += 1
            title = line.lstrip("# ").strip()
        elif line:
            if not buf:
                bpage = page
            buf.append(line)
    return paras
 
 
def chunk_fixed(name, paras, size=120, overlap=30):
    words = [(w, p["page"], p["title"]) for p in paras for w in p["text"].split()]
    out = []
    for i in range(0, max(len(words) - overlap, 1), size - overlap):
        w = words[i:i + size]
        out.append(dict(source=name, page=w[0][1], section=w[0][2], text=" ".join(x[0] for x in w)))
    return out
 
 
def split_sent(text, maxw):
    out = []
    for s in re.split(r"(?<=[.!?;])\s+", text):
        w = s.split()
        out += [" ".join(w[i:i + maxw]) for i in range(0, len(w), maxw)]
    return out
 
 
def chunk_section(name, paras, maxw=180):
    out = []
    for sec in sorted({p["sec"] for p in paras}):
        ps = [p for p in paras if p["sec"] == sec]
        units = [(u, p["page"]) for p in ps for u in split_sent(p["text"], maxw)]
        cur, pg = [], None
        for u, page in units + [("", None)]:  # sentinel flushes the last chunk
            if cur and (not u or len(" ".join(cur + [u]).split()) > maxw):
                out.append(dict(source=name, page=pg, section=ps[0]["title"], text=" ".join(cur)))
                cur = []
            if u:
                if not cur:
                    pg = page
                cur.append(u)
    return out
 
 
def main():
    srcs = pd.read_csv(DATA / "sources.csv", dtype=str).fillna("")
    if ID_COL not in srcs:
        sys.exit(f"set ID_COL in ingest.py; sources.csv columns are {list(srcs.columns)}")
    files = sorted(p for p in RAW.iterdir() if p.suffix.lower() in (".txt", ".html", ".htm", ".pdf"))
    missing = [p.name for p in files if p.stem not in set(srcs[ID_COL])]
    empty = list(srcs[srcs[RIGHTS_COL] == ""][ID_COL]) if RIGHTS_COL in srcs else []
    if missing or empty:
        sys.exit(f"sources.csv: no row for {missing}; rights empty for {empty}")
    if len(files) < 30:
        print(f"WARNING: {len(files)} documents, the spec needs at least 30")
    clean = clean_docs({p.stem: read_doc(p) for p in files})
    (DATA / "clean").mkdir(exist_ok=True)
    for sid, t in clean.items():
        (DATA / "clean" / f"{sid}.txt").write_text(t, encoding="utf-8")
    parsed = {sid: parse(t) for sid, t in clean.items()}
    rows = [dict(passage_id=f"{sid}-P{i:03d}", source_id=sid, page=p["page"], section=p["title"], text=p["text"])
            for sid, paras in parsed.items() for i, p in enumerate(paras)]
    pd.DataFrame(rows).to_csv(DATA / "cleaned_passages.csv", index=False, encoding="utf-8")
    print("cleaned_passages", len(rows))
    for strat, chunker in (("fixed", chunk_fixed), ("section", chunk_section)):
        ps = [p for sid, paras in parsed.items() for p in chunker(sid, paras) if len(p["text"].split()) >= 8]
        df = pd.DataFrame(ps).rename(columns={"source": "source_id"})
        df.insert(0, "chunk_id", [f"{strat}-{i:04d}" for i in range(len(df))])
        df.to_csv(DATA / f"chunks_{strat}.csv", index=False, encoding="utf-8")
        print(strat, len(df), "chunks")
 
 
if __name__ == "__main__":
    main()
 """Raw documents -> cleaned text -> two passage sets (fixed, section). English."""
import json
import re
import sys
from collections import Counter
 
import pandas as pd
 
from .common import DATA, RAW
 
HEAD = re.compile(r"^(#+\s|\d+(\.\d+)*[.)]?\s+[A-Z]|(?i:chapter|section|article|part|clause)\s+\d+)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w/])\+?\d[\d\s\-().]{7,}\d")
DATE = re.compile(r"^\d{1,2}[./-]\d{1,2}[./-]\d{2,4}")
MD_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
URL = re.compile(r"https?://\S+|www\.\S+")
 
 
def html_to_text(html):
    from bs4 import BeautifulSoup, NavigableString
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["nav", "header", "footer", "script", "style", "aside", "form"]):
        t.decompose()
    for t in soup(["a", "span", "b", "i", "strong", "em"]):
        t.unwrap()  # keep inline text on the same line
    soup.smooth()
    for h in soup.find_all(["h1", "h2", "h3"]):
        h.replace_with(NavigableString("\n\n# " + h.get_text(" ", strip=True) + "\n"))
    return soup.get_text("\n")
 
 
def read_doc(path):
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        pages = PdfReader(str(path)).pages
        return "\n".join(f"[[PAGE {i}]]\n{p.extract_text() or ''}" for i, p in enumerate(pages, 1))
    text = path.read_text(encoding="utf-8", errors="ignore")
    is_html = re.search(r"<(html|body|div|p|a|h[1-6]|br|span|li|ul|table)\b", text, re.I)
    return html_to_text(text) if path.suffix.lower() in (".html", ".htm") or is_html else text
 
 
def _phone(m):
    s = m.group(0)
    digits = sum(c.isdigit() for c in s)
    return s if DATE.match(s) or not (s.startswith("+") or 9 <= digits <= 13) else "[phone]"
 
 
def scrub(text):
    """Remove links, replace emails and phone numbers with placeholders."""
    text = URL.sub("", MD_LINK.sub(r"\1", text))
    return PHONE.sub(_phone, EMAIL.sub("[email]", text))
 
 
def clean_docs(raw):
    """Drop menus/footers/page numbers (repeated lines), then scrub personal contact details."""
    n = len(raw)
    df = Counter(l for t in raw.values() for l in {x.strip() for x in t.splitlines()} if l)
    out = {}
    for name, t in raw.items():
        lines = [l.strip() for l in t.splitlines()]
        within = Counter(l for l in lines if l)
 
        def drop(l):
            return bool(l) and len(l) < 120 and not l.startswith("[[PAGE") and (
                (n >= 5 and df[l] >= 0.3 * n) or within[l] >= 3 or re.fullmatch(r"\d{1,3}", l))
 
        out[name] = scrub("\n".join(l for l in lines if not drop(l)))
    return out
 
 
def parse(text):
    """Text -> paragraphs, each with page, section number and section title."""
    paras, page, sec, title, buf, bpage = [], 1, 0, "", [], 1
    for line in text.splitlines() + [""]:
        m = re.fullmatch(r"\[\[PAGE (\d+)\]\]", line)
        if m:
            page = int(m.group(1))
            continue
        heading = (bool(HEAD.match(line)) and len(line.split()) <= 15
                   and (line.startswith("#") or not line.endswith((".", ";", ","))))
        if (not line or heading) and buf:
            paras.append(dict(text=" ".join(buf), page=bpage, sec=sec, title=title))
            buf = []
        if heading:
            sec += 1
            title = line.lstrip("# ").strip()
        elif line:
            if not buf:
                bpage = page
            buf.append(line)
    return paras
 
 
def chunk_fixed(name, paras, size=120, overlap=30):
    words = [(w, p["page"], p["title"]) for p in paras for w in p["text"].split()]
    out = []
    for i in range(0, max(len(words) - overlap, 1), size - overlap):
        w = words[i:i + size]
        out.append(dict(source=name, page=w[0][1], section=w[0][2], text=" ".join(x[0] for x in w)))
    return out
 
 
def split_sent(text, maxw):
    out = []
    for s in re.split(r"(?<=[.!?;])\s+", text):
        w = s.split()
        out += [" ".join(w[i:i + maxw]) for i in range(0, len(w), maxw)]
    return out
 
 
def chunk_section(name, paras, maxw=180):
    out = []
    for sec in sorted({p["sec"] for p in paras}):
        ps = [p for p in paras if p["sec"] == sec]
        units = [(u, p["page"]) for p in ps for u in split_sent(p["text"], maxw)]
        cur, pg = [], None
        for u, page in units + [("", None)]:  # sentinel flushes the last chunk
            if cur and (not u or len(" ".join(cur + [u]).split()) > maxw):
                out.append(dict(source=name, page=pg, section=ps[0]["title"], text=" ".join(cur)))
                cur = []
            if u:
                if not cur:
                    pg = page
                cur.append(u)
    return out
 
 
def main():
    srcs = pd.read_csv(DATA / "sources.csv", dtype=str).fillna("")
    files = sorted(p for p in RAW.iterdir() if p.suffix.lower() in (".txt", ".html", ".htm", ".pdf"))
    missing = [p.name for p in files if p.name not in set(srcs.file)]
    empty = list(srcs[(srcs.licence == "") | (srcs.reuse_note == "")].file)
    if missing or empty:
        sys.exit(f"sources.csv: no row for {missing}; licence/reuse_note empty for {empty}")
    if len(files) < 30:
        print(f"WARNING: {len(files)} documents, the spec needs at least 30")
    clean = clean_docs({p.name: read_doc(p) for p in files})
    (DATA / "clean").mkdir(exist_ok=True)
    for name, t in clean.items():
        (DATA / "clean" / (name + ".txt")).write_text(t, encoding="utf-8")
    parsed = {name: parse(t) for name, t in clean.items()}
    for strat, chunker in (("fixed", chunk_fixed), ("section", chunk_section)):
        ps = [p for name, paras in parsed.items() for p in chunker(name, paras) if len(p["text"].split()) >= 8]
        for i, p in enumerate(ps):
            p["id"] = f"{strat}-{i:04d}"
        with open(DATA / f"passages_{strat}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(p, ensure_ascii=False) + "\n" for p in ps)
        print(strat, len(ps), "passages")
 
 
if __name__ == "__main__":
    main()
 
