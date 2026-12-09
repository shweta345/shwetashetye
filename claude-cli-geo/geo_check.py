#!/usr/bin/env python3
"""geo-check: AEO/GEO checks plus a query fan-out coverage test for a Markdown or HTML page.

Two modes:
  --mode static   Rule-based checks and a templated fan-out (5 branded + 5 non-branded queries).
                  Coverage is lexical. No API key needed.
  --mode llm      The same rules, plus Claude generates the fan-out queries, judges whether the
                  page answers each one by meaning, and adds qualitative findings.

Examples:
  python geo_check.py page.md --brand "Acme Notes"
  python geo_check.py page.html --brand "Acme Notes" --topic "create notes with an API" --mode llm

Exit code is 1 if any finding has severity "error".
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple

# Check the model list in the Claude docs and override with CLAUDE_MODEL or --model if needed.
DEFAULT_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
SEV = {"error": 0, "warning": 1, "info": 2}
STOPWORDS = set(
    "a an the of for and or to in on with is are what how does do why when can i my your vs "
    "from about it this that by".split()
)
GENERIC_HEADINGS = {"overview", "introduction", "details", "more", "other", "miscellaneous",
                    "summary", "notes", "info", "information"}
VAGUE_LINKS = {"click here", "here", "this link", "link", "read more", "this page", "learn more"}
STOCK_PHRASES = ["in today's fast-paced", "fast-paced digital", "leverage", "leveraging", "unlock",
                 "cutting-edge", "seamless", "game-changer", "revolutioniz", "delve", "unparalleled",
                 "world-class", "state-of-the-art", "best-in-class"]
QUESTION = re.compile(r"^(what|how|why|when|where|which|who|can|does|do|is|are|should)\b|\?\s*$", re.I)
MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"], 1)}


# ------------------------------------------------------------------ data structures
@dataclass
class Block:
    kind: str  # heading | paragraph | list | table | code
    text: str
    level: int = 0
    line: Optional[int] = None


@dataclass
class Page:
    blocks: List[Block]
    meta: Dict[str, str]
    links: List[Tuple[str, str]]
    images: List[Tuple[str, str]]
    jsonld: int = 0
    is_html: bool = False


@dataclass
class Finding:
    source: str  # rule | claude
    severity: str  # error | warning | info
    category: str
    line: Optional[int]
    issue: str
    fix: str = ""
    basis: str = ""  # where the check comes from


@dataclass
class QueryResult:
    kind: str  # branded | non-branded
    query: str
    status: str  # covered | partial | gap  (static)  or  answered | partial | missing (claude)
    evidence: str = ""
    gap: str = ""
    method: str = "static"


# ------------------------------------------------------------------ parsing
def plain(text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[*_`>#]", "", text)


def parse_markdown(text: str) -> Page:
    lines = text.splitlines()
    meta: Dict[str, str] = {}
    start = 0
    if lines and lines[0].strip() == "---":
        for j in range(1, len(lines)):
            if lines[j].strip() == "---":
                for entry in lines[1:j]:
                    if ":" in entry:
                        k, v = entry.split(":", 1)
                        meta[k.strip().lower()] = v.strip().strip("\"'")
                start = j + 1
                break
    blocks: List[Block] = []
    links: List[Tuple[str, str]] = []
    images: List[Tuple[str, str]] = []
    para: List[str] = []
    lst: List[str] = []
    tbl: List[str] = []
    pos = {"para": 0, "lst": 0, "tbl": 0}
    in_code, code, code_line = False, [], 0

    def flush():
        if para:
            blocks.append(Block("paragraph", " ".join(para), line=pos["para"]))
            para.clear()
        if lst:
            blocks.append(Block("list", "\n".join(lst), line=pos["lst"]))
            lst.clear()
        if tbl:
            blocks.append(Block("table", "\n".join(tbl), line=pos["tbl"]))
            tbl.clear()

    for n in range(start, len(lines)):
        ln, raw = n + 1, lines[n]
        s = raw.strip()
        if s.startswith("```"):
            flush()
            if not in_code:
                in_code, code, code_line = True, [], ln
            else:
                in_code = False
                blocks.append(Block("code", "\n".join(code), line=code_line))
            continue
        if in_code:
            code.append(raw)
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", s)
        if m:
            flush()
            blocks.append(Block("heading", m.group(2), level=len(m.group(1)), line=ln))
            continue
        if not s:
            flush()
            continue
        for im in re.finditer(r"!\[([^\]]*)\]\(([^)\s]*)[^)]*\)", s):
            images.append((im.group(1), im.group(2)))
        for lk in re.finditer(r"(?<!!)\[([^\]]+)\]\(([^)\s]*)[^)]*\)", s):
            links.append((lk.group(1), lk.group(2)))
        if re.match(r"^([-*+]|\d+\.)\s+", s):
            if para or tbl:
                flush()
            if not lst:
                pos["lst"] = ln
            lst.append(s)
        elif s.startswith("|"):
            if para or lst:
                flush()
            if not tbl:
                pos["tbl"] = ln
            tbl.append(s)
        else:
            if lst or tbl:
                flush()
            if not para:
                pos["para"] = ln
            para.append(s)
    flush()
    if in_code:
        blocks.append(Block("code", "\n".join(code), line=code_line))
    return Page(blocks, meta, links, images)


class _HTMLExtract(HTMLParser):
    SKIP = {"script", "style", "noscript", "template"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: List[Block] = []
        self.meta: Dict[str, str] = {}
        self.links: List[Tuple[str, str]] = []
        self.images: List[Tuple[str, str]] = []
        self.jsonld = 0
        self._kind: Optional[str] = None
        self._level = 0
        self._buf: List[str] = []
        self._skip = 0
        self._in_title = False
        self._title: List[str] = []
        self._lists: List[List[str]] = []
        self._href: Optional[str] = None
        self._atext: List[str] = []

    def _open(self, kind, level=0):
        if self._kind is None:
            self._kind, self._level, self._buf = kind, level, []

    def _close(self):
        text = " ".join("".join(self._buf).split())
        if text:
            if self._kind == "li":
                if self._lists:
                    self._lists[-1].append(text)
            else:
                self.blocks.append(Block(self._kind, text, self._level))
        self._kind = None

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag in self.SKIP:
            if tag == "script" and "ld+json" in a.get("type", ""):
                self.jsonld += 1
            self._skip += 1
            return
        if self._skip:
            return
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = (a.get("name") or a.get("property")).lower()
            if name:
                self.meta[name] = a.get("content", "")
        elif tag == "link" and a.get("rel", "").lower() == "canonical":
            self.meta["canonical"] = a.get("href", "")
        elif re.fullmatch(r"h[1-6]", tag):
            self._open("heading", int(tag[1]))
        elif tag == "p":
            self._open("paragraph")
        elif tag in ("ul", "ol"):
            self._lists.append([])
        elif tag == "li":
            self._open("li")
        elif tag == "table":
            self._open("table")
        elif tag == "pre":
            self._open("code")
        elif tag == "img":
            self.images.append((a.get("alt", ""), a.get("src", "")))
        elif tag == "a":
            self._href, self._atext = a.get("href", ""), []

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
            return
        if self._skip:
            return
        if tag == "title":
            self._in_title = False
            self.meta["title"] = " ".join("".join(self._title).split())
        elif re.fullmatch(r"h[1-6]", tag) and self._kind == "heading":
            self._close()
        elif tag == "p" and self._kind == "paragraph":
            self._close()
        elif tag == "li" and self._kind == "li":
            self._close()
        elif tag == "table" and self._kind == "table":
            self._close()
        elif tag == "pre" and self._kind == "code":
            self._close()
        elif tag in ("ul", "ol") and self._lists:
            items = self._lists.pop()
            if items:
                self.blocks.append(Block("list", "\n".join("- " + i for i in items)))
        elif tag == "a" and self._href is not None:
            self.links.append((" ".join("".join(self._atext).split()), self._href))
            self._href = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self._title.append(data)
        if self._href is not None:
            self._atext.append(data)
        if self._kind:
            self._buf.append(data)


def parse_html(text: str) -> Page:
    p = _HTMLExtract()
    p.feed(text)
    return Page(p.blocks, p.meta, p.links, p.images, p.jsonld, True)


def load_page(path: str) -> Page:
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if path.lower().endswith((".html", ".htm")) or text.lstrip().lower().startswith(("<!doctype", "<html")):
        return parse_html(text)
    return parse_markdown(text)


def page_to_text(page: Page, cap: int = 30000) -> str:
    out = []
    for b in page.blocks:
        out.append(("#" * max(b.level, 1) + " " + b.text) if b.kind == "heading" else b.text)
    return "\n\n".join(out)[:cap]


# ------------------------------------------------------------------ helpers for rules
def parse_date(s: str) -> Optional[dt.date]:
    s = s.strip()
    try:
        m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
        if m:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = re.search(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", s)
        if m and m.group(1).lower() in MONTHS:
            return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
        m = re.search(r"([A-Za-z]+)\s+(\d{4})", s)
        if m and m.group(1).lower() in MONTHS:
            return dt.date(int(m.group(2)), MONTHS[m.group(1).lower()], 1)
    except ValueError:
        return None
    return None


def find_date(page: Page) -> Optional[dt.date]:
    for key in ("last_updated", "last-updated", "updated", "modified", "article:modified_time",
                "date", "article:published_time"):
        if key in page.meta:
            d = parse_date(page.meta[key])
            if d:
                return d
    text = " ".join(b.text for b in page.blocks if b.kind != "code")
    m = re.search(r"(?:last updated|updated|published)[:\s]+([A-Za-z0-9 ,\-]{4,30})", text, re.I)
    return parse_date(m.group(1)) if m else None


def has_definition(page: Page, brand: str) -> bool:
    text = " ".join(plain(b.text) for b in page.blocks if b.kind in ("paragraph", "list", "table"))
    first = " ".join(text.split()[:150])
    pat = rf"\b{re.escape(brand)}\b[^.]{{0,60}}\b(is|are|lets|helps|provides|enables|offers|allows|makes)\b"
    return bool(re.search(pat, first, re.I))


# ------------------------------------------------------------------ static rules
def check_rules(page: Page, brand: str, max_age: int, today: dt.date) -> List[Finding]:
    out: List[Finding] = []

    def add(sev, cat, line, issue, fix, basis):
        out.append(Finding("rule", sev, cat, line, issue, fix, basis))

    headings = [b for b in page.blocks if b.kind == "heading"]
    body = [b for b in page.blocks if b.kind in ("paragraph", "list", "table")]
    all_text = " ".join(plain(b.text) for b in body)
    n_words = len(all_text.split())
    h1s = [h for h in headings if h.level == 1]

    # Structure (both sources: clear hierarchy helps readers and machines)
    if not h1s:
        add("warning", "structure", None, "No H1 heading.", "Add one H1 that names the page topic.", "Google + Ahrefs")
    elif len(h1s) > 1:
        add("warning", "structure", h1s[1].line, "More than one H1 heading.", "Keep a single H1.", "Ahrefs")
    last = 0
    for h in headings:
        if last and h.level > last + 1:
            add("warning", "structure", h.line, f"Heading level jumps from H{last} to H{h.level}.",
                "Use consecutive levels so the outline stays clear.", "Ahrefs")
        last = h.level
        if plain(h.text).strip().lower() in GENERIC_HEADINGS:
            add("info", "structure", h.line, f'Generic heading "{h.text}".',
                "Use a descriptive heading that says what the section answers.", "Google (organize for readers)")

    # AEO: question headings and answer-first structure
    questions = 0
    for i, b in enumerate(page.blocks):
        if b.kind == "heading" and QUESTION.search(plain(b.text).strip()):
            questions += 1
            nxt = page.blocks[i + 1] if i + 1 < len(page.blocks) else None
            if nxt and nxt.kind == "paragraph" and len(plain(nxt.text).split()) > 60:
                add("warning", "aeo", b.line, f'The answer under "{b.text}" is not stated up front '
                    f"(first paragraph is {len(plain(nxt.text).split())} words).",
                    "Lead with a one or two sentence answer, then add detail.", "Ahrefs")
    if n_words > 300 and questions == 0:
        add("info", "aeo", None, "No question-style headings.",
            "If readers ask these questions, consider headings that mirror them and answer them explicitly.",
            "Ahrefs")

    # Entity clarity
    if brand:
        if not has_definition(page, brand):
            add("warning", "geo", None, f'The first 150 words never state what "{brand}" is or does.',
                "Add a plain, factual definition sentence early.", "Ahrefs (clear, factual descriptions)")
        title = (h1s[0].text if h1s else "") + " " + page.meta.get("title", "")
        if brand.lower() not in title.lower():
            add("warning", "geo", None, f'"{brand}" does not appear in the H1 or title.',
                "Name the product or brand in the title so the entity is unambiguous.", "Ahrefs")

    # Readability
    for b in page.blocks:
        if b.kind == "paragraph" and len(plain(b.text).split()) > 80:
            add("warning", "clarity", b.line, f"Paragraph is {len(plain(b.text).split())} words long.",
                "Split it or turn steps into a list.", "Ahrefs + Google")
    if n_words > 400 and not any(b.kind in ("list", "table") for b in page.blocks):
        add("info", "clarity", None, "No lists or tables on a long page.",
            "Use lists or tables for steps, options, and comparisons.", "Ahrefs")
    numbers = len(re.findall(r"\b\d[\d,.]*\b", all_text))
    if n_words >= 200 and numbers / (n_words / 500.0) < 2:
        add("info", "geo", None, f"Few concrete facts or figures ({numbers} numbers in {n_words} words).",
            "Where true and useful, add specifics: limits, versions, dates, measurements.", "Ahrefs")

    # Freshness and accuracy
    d = find_date(page)
    if d is None:
        add("info", "freshness", None, "No publication or update date found.",
            "Show a last-updated date, and keep it accurate.", "Google + Ahrefs")
    else:
        age = (today.year - d.year) * 12 + today.month - d.month
        if age > max_age:
            add("warning", "freshness", None, f"Last updated {d.isoformat()} ({age} months ago).",
                "Review for accuracy and update the date only if content was actually checked.", "Google + Ahrefs")

    # Links and images
    for text, href in page.links:
        if text.strip().lower() in VAGUE_LINKS:
            add("warning", "clarity", None, f'Vague link text: "{text}".',
                "Describe the destination in the link text.", "Google (helpful structure)")
    for alt, src in page.images:
        if not alt.strip():
            add("warning", "accessibility", None, f"Image has no alt text: {src or '(no src)'}.",
                "Add a short description.", "Google (image SEO)")

    # Generic or promotional phrasing (non-commodity content)
    for b in body:
        low = plain(b.text).lower()
        hits = [p for p in STOCK_PHRASES if p in low]
        if hits:
            add("info", "content", b.line, "Stock or promotional phrasing: " + ", ".join(hits) + ".",
                "Replace with a specific, checkable statement.", "Google (non-commodity content)")

    # HTML-only technical checks
    if page.is_html:
        robots = page.meta.get("robots", "").lower()
        if "noindex" in robots or "nosnippet" in robots or re.search(r"max-snippet:\s*0", robots):
            add("error", "technical", None, f'Robots meta tag blocks indexing or snippets ("{robots}").',
                "A page must be indexed and eligible for a snippet to appear in Google's generative AI features.",
                "Google")
        if not page.meta.get("title"):
            add("warning", "technical", None, "No <title> element.", "Add a descriptive title.", "Google")
        if not page.meta.get("description"):
            add("info", "technical", None, "No meta description.", "Add one if you control the snippet text.", "Google")
        if not page.meta.get("canonical"):
            add("info", "technical", None, "No canonical link.", "Add rel=canonical if duplicates exist.", "Google")
    return out


# ------------------------------------------------------------------ fan-out
def derive_topic(page: Page, brand: str) -> str:
    h1 = next((b.text for b in page.blocks if b.kind == "heading" and b.level == 1), "")
    raw = plain(h1) or page.meta.get("title", "") or "this topic"
    topic = re.sub(re.escape(brand), "", raw, flags=re.I) if brand else raw
    topic = re.sub(r"[^\w\s-]", " ", topic)
    return " ".join(topic.split()).lower() or "this topic"


def static_fanout(brand: str, topic: str) -> Tuple[List[str], List[str]]:
    branded = [f"what is {brand}", f"how does {brand} work", f"{brand} {topic}",
               f"{brand} vs alternatives", f"how to get started with {brand}"]
    non_branded = [f"what is {topic}", f"how to {topic}", f"{topic} step by step",
                   f"{topic} best practices", f"{topic} common errors and fixes"]
    return branded, non_branded


def stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def tokens_in(text: str) -> set:
    return {stem(t) for t in re.findall(r"[a-z0-9]+", text.lower())}


def sections(page: Page) -> List[Tuple[str, str]]:
    secs, name, buf = [], "(intro)", []
    for b in page.blocks:
        if b.kind == "heading":
            secs.append((name, " ".join(buf)))
            name, buf = plain(b.text), [plain(b.text)]
        else:
            buf.append(plain(b.text))
    secs.append((name, " ".join(buf)))
    return [(n, t) for n, t in secs if t.strip()]


def static_coverage(kind: str, query: str, brand: str, page: Page) -> QueryResult:
    brand_tokens = set(re.findall(r"[a-z0-9]+", brand.lower()))
    words = {stem(t): t for t in re.findall(r"[a-z0-9]+", query.lower())
             if t not in STOPWORDS and t not in brand_tokens}
    need = set(words)
    if not need:  # a bare definitional query such as "what is <brand>"
        ok = has_definition(page, brand)
        return QueryResult(kind, query, "covered" if ok else "gap",
                           "definition sentence found early" if ok else "", "" if ok else "No early definition.")
    secs = sections(page)
    best_name, best = "", 0.0
    for name, text in secs:
        frac = len(need & tokens_in(text)) / len(need)
        if frac > best:
            best_name, best = name, frac
    page_frac = len(need & tokens_in(" ".join(t for _, t in secs))) / len(need)
    if best >= 0.8:
        status = "covered"
    elif best >= 0.5 or page_frac >= 0.8:
        status = "partial"
    else:
        status = "gap"
    missing = sorted(words[s] for s in need - tokens_in(" ".join(t for _, t in secs)))
    return QueryResult(kind, query, status,
                       f'best section: "{best_name}" ({best:.0%} of terms)' if best_name else "",
                       ("terms not on page: " + ", ".join(missing)) if missing else "")


# ------------------------------------------------------------------ Claude calls
FANOUT_SYSTEM = """You generate a query fan-out set, the related sub-queries a generative AI search system might issue to research a topic.
Given a brand, a topic, a title, and a page excerpt, return ONLY a JSON object:
{"branded": [5 strings], "non_branded": [5 strings]}
Branded queries must contain the brand name. Non-branded queries must not. Make them realistic and varied: definitions, how-to, comparisons, limits, troubleshooting. No prose, no code fences."""

EVAL_SYSTEM = """You evaluate a web page against a list of search queries and review it for answer-engine (AEO) and generative-engine (GEO) quality.
Return ONLY a JSON object:
{"queries": [{"query": "...", "status": "answered|partial|missing", "evidence": "up to 15 words copied exactly from the page, or empty", "gap": "what is missing, or empty"}],
 "findings": [{"severity": "error|warning|info", "category": "answer-first|non-commodity|accuracy-risk|clarity|entity-clarity", "quote": "up to 15 words copied exactly from the page", "issue": "...", "fix": "..."}]}
Rules:
- Judge by meaning, not keyword overlap. Synonyms count.
- Include exactly one entry per query, in the order given.
- Flag claims an expert should verify. Do not assert that something is factually wrong unless the page contradicts itself.
- Assess whether the content offers a unique, experience-based point of view or only restates common knowledge.
- Do not penalize the absence of llms.txt files, special markup, or content chunking.
- Do not suggest creating a separate page for each query.
- At most 8 findings, ordered by impact."""


def parse_json_object(raw: str) -> dict:
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    first, last = raw.find("{"), raw.rfind("}")
    if first == -1 or last < first:
        raise ValueError("No JSON object found in model reply.")
    data = json.loads(raw[first:last + 1])
    if not isinstance(data, dict):
        raise ValueError("Model reply was not a JSON object.")
    return data


def _ask(system: str, user: str, model: str, max_tokens: int) -> str:
    import anthropic  # imported here so static runs need no SDK or key

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    resp = client.messages.create(model=model, max_tokens=max_tokens, system=system,
                                  messages=[{"role": "user", "content": user}])
    return "".join(b.text for b in resp.content if b.type == "text")


def llm_fanout(page: Page, brand: str, topic: str, model: str) -> Tuple[List[str], List[str], int]:
    payload = {"brand": brand, "topic": topic, "title": page.meta.get("title", ""),
               "excerpt": page_to_text(page, 3000)}
    data = parse_json_object(_ask(FANOUT_SYSTEM, json.dumps(payload), model, 800))
    b = [str(q) for q in data.get("branded", []) if brand.lower() in str(q).lower()][:5]
    n = [str(q) for q in data.get("non_branded", []) if brand.lower() not in str(q).lower()][:5]
    sb, sn = static_fanout(brand, topic)
    padded = (5 - len(b)) + (5 - len(n))
    b += [q for q in sb if q not in b][: 5 - len(b)]
    n += [q for q in sn if q not in n][: 5 - len(n)]
    return b, n, padded


def llm_evaluate(page: Page, queries: List[Tuple[str, str]], model: str):
    user = f"<page>\n{page_to_text(page)}\n</page>\n<queries>\n{json.dumps([q for _, q in queries])}\n</queries>"
    data = parse_json_object(_ask(EVAL_SYSTEM, user, model, 3000))
    by_query = {str(x.get("query", "")): x for x in data.get("queries", []) if isinstance(x, dict)}
    results = []
    for kind, q in queries:
        x = by_query.get(q, {})
        status = x.get("status", "unknown")
        results.append(QueryResult(kind, q, status if status in ("answered", "partial", "missing") else "unknown",
                                   str(x.get("evidence", "")), str(x.get("gap", "")), "claude"))
    findings = []
    for item in data.get("findings", []):
        if not isinstance(item, dict):
            continue
        sev = item.get("severity", "info")
        issue = str(item.get("issue", ""))
        quote = str(item.get("quote", ""))
        if quote:
            issue = f'{issue} (near: "{quote}")'
        findings.append(Finding("claude", sev if sev in SEV else "info", str(item.get("category", "clarity")),
                                None, issue, str(item.get("fix", "")), "LLM judgment"))
    return results, findings


# ------------------------------------------------------------------ report
def render(path, mode, model, page, findings, queries, notes) -> str:
    counts = {s: sum(f.severity == s for f in findings) for s in SEV}
    good = ("covered", "answered")
    q_ok = sum(q.status in good for q in queries)
    q_part = sum(q.status == "partial" for q in queries)
    q_bad = len(queries) - q_ok - q_part
    out = [f"# GEO/AEO check: {path}", "",
           f"Mode: {mode}" + (f" (model: {model})" if mode == "llm" else ""), "",
           f"Findings: {counts['error']} errors, {counts['warning']} warnings, {counts['info']} info.",
           f"Fan-out coverage: {q_ok} covered, {q_part} partial, {q_bad} gaps or unknown (of {len(queries)} queries).",
           "", "## Query fan-out coverage", "",
           "| Type | Query | Status | Evidence | Gap | Method |", "|---|---|---|---|---|---|"]
    for q in queries:
        out.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ")
                                      for c in (q.kind, q.query, q.status, q.evidence, q.gap, q.method)) + " |")
    out += ["", "## Findings", "", "| Severity | Source | Category | Line | Issue | Fix | Basis |", "|---|---|---|---|---|---|---|"]
    for f in sorted(findings, key=lambda f: (SEV[f.severity], f.line or 0)):
        out.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ")
                                      for c in (f.severity, f.source, f.category, str(f.line or ""),
                                                f.issue, f.fix, f.basis)) + " |")
    out += ["", "## Notes", ""] + [f"- {n}" for n in notes]
    return "\n".join(out)


def build_notes(page: Page, mode: str, padded: int) -> List[str]:
    notes = []
    if page.is_html:
        notes.append(f"Structured data: {page.jsonld} JSON-LD block(s) found. Informational only; Google's guide "
                     "says no special markup is required for its generative AI features.")
    notes.append("Not checked on purpose: llms.txt files, special AI markup, content chunking, rewriting for AI, "
                 "and third-party mentions. Google's guide says Search does not need or use the first three, and "
                 "that seeking inauthentic mentions is not effective.")
    notes.append("The fan-out set is used to test whether this page covers related questions. Do not publish one "
                 "page per fan-out query: Google's guide says doing that to manipulate results violates its "
                 "scaled content abuse policy.")
    notes.append("Off-page GEO work (earning mentions, YouTube and Reddit presence, tracking AI visibility with "
                 "tools like Ahrefs Brand Radar) cannot be checked from a single page file.")
    if mode == "static":
        notes.append("Static fan-out queries are templated, and static coverage is lexical, so it misses synonyms. "
                     "Use --mode llm for a semantic judgement.")
    if padded:
        notes.append(f"{padded} Claude-generated queries were invalid and were replaced with templated ones.")
    notes.append("These are heuristics drawn from two sources, not ranking factors or guarantees.")
    return notes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", help="Markdown or HTML file")
    ap.add_argument("--brand", required=True, help="Brand or product name used for branded queries")
    ap.add_argument("--topic", help="Topic phrase for non-branded queries (default: derived from the H1)")
    ap.add_argument("--mode", choices=["static", "llm"], default="static")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--max-age-months", type=int, default=12)
    ap.add_argument("--today", help="Override today's date (YYYY-MM-DD), useful for repeatable runs")
    ap.add_argument("--json", action="store_true", help="Print JSON instead of a Markdown report")
    ap.add_argument("--out", help="Write the report to a file")
    args = ap.parse_args()

    page = load_page(args.page)
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    topic = args.topic or derive_topic(page, args.brand)
    findings = check_rules(page, args.brand, args.max_age_months, today)

    branded, non_branded = static_fanout(args.brand, topic)
    padded, mode = 0, args.mode
    queries: List[QueryResult] = []
    if mode == "llm":
        try:
            branded, non_branded, padded = llm_fanout(page, args.brand, topic, args.model)
            pairs = [("branded", q) for q in branded] + [("non-branded", q) for q in non_branded]
            queries, extra = llm_evaluate(page, pairs, args.model)
            findings += extra
        except Exception as exc:  # keep static results if the API step fails
            print(f"Claude step failed, falling back to static: {exc}", file=sys.stderr)
            mode, queries, branded, non_branded = "static", [], *static_fanout(args.brand, topic)
    if not queries:
        queries = ([static_coverage("branded", q, args.brand, page) for q in branded]
                   + [static_coverage("non-branded", q, args.brand, page) for q in non_branded])

    notes = build_notes(page, mode, padded)
    if not args.topic:
        notes.insert(0, f'Topic was derived from the H1 as "{topic}". Pass --topic with a task or concept '
                        'phrase (for example "create notes with an API") for better non-branded queries.')
    if args.json:
        result = json.dumps({"mode": mode, "topic": topic, "queries": [asdict(q) for q in queries],
                             "findings": [asdict(f) for f in findings], "notes": notes}, indent=2)
    else:
        result = render(args.page, mode, args.model, page, findings, queries, notes)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(result)
    else:
        print(result)
    return 1 if any(f.severity == "error" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
