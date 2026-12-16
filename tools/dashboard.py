"""Story dashboard: a local web page for browsing the series notes and
reviewing pending draft details.

Usage: python tools/dashboard.py [--port 8765] [--root PATH] [--no-browser]

Reads bible/, planning/ and manuscript/book-one/ on every page load, so it
always shows the files as they are. Approving or rejecting a pending detail
edits the Markdown in place and logs the decision in planning/review-log.md.
Nothing is committed: review the diff in git as usual.

A pending detail is any line in bible/ or planning/ that carries a
[draft detail] marker, e.g. **[draft detail]** or **[draft detail: names]**.
  approve: the marker is removed and the line stays.
  reject:  the line is removed and logged with your note, so the manuscript
           can be checked for anything that relied on it.
Uses only the standard library. Listens on 127.0.0.1 only.
"""
import argparse
import datetime
import json
import re
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE / "dashboard.html"
ROOT = HERE.parent  # replaced by --root

REVIEW_DIRS = ("bible", "planning")
LOG_NAME = "planning/review-log.md"
MARKER = re.compile(r"\[draft detail(?:[:,;]\s*([^\]]*))?\]")

# --- reading ----------------------------------------------------------------


def read_text(path):
    return path.read_text(encoding="utf-8")


def rel(path):
    return path.relative_to(ROOT).as_posix()


def headings_above(lines, index):
    """The chain of Markdown headings that a line sits under."""
    chain = {}
    for line in lines[:index]:
        m = re.match(r"(#{1,6})\s+(.*)", line)
        if m:
            level = len(m.group(1))
            chain = {k: v for k, v in chain.items() if k < level}
            chain[level] = m.group(2).strip()
    return [chain[k] for k in sorted(chain)]


def parent_bullet(lines, index):
    """The bullet an indented bullet belongs to, for context."""
    indent = len(lines[index]) - len(lines[index].lstrip())
    if indent == 0:
        return None
    for line in reversed(lines[:index]):
        if not line.strip():
            continue
        if len(line) - len(line.lstrip()) < indent:
            return line.strip() if re.match(r"\s*(?:[-*]|\d+\.)\s", line) else None
    return None


def strip_marker(line):
    """The line with its [draft detail] marker removed, tidily."""
    s = line
    # **Label** **[draft detail]:**  ->  **Label:**
    s = re.sub(r"\*\*([^*]+?)\*\*\s*\*\*\[draft detail[^\]]*\]:\*\*", r"**\1:**", s)
    # **[draft detail]**:  ->  :
    s = re.sub(r"\s*\*\*\[draft detail[^\]]*\]\*\*(?=:)", "", s)
    s = re.sub(r"\s*\*\*\[draft detail[^\]]*\]\*\*", "", s)
    s = re.sub(r"\s*\[draft detail[^\]]*\]", "", s)
    s = re.sub(r"\(\s*,\s*", "(", s)
    s = re.sub(r",\s*\)", ")", s)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"(?<=\S)  +", " ", s)
    return s.rstrip() + ("\n" if line.endswith("\n") else "")


def pending_items():
    items = []
    for d in REVIEW_DIRS:
        for path in sorted((ROOT / d).glob("*.md")):
            if rel(path) == LOG_NAME:
                continue
            lines = read_text(path).splitlines()
            for i, line in enumerate(lines):
                m = MARKER.search(line)
                if not m:
                    continue
                field = re.match(r"\s*[-*]\s+\*\*([^*:]+):\*\*", line)
                items.append({
                    "file": rel(path),
                    "line": i + 1,
                    "text": line,
                    "clean": strip_marker(line).strip(),
                    "reason": (m.group(1) or "").strip(),
                    "section": headings_above(lines, i),
                    "parent": parent_bullet(lines, i),
                    "field": field.group(1).strip().lower() if field else None,
                })
    # Items inside a cast or places entry carry that whole entry, for context.
    entries = {}
    for name in ("book-one-cast.md", "book-one-places.md"):
        for e in parse_sections(ROOT / "planning" / name):
            entries[("planning/" + name, e["name"])] = e
    for it in items:
        e = entries.get((it["file"], it["section"][-1] if it["section"] else None))
        if e:
            it["entity"] = {"name": e["name"], "fields": e["fields"], "description": e["description"],
                            "kind": "place" if "places" in it["file"] else "character"}
    return items


def parse_sections(path):
    """'## Name' sections with '- **Label:** value' bullets and a description."""
    out = []
    if not path.exists():
        return out
    cur = None
    for line in read_text(path).splitlines():
        m = re.match(r"##\s+(.*)", line)
        if m:
            cur = {"name": m.group(1).strip(), "fields": {}, "description": [], "pending": False}
            out.append(cur)
            continue
        if cur is None or line.startswith("# "):
            continue
        if MARKER.search(line):
            cur["pending"] = True
        f = re.match(r"-\s+\*\*([^*:]+):\*\*\s*(.*)", line)
        if f:
            cur["fields"][f.group(1).strip().lower()] = MARKER.sub("", f.group(2)).replace("****", "").strip(" *")
        elif line.strip() and line.strip() != "---":
            cur["description"].append(line.strip())
    for c in out:
        c["description"] = " ".join(c["description"])
    return out


def chapters():
    out = []
    src = ROOT / "manuscript" / "book-one"
    files = sorted(src.glob("ch*.md")) + sorted(src.glob("epilogue.md"))
    for p in files:
        text = read_text(p)
        title = re.search(r"^#\s+(.*)", text, re.M)
        pov = re.search(r"^POV:\s*(.*)", text, re.M)
        body = re.sub(r"^(#.*|POV:.*|---)\s*$", "", text, flags=re.M)
        m = re.match(r"ch(\d+)", p.stem)
        out.append({
            "id": p.stem,
            "num": int(m.group(1)) if m else None,
            "title": (title.group(1) if title else p.stem).split(":", 1)[-1].strip(),
            "heading": title.group(1) if title else p.stem,
            "pov": pov.group(1).strip() if pov else "",
            "words": len(body.split()),
            "scenes": len(re.findall(r"^---\s*$", text, re.M)) + 1,
            "text": text,
        })
    return out


def mentions(terms, chs):
    """Mentions of any search term per chapter."""
    terms = [t.strip() for t in terms.split(",") if t.strip()]
    if not terms:
        return None
    pats = [re.compile(r"(?<![\w'])" + re.escape(t) + r"(?![\w])") for t in terms]
    return [sum(len(p.findall(c["text"])) for p in pats) for c in chs]


def outline():
    path = ROOT / "planning" / "book-one-outline.md"
    acts, beats, act = [], {}, None
    lines = read_text(path).splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        a = re.match(r"##\s+(Act [^:]+):\s*(.*)", line)
        if a:
            act = {"name": a.group(1), "title": a.group(2), "chapters": []}
            acts.append(act)
        b = re.match(r"\*\*(?:(\d+)\.\s*([^:]+):\s*\"([^\"]+)\"|Epilogue:\s*(\w+))\*\*", line)
        if b:
            key = "ch%02d" % int(b.group(1)) if b.group(1) else "epilogue"
            para = []
            i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].startswith("**"):
                para.append(lines[i].strip())
                i += 1
            beats[key] = {"title": b.group(3) or "Epilogue", "beat": " ".join(para)}
            if act is not None:
                act["chapters"].append(key)
            continue
        i += 1
    return {"acts": acts, "beats": beats}


def arcs():
    path = ROOT / "planning" / "book-one.md"
    text = read_text(path)
    m = re.search(r"^## Arcs.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return []
    out = []
    for block in re.split(r"^### ", m.group(1), flags=re.M)[1:]:
        head, _, body = block.partition("\n")
        name, _, sub = head.partition(":")
        stages, cur = [], None
        for line in body.splitlines():
            s = re.match(r"-\s+\*\*([^*]+?):?\*\*:?\s*(.*)", line)
            if s and not line.startswith(" "):
                cur = {"label": s.group(1).rstrip(":"), "text": s.group(2)}
                stages.append(cur)
            elif line.strip() and cur is not None:
                cur["text"] += "\n" + line.strip()
        out.append({"name": name.strip(), "subtitle": sub.strip(), "stages": stages})
    return out


def open_questions():
    path = ROOT / "bible" / "06-open-questions.md"
    out, group = [], ""
    for line in read_text(path).splitlines():
        g = re.match(r"##\s+(.*)", line)
        if g:
            group = g.group(1)
            continue
        q = re.match(r"(\d+)\.\s+(.*)", line)
        if not q:
            continue
        body = q.group(2)
        t = re.match(r"(~~)?\*\*(.+?):?\*\*:?(~~)?:?\s*(.*)", body)
        title = (t.group(2) if t else body).rstrip(":")
        rest = t.group(4) if t else ""
        if body.startswith("~~") or rest.startswith("Resolved"):
            status = "resolved"
        elif re.match(r"(Mostly|Partly) resolved", rest):
            status = "partly"
        else:
            status = "open"
        out.append({"num": int(q.group(1)), "group": group, "title": title, "text": rest, "status": status})
    return out


def documents():
    docs = []
    for d in ("bible", "planning"):
        for p in sorted((ROOT / d).glob("*.md")):
            text = read_text(p)
            t = re.search(r"^#\s+(.*)", text, re.M)
            docs.append({"path": rel(p), "title": t.group(1) if t else p.stem, "text": text})
    return docs


def build_data():
    chs = chapters()
    cast = parse_sections(ROOT / "planning" / "book-one-cast.md")
    places = parse_sections(ROOT / "planning" / "book-one-places.md")
    for entry in cast + places:
        entry["mentions"] = mentions(entry["fields"].get("search", ""), chs)
    log = ROOT / LOG_NAME
    return {
        "root": str(ROOT),
        "chapters": [{k: v for k, v in c.items() if k != "text"} for c in chs],
        "outline": outline(),
        "arcs": arcs(),
        "cast": cast,
        "places": places,
        "questions": open_questions(),
        "pending": pending_items(),
        "log": read_text(log) if log.exists() else "",
        "docs": documents(),
    }


# --- writing ----------------------------------------------------------------

LOCK = threading.Lock()


class Conflict(Exception):
    pass


def decide(req):
    action = req.get("action")
    if action not in ("approve", "reject"):
        raise ValueError("action must be approve or reject")
    path = (ROOT / req["file"]).resolve()
    if path.suffix != ".md" or path.parent not in [(ROOT / d).resolve() for d in REVIEW_DIRS]:
        raise ValueError("file must be a Markdown file in bible/ or planning/")
    note = (req.get("note") or "").strip()
    with LOCK:
        raw = path.read_bytes().decode("utf-8")
        lines = raw.splitlines(keepends=True)
        idx = int(req["line"]) - 1
        if not (0 <= idx < len(lines)) or lines[idx].rstrip("\r\n") != req["text"]:
            raise Conflict("The file changed since the page loaded. Reload and try again.")
        original = lines[idx]
        if not MARKER.search(original):
            raise Conflict("That line no longer has a [draft detail] marker.")
        if action == "approve":
            eol = "\r\n" if original.endswith("\r\n") else ("\n" if original.endswith("\n") else "")
            lines[idx] = strip_marker(original.rstrip("\r\n")) + eol
        else:
            # A rejected bullet takes its indented sub-bullets with it.
            indent = len(original) - len(original.lstrip())
            end = idx + 1
            while end < len(lines) and lines[end].strip() and len(lines[end]) - len(lines[end].lstrip()) > indent:
                end += 1
            removed = len(lines[idx + 1:end])
            del lines[idx:end]
            if removed:
                note = (note + " " if note else "") + f"(Its {removed} sub-bullet{'s' if removed > 1 else ''} went with it.)"
        path.write_bytes("".join(lines).encode("utf-8"))
        log_decision(action, rel(path), strip_marker(original.rstrip("\r\n")).strip(), note)


def log_decision(action, file, text, note):
    log = ROOT / LOG_NAME
    today = datetime.date.today().isoformat()
    if log.exists():
        body = read_text(log)
    else:
        body = ("# Review Log\n\nDecisions made in the story dashboard (`tools/dashboard.py`), newest last.\n"
                "Rejected lines were removed from their file; check the manuscript for anything that relied on them,\n"
                "then mark the entry done by changing `[ ]` to `[x]`.\n")
    if f"\n## {today}\n" not in body:
        body = body.rstrip("\n") + f"\n\n## {today}\n\n"
    text = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", text).strip()
    if action == "approve":
        entry = f"- **Approved** in `{file}`: {text}"
    else:
        entry = f"- [ ] **Rejected** in `{file}`: {text}"
    if note:
        entry += f"\n  - Note: {note}"
    body = body.rstrip("\n") + ("\n\n" if body.rstrip("\n").endswith(f"## {today}") else "\n") + entry + "\n"
    log.write_text(body, encoding="utf-8")


# --- server -----------------------------------------------------------------


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif path == "/api/data":
            try:
                self.send(200, json.dumps(build_data()))
            except Exception as e:  # show parse problems in the page
                self.send(500, json.dumps({"error": f"{type(e).__name__}: {e}"}))
        else:
            self.send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path != "/api/decide":
            return self.send(404, json.dumps({"error": "not found"}))
        # Only this page may write: refuse cross-site posts.
        origin = self.headers.get("Origin", "")
        host = self.headers.get("Host", "")
        if origin not in (f"http://{host}",) or self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.send(403, json.dumps({"error": "forbidden"}))
        try:
            n = int(self.headers.get("Content-Length", "0"))
            decide(json.loads(self.rfile.read(n)))
            self.send(200, json.dumps({"ok": True}))
        except Conflict as e:
            self.send(409, json.dumps({"error": str(e)}))
        except (ValueError, KeyError) as e:
            self.send(400, json.dumps({"error": str(e)}))


def main():
    global ROOT
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--root", type=Path, default=ROOT, help="story folder (default: this repo)")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    ROOT = args.root.resolve()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Story dashboard on {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
        sys.exit(0)


if __name__ == "__main__":
    main()
