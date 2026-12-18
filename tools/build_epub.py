"""Build exports/the-long-fade-book-one-draft.epub from manuscript/book-one/*.md.

Usage: python tools/build_epub.py
Handles the manuscript's Markdown subset: '# ' heading, 'POV:' line,
'---' scene breaks, *italic* / _italic_, and paragraphs.
"""
import datetime
import html
import re
import uuid
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "manuscript" / "book-one"
OUT = ROOT / "exports" / "the-long-fade-book-one-draft.epub"
COVER = ROOT / "exports" / "cover-ebook.jpg"  # made by tools/build_cover.py; skipped if missing
TITLE = "The Long Fade: Book One (Draft)"
# Stable id so readers treat a rebuild as the same book.
BOOK_ID = "urn:uuid:18be3774-0521-4880-98c1-dc343fca702a"

CSS = """body{font-family:serif;line-height:1.5;margin:0 5%}
h1{font-size:1.4em;text-align:center;margin:2em 0 0.3em}
p{text-indent:1.5em;margin:0}
p.pov{text-indent:0;text-align:center;font-style:italic;margin-bottom:2em}
p.break{text-indent:0;text-align:center;margin:1em 0}
.title{text-align:center;margin-top:30%}
body.cover{margin:0;padding:0;text-align:center}
body.cover img{height:100%;max-width:100%}
"""

HEAD = ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en">\n')


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"<em>\1</em>", text)
    return text


def chapter(md):
    title, pov, body = None, None, []
    for block in re.split(r"\n\s*\n", md.replace("\r\n", "\n").strip()):
        block = " ".join(line.strip() for line in block.split("\n"))
        if block.startswith("# ") and title is None:
            title = block[2:].strip()
        elif block.startswith("POV:") and pov is None:
            pov = block[4:].strip()
        elif re.fullmatch(r"-{3,}|\*\s*\*\s*\*", block):
            body.append('<p class="break">* * *</p>')
        else:
            body.append(f"<p>{inline(block)}</p>")
    t = html.escape(title)
    parts = [HEAD, f'<head><title>{t}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>\n',
             '<body><section epub:type="chapter">\n', f"<h1>{t}</h1>\n"]
    if pov:
        parts.append(f'<p class="pov">{html.escape(pov)}</p>\n')
    parts.append("\n".join(body))
    parts.append("\n</section></body></html>")
    return title, "".join(parts)


def main():
    files = sorted(SRC.glob("ch*.md")) + [f for f in [SRC / "epilogue.md"] if f.exists()]  # no epilogue until it's drafted
    chapters = [chapter(f.read_text(encoding="utf-8")) for f in files]
    ids = [f"c{i:02d}" for i in range(1, len(chapters) + 1)]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    month = datetime.date.today().strftime("%B %Y")

    cover = COVER.exists()
    opf = ['<?xml version="1.0" encoding="utf-8"?>\n'
           '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">\n'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
           f'<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>\n'
           f"<dc:title>{html.escape(TITLE)}</dc:title>\n<dc:language>en</dc:language>\n"
           f'<meta property="dcterms:modified">{now}</meta>\n'
           + ('<meta name="cover" content="cover-image"/>\n' if cover else "")  # EPUB 2 readers, Kindle
           + '</metadata>\n<manifest>\n'
           '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>\n'
           '<item id="css" href="style.css" media-type="text/css"/>\n'
           '<item id="title" href="title.xhtml" media-type="application/xhtml+xml"/>\n']
    if cover:
        opf += ['<item id="cover-image" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>\n',
                '<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>\n']
    opf += [f'<item id="{c}" href="{c}.xhtml" media-type="application/xhtml+xml"/>\n' for c in ids]
    opf.append('</manifest>\n<spine>\n'
               + ('<itemref idref="cover" linear="yes"/>\n' if cover else "")
               + '<itemref idref="title"/>\n<itemref idref="nav"/>\n')
    opf += [f'<itemref idref="{c}"/>\n' for c in ids]
    opf.append("</spine>\n</package>\n")

    nav = (HEAD + "<head><title>Contents</title></head>\n"
           '<body><nav epub:type="toc" id="toc"><h1>Contents</h1><ol>\n'
           + "".join(f'<li><a href="{c}.xhtml">{html.escape(t)}</a></li>\n' for c, (t, _) in zip(ids, chapters))
           + "</ol></nav></body></html>")
    title_page = ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
                  '<html xmlns="http://www.w3.org/1999/xhtml" lang="en"><head><title>Title</title>'
                  '<link rel="stylesheet" type="text/css" href="style.css"/></head>\n'
                  '<body><div class="title"><h1>The Long Fade</h1><p class="pov">Book One</p>'
                  f'<p class="pov">Draft, {month}</p></div></body></html>')
    container = ('<?xml version="1.0" encoding="utf-8"?>\n'
                 '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
                 '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>\n'
                 "</container>")

    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        d = zipfile.ZIP_DEFLATED
        z.writestr("META-INF/container.xml", container, compress_type=d)
        z.writestr("OEBPS/content.opf", "".join(opf), compress_type=d)
        z.writestr("OEBPS/nav.xhtml", nav, compress_type=d)
        z.writestr("OEBPS/style.css", CSS, compress_type=d)
        z.writestr("OEBPS/title.xhtml", title_page, compress_type=d)
        if cover:
            z.write(COVER, "OEBPS/cover.jpg", compress_type=zipfile.ZIP_STORED)
            z.writestr("OEBPS/cover.xhtml", HEAD + '<head><title>Cover</title>'
                       '<link rel="stylesheet" type="text/css" href="style.css"/></head>\n'
                       '<body class="cover"><section epub:type="cover">'
                       '<img src="cover.jpg" alt="The Long Fade: Book One"/></section></body></html>',
                       compress_type=d)
        for c, (_, doc) in zip(ids, chapters):
            z.writestr(f"OEBPS/{c}.xhtml", doc, compress_type=d)
    print(f"Wrote {OUT} ({len(chapters)} chapters{', with cover' if cover else ', no cover'})")


if __name__ == "__main__":
    main()
