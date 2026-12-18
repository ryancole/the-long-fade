"""Build exports/the-long-fade-book-one-draft.m4b from manuscript/book-one/*.md
using Azure AI Speech neural voices, with one chapter marker per chapter.

Setup: an Azure AI Speech (or AI Services) resource. Put its key and region
in a .env file at the project root (gitignored; copy .env.example), or in
environment variables, which take precedence. Never put them in this file.
    AZURE_SPEECH_KEY      the resource's key
    AZURE_SPEECH_REGION   e.g. eastus
    AZURE_SPEECH_VOICE    optional default voice (see --list-voices)

Usage:
    python tools/build_audiobook.py --dry-run          # count chunks and characters, no Azure calls
    python tools/build_audiobook.py --list-voices      # English voices on your resource
    python tools/build_audiobook.py --sample           # short sample MP3 of the current voice
    python tools/build_audiobook.py                    # full book -> .m4b
    python tools/build_audiobook.py --voice NAME --cover cover.jpg --author "Name"
    python tools/build_audiobook.py --set-cover        # add the cover to the existing .m4b, no Azure calls

Synthesized audio is cached in exports/audiobook-cache/ by content hash, so a
rerun after an interruption or a small manuscript edit only pays for what changed.
Needs ffmpeg and ffprobe on PATH.
"""
import argparse
import concurrent.futures
import hashlib
import http.client
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_epub import ROOT, SRC, TITLE  # noqa: E402

OUT = ROOT / "exports" / "the-long-fade-book-one-draft.m4b"
CACHE = ROOT / "exports" / "audiobook-cache"
COVER = ROOT / "exports" / "cover-audiobook.jpg"  # made by tools/build_cover.py
DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
AUDIO_FORMAT = "audio-24khz-96kbitrate-mono-mp3"
MAX_CHARS = 4000          # text per request; keeps each request well under Azure's 10-minute audio cap
SCENE_BREAK_MS = 2000
CHAPTER_TITLE_PAUSE_MS = 1500
CHAPTER_END_PAUSE_MS = 2500
WORKERS = 3


def load_dotenv(path=ROOT / ".env"):
    """Read KEY=VALUE lines from .env into os.environ, without overriding variables already set."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if value:  # a blank line like "AZURE_SPEECH_VOICE=" means "use the default"
            os.environ.setdefault(key, value)


load_dotenv()


# ---------- manuscript -> chunks of SSML ----------

def clean(text):
    """Markdown inline markup -> plain text to speak."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", text)
    text = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"\1", text)
    return text.strip()


def parse_chapter(md):
    """Return (title, items) where items are ('p', text) or ('break', ms)."""
    title, items = None, []
    for block in re.split(r"\n\s*\n", md.replace("\r\n", "\n").strip()):
        block = " ".join(line.strip() for line in block.split("\n"))
        if block.startswith("# ") and title is None:
            title = block[2:].strip()
        elif block.startswith("POV:"):
            continue  # a printed header, not narration
        elif re.fullmatch(r"-{3,}|\*\s*\*\s*\*", block):
            items.append(("break", SCENE_BREAK_MS))
        elif block:
            items.append(("p", clean(block)))
    return title, items


def spoken_title(title):
    # "Chapter 1: The Field" -> "Chapter 1. The Field."
    return title.replace(":", ".").rstrip(".") + "."


def chunk_chapter(title, items):
    """Group a chapter into lists of SSML fragments, each under MAX_CHARS of text."""
    chunks, cur, size = [], [], 0
    frags = [(f"<p>{escape(spoken_title(title))}</p><break time=\"{CHAPTER_TITLE_PAUSE_MS}ms\"/>",
              len(title))]
    for kind, val in items:
        if kind == "break":
            frags.append((f'<break time="{val}ms"/>', 0))
        else:
            frags.append((f"<p>{escape(val)}</p>", len(val)))
    frags.append((f'<break time="{CHAPTER_END_PAUSE_MS}ms"/>', 0))
    for frag, n in frags:
        if cur and size + n > MAX_CHARS:
            chunks.append(cur)
            cur, size = [], 0
        cur.append(frag)
        size += n
    if cur:
        chunks.append(cur)
    return chunks


def ssml(frags, voice):
    lang = "-".join(voice.split("-")[:2])
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
            f'xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="{lang}">'
            f'<voice name="{escape(voice)}">{"".join(frags)}</voice></speak>')


def load_book():
    files = sorted(SRC.glob("ch*.md")) + [f for f in [SRC / "epilogue.md"] if f.exists()]  # no epilogue until it's drafted
    return [parse_chapter(f.read_text(encoding="utf-8")) for f in files]


# ---------- Azure ----------

def azure_config():
    key = os.environ.get("AZURE_SPEECH_KEY")
    region = os.environ.get("AZURE_SPEECH_REGION")
    if not key or not region:
        sys.exit("Set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in .env (copy .env.example) "
                 "or as environment variables.")
    return key, region


def request(url, key, data=None, headers=None, tries=6):
    headers = {"Ocp-Apim-Subscription-Key": key, "User-Agent": "audiobook-builder", **(headers or {})}
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                time.sleep(min(60, 2 ** attempt * 3))
                continue
            body = e.read().decode("utf-8", "replace")[:500]
            sys.exit(f"Azure returned HTTP {e.code}: {body or e.reason}")
        except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
            # dropped connections, resets mid-download and timeouts: retry with backoff
            if attempt < tries - 1:
                time.sleep(min(60, 2 ** attempt * 3))
                continue
            sys.exit(f"Could not reach Azure: {getattr(e, 'reason', e)}")


def synthesize(doc, key, region):
    """SSML -> cached MP3 path. Only calls Azure when the cache has no copy."""
    path = CACHE / (hashlib.sha256((AUDIO_FORMAT + doc).encode("utf-8")).hexdigest() + ".mp3")
    if path.exists() and path.stat().st_size > 0:
        return path, False
    audio = request(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", key,
                    data=doc.encode("utf-8"),
                    headers={"Content-Type": "application/ssml+xml", "X-Microsoft-OutputFormat": AUDIO_FORMAT})
    tmp = path.with_suffix(".part")
    tmp.write_bytes(audio)
    tmp.replace(path)
    return path, True


def list_voices(locale_prefix):
    key, region = azure_config()
    voices = json.loads(request(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/voices/list", key))
    for v in sorted(voices, key=lambda v: v["ShortName"]):
        if v["Locale"].lower().startswith(locale_prefix.lower()):
            print(f'{v["ShortName"]:45} {v["Gender"]:7} {v.get("VoiceType", "")}')


# ---------- audio assembly ----------

def duration_ms(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
    return round(float(out.stdout.strip()) * 1000)


def ffmeta(text):
    return re.sub(r"([=;#\\\n])", r"\\\1", text)


def assemble(chapter_files, titles, out, cover=None, author=None):
    """Concatenate chunk MP3s into one AAC .m4b with chapter markers."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        listing, meta, t = [], [";FFMETADATA1", f"title={ffmeta(TITLE)}", f"album={ffmeta(TITLE)}",
                                "genre=Audiobook"], 0
        if author:
            meta += [f"artist={ffmeta(author)}", f"album_artist={ffmeta(author)}"]
        for title, files in zip(titles, chapter_files):
            start = t
            for f in files:
                listing.append("file '" + str(f).replace("\\", "/").replace("'", "'\\''") + "'")
                t += duration_ms(f)
            meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={start}", f"END={t}", f"title={ffmeta(title)}"]
        (tmp / "list.txt").write_text("\n".join(listing) + "\n", encoding="utf-8")
        (tmp / "meta.txt").write_text("\n".join(meta) + "\n", encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
               "-i", str(tmp / "meta.txt")]
        if cover:
            cmd += ["-i", str(cover)]
        cmd += ["-map", "0:a"]
        if cover:
            cmd += ["-map", "2:v", "-c:v", "copy", "-disposition:v:0", "attached_pic"]
        cmd += ["-map_metadata", "1", "-map_chapters", "1", "-c:a", "aac", "-b:a", "64k", "-ac", "1",
                "-movflags", "+faststart", str(out)]
        out.parent.mkdir(exist_ok=True)
        subprocess.run(cmd, check=True)
    return t


def set_cover(m4b, cover):
    if not m4b.exists():
        sys.exit(f"No audiobook at {m4b}; build it first.")
    if not cover or not cover.exists():
        sys.exit("No cover image; run tools/build_cover.py or pass --cover.")
    tmp = m4b.with_suffix(".tmp.m4b")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(m4b), "-i", str(cover),
                    "-map", "0:a", "-map", "1:v", "-map_metadata", "0", "-map_chapters", "0",
                    "-c", "copy", "-disposition:v:0", "attached_pic", "-movflags", "+faststart", str(tmp)],
                   check=True)
    tmp.replace(m4b)
    print(f"Set cover of {m4b} to {cover}")


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--voice", default=os.environ.get("AZURE_SPEECH_VOICE", DEFAULT_VOICE))
    ap.add_argument("--dry-run", action="store_true", help="count chunks and characters; no Azure calls")
    ap.add_argument("--list-voices", nargs="?", const="en-", metavar="LOCALE", help="list voices (default: en-)")
    ap.add_argument("--sample", action="store_true", help="synthesize a short sample of the current voice")
    ap.add_argument("--sample-chapter", type=int, default=1, help="chapter to sample (25 = epilogue)")
    ap.add_argument("--sample-start", help="start the sample at the paragraph containing this text")
    ap.add_argument("--sample-paras", type=int, default=4, help="paragraphs in the sample")
    ap.add_argument("--cover", type=Path, default=COVER if COVER.exists() else None,
                    help="JPEG or PNG cover image (default: exports/cover-audiobook.jpg if present)")
    ap.add_argument("--author", help="author name for the audiobook metadata")
    ap.add_argument("--set-cover", action="store_true",
                    help="replace the cover art in the existing .m4b without rebuilding the audio")
    args = ap.parse_args()

    if args.set_cover:
        return set_cover(OUT, args.cover)

    if args.list_voices:
        return list_voices(args.list_voices)

    book = load_book()
    plan = [(title, [ssml(c, args.voice) for c in chunk_chapter(title, items)]) for title, items in book]
    chars = sum(len(t) + sum(len(v) for k, v in items if k == "p") for t, items in book)
    n_chunks = sum(len(docs) for _, docs in plan)

    if args.dry_run:
        print(f"{len(plan)} chapters, {n_chunks} requests, {chars:,} characters of text, voice {args.voice}")
        return

    key, region = azure_config()
    CACHE.mkdir(parents=True, exist_ok=True)

    if args.sample:
        title, items = book[args.sample_chapter - 1]
        start = 0
        if args.sample_start:
            hits = [i for i, (k, v) in enumerate(items) if k == "p" and args.sample_start in v]
            if not hits:
                sys.exit(f"No paragraph in chapter {args.sample_chapter} contains {args.sample_start!r}")
            start = hits[0]
        picked, paras = [], 0
        for item in items[start:]:
            if paras == args.sample_paras:
                break
            picked.append(item)
            paras += item[0] == "p"
        docs = [ssml(c, args.voice) for c in chunk_chapter(title, picked)]
        parts = [synthesize(d, key, region)[0] for d in docs]
        safe = re.sub(r"[^\w.-]+", "_", args.voice)  # HD voice names contain ':', not allowed on Windows
        suffix = "" if args.sample_chapter == 1 and not args.sample_start else f"-ch{args.sample_chapter:02d}"
        sample = ROOT / "exports" / f"voice-sample-{safe}{suffix}.mp3"
        sample.write_bytes(b"".join(p.read_bytes() for p in parts))  # MP3 frames concatenate cleanly
        print(f"Wrote {sample}")
        return

    print(f"{n_chunks} requests, {chars:,} characters, voice {args.voice}")
    jobs = [(ci, k, doc) for ci, (_, docs) in enumerate(plan) for k, doc in enumerate(docs)]
    results = [[None] * len(docs) for _, docs in plan]
    done = new = 0
    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        futures = {pool.submit(synthesize, doc, key, region): (ci, k) for ci, k, doc in jobs}
        for fut in concurrent.futures.as_completed(futures):
            ci, k = futures[fut]
            results[ci][k], fresh = fut.result()
            done += 1
            new += fresh
            print(f"\r  {done}/{n_chunks} chunks ({new} newly synthesized)", end="", flush=True)
    print()

    total = assemble(results, [t for t, _ in plan], OUT, args.cover, args.author)
    h, m = divmod(total // 60000, 60)
    print(f"Wrote {OUT} ({len(plan)} chapters, {h}h {m:02d}m)")


if __name__ == "__main__":
    main()
