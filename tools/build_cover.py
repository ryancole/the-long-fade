"""Render the Book One cover art into exports/.

Usage: python tools/build_cover.py
Writes exports/cover-ebook.jpg (1600x2560, for the EPUB) and
exports/cover-audiobook.jpg (3000x3000, for the .m4b). The art is an SVG built
here and rendered with headless Microsoft Edge (or Chrome); ffmpeg makes the JPEGs.

The image: a storm-torn field at dusk, the engraved black box half out of the
earth, and Mars, small and red, in a break in the clouds.
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORTS = ROOT / "exports"
EBOOK = EXPORTS / "cover-ebook.jpg"
AUDIO = EXPORTS / "cover-audiobook.jpg"

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge", "chrome", "google-chrome", "chromium",
]

# Scene coordinates: 1600 wide, 2560 tall. Horizon at y=1480.
HORIZON = 1480


def engravings():
    """The slab's face, in a 1000x1000 box: an orbit diagram and rows of glyphs."""
    rnd = random.Random(7)
    out = ['<rect x="40" y="40" width="920" height="920" fill="none" stroke-width="5"/>',
           '<rect x="62" y="62" width="876" height="876" fill="none" stroke-width="2"/>']
    # Sun, Earth's orbit, Mars's orbit; the path runs from Mars inward to Earth.
    cx, cy = 500, 255
    out += [f'<circle cx="{cx}" cy="{cy}" r="16" fill="currentColor" stroke="none"/>',
            f'<circle cx="{cx}" cy="{cy}" r="95" fill="none" stroke-width="3"/>',
            f'<circle cx="{cx}" cy="{cy}" r="160" fill="none" stroke-width="3" stroke-dasharray="10 8"/>',
            f'<circle cx="{cx - 156}" cy="{cy - 36}" r="13" fill="currentColor" stroke="none"/>',
            f'<circle cx="{cx + 70}" cy="{cy + 65}" r="11" fill="none" stroke-width="4"/>',
            f'<path d="M{cx - 140} {cy - 20} Q {cx - 30} {cy + 150} {cx + 58} {cy + 70}" '
            'fill="none" stroke-width="3"/>',
            f'<path d="M{cx + 40} {cy + 62} L {cx + 60} {cy + 69} L {cx + 50} {cy + 88}" '
            'fill="none" stroke-width="3"/>']
    # Rows of invented glyphs: short strokes, ticks, and small arcs.
    y = 470
    while y < 900:
        x = 100
        while x < 880:
            w = rnd.choice([18, 22, 26])
            kind = rnd.random()
            if kind < 0.35:
                out.append(f'<path d="M{x} {y} v28 M{x} {y + 14} h{w}" fill="none" stroke-width="3"/>')
            elif kind < 0.6:
                out.append(f'<path d="M{x} {y + 28} L{x + w / 2} {y} L{x + w} {y + 28}" fill="none" stroke-width="3"/>')
            elif kind < 0.8:
                out.append(f'<path d="M{x} {y + 6} A{w / 2} 12 0 0 0 {x + w} {y + 6} M{x + w / 2} {y + 18} v10" '
                           'fill="none" stroke-width="3"/>')
            else:
                out.append(f'<circle cx="{x + w / 2}" cy="{y + 14}" r="7" fill="none" stroke-width="3"/>')
            x += w + rnd.choice([10, 14, 14, 30])
        y += 56
    return "\n".join(out)


def furrows():
    vx, vy = 800, HORIZON - 4
    lines = []
    for i in range(-22, 23):
        bx = 800 + i * 210 + (i * 37 % 23)
        lines.append(f'<line x1="{vx}" y1="{vy}" x2="{bx}" y2="2600"/>')
    return "\n".join(lines)


def scene(mars_x, mars_y):
    # The slab's face is the 1000x1000 engraving box mapped onto a parallelogram.
    face = "matrix(0.38 -0.06 0.03 0.39 620 1850)"
    return f'''
<defs>
  <linearGradient id="skyg" x1="0" y1="0" x2="0" y2="{HORIZON}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#05070c"/>
    <stop offset="0.45" stop-color="#121826"/>
    <stop offset="0.78" stop-color="#3a3438"/>
    <stop offset="0.93" stop-color="#7d5a40"/>
    <stop offset="1" stop-color="#b8834f"/>
  </linearGradient>
  <linearGradient id="ground" x1="0" y1="{HORIZON}" x2="0" y2="2560" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#2b241f"/>
    <stop offset="0.25" stop-color="#17130f"/>
    <stop offset="1" stop-color="#070605"/>
  </linearGradient>
  <radialGradient id="glow" cx="800" cy="{HORIZON}" r="900" gradientUnits="userSpaceOnUse"
                  gradientTransform="translate(0 {HORIZON}) scale(1 0.35) translate(0 -{HORIZON})">
    <stop offset="0" stop-color="#e0a060" stop-opacity="0.55"/>
    <stop offset="0.5" stop-color="#a0603a" stop-opacity="0.18"/>
    <stop offset="1" stop-color="#a0603a" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="mars" cx="0.38" cy="0.35" r="0.7">
    <stop offset="0" stop-color="#f08a55"/>
    <stop offset="0.55" stop-color="#b8461f"/>
    <stop offset="1" stop-color="#4a160a"/>
  </radialGradient>
  <radialGradient id="marsglow">
    <stop offset="0" stop-color="#e2683a" stop-opacity="0.45"/>
    <stop offset="1" stop-color="#e2683a" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="hole" cx="{mars_x}" cy="{mars_y}" r="330" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#000"/>
    <stop offset="0.45" stop-color="#000"/>
    <stop offset="1" stop-color="#fff"/>
  </radialGradient>
  <linearGradient id="cloudfade" x1="0" y1="0" x2="0" y2="{HORIZON}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#fff"/>
    <stop offset="0.7" stop-color="#fff" stop-opacity="0.85"/>
    <stop offset="1" stop-color="#fff" stop-opacity="0.15"/>
  </linearGradient>
  <mask id="cloudmask">
    <rect width="1600" height="{HORIZON}" fill="url(#cloudfade)"/>
    <rect width="1600" height="{HORIZON}" fill="url(#hole)" style="mix-blend-mode:multiply"/>
  </mask>
  <filter id="clouds" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.0011 0.0042" numOctaves="6" seed="11"/>
    <feColorMatrix type="matrix" values="0 0 0 0 0.05  0 0 0 0 0.06  0 0 0 0 0.09  2.6 0 0 0 -0.95"/>
  </filter>
  <filter id="cloudlit" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.0016 0.006" numOctaves="5" seed="4"/>
    <feColorMatrix type="matrix" values="0 0 0 0 0.55  0 0 0 0 0.38  0 0 0 0 0.27  2.4 0 0 0 -1.25"/>
  </filter>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3" stitchTiles="stitch"/>
    <feColorMatrix type="saturate" values="0"/>
  </filter>
  <filter id="mud" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves="4" seed="9"/>
    <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.6 0.95"/>
  </filter>
  <filter id="engrave" x="-10%" y="-10%" width="120%" height="120%">
    <feGaussianBlur stdDeviation="5" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="puddle" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="3 1.5"/></filter>
  <filter id="soft"><feGaussianBlur stdDeviation="6"/></filter>
  <linearGradient id="slabface" x1="620" y1="1800" x2="1040" y2="2240" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#2a2a2e"/>
    <stop offset="0.5" stop-color="#141418"/>
    <stop offset="1" stop-color="#08080a"/>
  </linearGradient>
  <linearGradient id="slabtop" x1="0" y1="1790" x2="0" y2="1872" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#9c7a5a"/>
    <stop offset="1" stop-color="#3a3028"/>
  </linearGradient>
  <clipPath id="fieldclip"><rect y="{HORIZON}" width="1600" height="1100"/></clipPath>
  <linearGradient id="furrowfade" x1="0" y1="{HORIZON}" x2="0" y2="2560" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/>
    <stop offset="0.3" stop-color="#fff" stop-opacity="0.6"/>
    <stop offset="1" stop-color="#fff" stop-opacity="1"/>
  </linearGradient>
  <mask id="furrowmask"><rect y="{HORIZON}" width="1600" height="1100" fill="url(#furrowfade)"/></mask>
  <linearGradient id="horizonhaze" x1="0" y1="{HORIZON}" x2="0" y2="{HORIZON + 260}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#b8834f" stop-opacity="0.16"/>
    <stop offset="1" stop-color="#b8834f" stop-opacity="0"/>
  </linearGradient>
  <filter id="ragged" x="-10%" y="-10%" width="120%" height="120%">
    <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="3" seed="5" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="26" xChannelSelector="R" yChannelSelector="G" result="d"/>
    <feGaussianBlur in="d" stdDeviation="2.5"/>
  </filter>
  <filter id="raggedsoft" x="-20%" y="-20%" width="140%" height="140%">
    <feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="3" seed="8" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="70" xChannelSelector="R" yChannelSelector="G" result="d"/>
    <feGaussianBlur in="d" stdDeviation="14"/>
  </filter>
</defs>

<!-- sky -->
<rect width="1600" height="{HORIZON}" fill="url(#skyg)"/>
<circle cx="{mars_x}" cy="{mars_y}" r="150" fill="url(#marsglow)"/>
<circle cx="{mars_x}" cy="{mars_y}" r="30" fill="url(#mars)"/>
<g mask="url(#cloudmask)">
  <rect width="1600" height="{HORIZON}" filter="url(#cloudlit)" opacity="0.55"/>
  <rect width="1600" height="{HORIZON}" filter="url(#clouds)"/>
</g>
<rect y="{HORIZON - 500}" width="1600" height="1000" fill="url(#glow)"/>

<!-- far ridge -->
<path d="M0 {HORIZON - 30} L120 {HORIZON - 48} L260 {HORIZON - 36} L400 {HORIZON - 62} L520 {HORIZON - 40}
         L700 {HORIZON - 22} L860 {HORIZON - 30} L1020 {HORIZON - 56} L1160 {HORIZON - 44} L1320 {HORIZON - 70}
         L1460 {HORIZON - 46} L1600 {HORIZON - 54} L1600 {HORIZON} L0 {HORIZON} Z" fill="#141216"/>

<!-- field -->
<rect y="{HORIZON}" width="1600" height="1100" fill="url(#ground)"/>
<g clip-path="url(#fieldclip)" mask="url(#furrowmask)">
  <g stroke="#000" stroke-opacity="0.45" stroke-width="9">{furrows()}</g>
  <g stroke="#c48a58" stroke-opacity="0.07" stroke-width="2" transform="translate(8 0)">{furrows()}</g>
</g>
<rect y="{HORIZON}" width="1600" height="1100" filter="url(#mud)" opacity="0.45"/>
<rect y="{HORIZON}" width="1600" height="260" fill="url(#horizonhaze)"/>

<!-- standing water in the furrows, catching the sky -->
<g fill="#c89262" opacity="0.18" filter="url(#puddle)">
  <path d="M220 2010 q90 -14 190 -6 q-80 14 -190 6 Z"/>
  <path d="M1180 1950 q120 -12 230 0 q-110 12 -230 0 Z"/>
  <path d="M1290 2330 q140 -16 260 -2 q-130 16 -260 2 Z"/>
  <path d="M90 2290 q110 -10 220 2 q-100 10 -220 -2 Z"/>
  <path d="M560 1640 q60 -6 120 0 q-60 6 -120 0 Z"/>
  <path d="M960 1600 q70 -6 140 0 q-70 6 -140 0 Z"/>
</g>

<!-- the tear in the field -->
<path d="M380 1960 L500 1780 L700 1700 L990 1670 L1160 1720 L1270 1840 L1280 2000 L1210 2200 L1040 2360
         L800 2400 L560 2360 L430 2230 Z" fill="#000" opacity="0.55" filter="url(#raggedsoft)"/>
<g filter="url(#ragged)">
<path d="M430 1930 L520 1800 L600 1770 L700 1740 L860 1720 L990 1700 L1110 1740 L1200 1820 L1230 1950
         L1180 2120 L1120 2260 L980 2330 L820 2350 L640 2330 L520 2270 L460 2160 Z" fill="#0b0908"/>
<path d="M430 1930 L520 1800 L600 1770 L700 1740 L860 1720 L990 1700 L1110 1740 L1200 1820"
      fill="none" stroke="#a7784f" stroke-opacity="0.4" stroke-width="5"/>
</g>
<path d="M480 2000 L560 1880 L700 1820 L900 1790 L1080 1800 L1160 1900 L1150 2080 L1060 2240 L860 2290
         L660 2270 L530 2190 Z" fill="#050404" opacity="0.8" filter="url(#soft)"/>

<!-- the black box -->
<polygon points="620,1850 1000,1790 1050,1810 670,1872" fill="url(#slabtop)"/>
<polygon points="1000,1790 1050,1810 1082,2196 1030,2180" fill="#0c0c0e"/>
<polygon points="620,1850 1000,1790 1030,2180 650,2240" fill="url(#slabface)"/>
<polygon points="620,1850 1000,1790 1030,2180 650,2240" fill="none" stroke="#6b5a4a" stroke-opacity="0.5" stroke-width="2"/>
<g transform="{face}" color="#d9a66b" stroke="#d9a66b" stroke-linecap="round" opacity="0.62" filter="url(#engrave)">
{engravings()}
</g>
<!-- mud and water over the slab's buried lower edge -->
<g filter="url(#ragged)">
<path d="M600 2160 Q700 2130 800 2150 Q900 2110 1000 2120 Q1060 2110 1110 2140 L1140 2260 Q1000 2320 840 2320
         Q700 2310 600 2270 Z" fill="#0a0807"/>
<path d="M612 2168 Q700 2140 800 2158 Q900 2120 1000 2128 Q1060 2120 1108 2148"
      fill="none" stroke="#b07f52" stroke-opacity="0.35" stroke-width="3"/>
</g>
<path d="M700 2205 q110 -10 230 -2 q-110 10 -230 2 Z" fill="#c89262" opacity="0.25"/>

<!-- grain over everything -->
<rect width="1600" height="2560" filter="url(#grain)" opacity="0.07" style="mix-blend-mode:overlay"/>
'''


TITLE_FONT = "'Bahnschrift', 'DIN Alternate', 'Segoe UI', sans-serif"
SUB_FONT = "'Constantia', 'Georgia', serif"


def text_block(cx, y, size):
    return f'''
<g text-anchor="middle">
  <text x="{cx}" y="{y}" font-family="{TITLE_FONT}" font-weight="300" font-size="{size}"
        letter-spacing="{size * 0.18}" fill="#ece3d4">THE LONG FADE</text>
  <line x1="{cx - size * 1.4}" y1="{y + size * 0.55}" x2="{cx + size * 1.4}" y2="{y + size * 0.55}"
        stroke="#c0643c" stroke-width="{max(2, size / 60)}"/>
  <text x="{cx}" y="{y + size * 1.25}" font-family="{SUB_FONT}" font-size="{size * 0.36}"
        letter-spacing="{size * 0.16}" fill="#c9b9a3">BOOK ONE</text>
</g>'''


def page(view_box, body, w, h):
    return f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:#000;overflow:hidden}}
svg{{display:block;width:{w}px;height:{h}px}}
</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_box}" preserveAspectRatio="xMidYMid slice">
{body}
</svg></body></html>'''


def ebook_html():
    # Title in a whitespace-like band; drop the letter-spacing on the last letter by
    # nudging the center right by half the tracking.
    body = scene(800, 470) + text_block(800 + 130 * 0.09, 900, 130)
    return page("0 0 1600 2560", body, 1600, 2560)


def audio_html():
    # Square crop from y=760: sky above, the slab near the bottom.
    body = scene(800, 900) + text_block(800 + 118 * 0.09, 1140, 118)
    return page("0 760 1600 1600", body, 1500, 1500)


def find_browser():
    for b in BROWSERS:
        if os.path.isabs(b) and os.path.exists(b):
            return b
        found = shutil.which(b)
        if found:
            return found
    sys.exit("Needs Microsoft Edge or Chrome to render the cover.")


def render(html, out, w, h, scale, browser, tmp):
    src = tmp / (out.stem + ".html")
    png = tmp / (out.stem + ".png")
    src.write_text(html, encoding="utf-8")
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                    f"--user-data-dir={tmp / 'profile'}", f"--force-device-scale-factor={scale}",
                    f"--window-size={w},{h}", "--virtual-time-budget=5000",
                    f"--screenshot={png}", src.as_uri()],
                   check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(png), "-q:v", "2", str(out)], check=True)
    print(f"Wrote {out}")


def main():
    browser = find_browser()
    EXPORTS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        render(ebook_html(), EBOOK, 1600, 2560, 1, browser, tmp)
        render(audio_html(), AUDIO, 1500, 1500, 2, browser, tmp)


if __name__ == "__main__":
    main()
