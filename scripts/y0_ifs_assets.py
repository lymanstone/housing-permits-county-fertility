"""Build publish/hp-ifs.js: the IFS chart font and logo for the dashboard page, as base64.

Font: Lato 2.015 Regular and Bold (the IFS chart-template font), subset to the characters the page and its
data use, as WOFF. Lato's SIL Open Font License reserves the name "Lato" for unmodified copies, so the subset
is renamed "HP Sans" inside the font (glyphs, metrics and the copyright/licence strings are Lato's).
Logo: the "family studies" mark from the IFS figures workbook (xl/media/image2.png), cropped, resized and kept
as an alpha mask (the page colours it).

The page registers the fonts with the FontFace API (no font URL to fetch) and uses the logo both on the page
(as a CSS mask, so it can take the theme's colour) and in downloaded PNG figures.

Run: python -E -P y0_ifs_assets.py LATO_DIR LOGO_PNG OUT_JS INDEX_HTML [CSV ...]
"""
import base64
import glob
import io
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

lato_dir, logo_png, out_js, index_html = sys.argv[1:5]
csvs = sys.argv[5:]
FAMILY = "HP Sans"

# characters: printable ASCII, Latin-1, general punctuation and a few symbols, plus everything the page or data hold
chars = set(range(0x20, 0x7F)) | set(range(0xA0, 0x100)) | set(range(0x2010, 0x2028))
chars |= {0x2030, 0x2032, 0x2033, 0x2039, 0x203A, 0x20AC, 0x2122, 0x2190, 0x2191, 0x2192, 0x2193, 0x2212, 0x2248,
          0x2260, 0x2264, 0x2265}
for p in [index_html] + csvs:
    chars |= {ord(c) for c in open(p, encoding="utf-8").read() if ord(c) >= 0x20}

faces = {}
for f in glob.glob(os.path.join(lato_dir, "*.ttf")):
    t = TTFont(f, lazy=True)
    if t["name"].getDebugName(1) == "Lato" and t["name"].getDebugName(2) in ("Regular", "Bold"):
        faces[t["OS/2"].usWeightClass] = f
assert sorted(faces) == [400, 700], faces

fonts = {}
for w, f in sorted(faces.items()):
    font = TTFont(f)
    cmap = font.getBestCmap()
    keep = sorted(c for c in chars if c in cmap)
    missing = sorted(c for c in chars if c not in cmap and c > 0x7E)
    opts = subset.Options()
    opts.flavor = "woff"
    opts.layout_features = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "tnum", "pnum", "lnum"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.hinting = True
    sub = subset.Subsetter(options=opts)
    sub.populate(unicodes=keep)
    sub.subset(font)
    style = "Regular" if w == 400 else "Bold"
    name = font["name"]
    for rec in list(name.names):
        if rec.nameID in (1, 16):
            rec.string = FAMILY
        elif rec.nameID in (3, 4):
            rec.string = f"{FAMILY} {style}"
        elif rec.nameID == 6:
            rec.string = f"{FAMILY.replace(' ', '')}-{style}"
        elif rec.nameID == 17:
            rec.string = style
    buf = io.BytesIO()
    font.flavor = "woff"
    font.save(buf)
    fonts[w] = base64.b64encode(buf.getvalue()).decode("ascii")
    print(f"weight {w}: {len(keep)} characters, woff {len(buf.getvalue()):,} bytes; not in Lato: "
          + "".join(chr(c) for c in missing[:40]))

im = Image.open(logo_png).convert("RGBA")
im = im.crop(im.getbbox())
W = 480
im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
# keep only the alpha: the page tints the mark (indigo, or a light tint in dark mode) as a mask, and so does the PNG export
im = Image.merge("LA", (Image.new("L", im.size, 0), im.getchannel("A")))
b = io.BytesIO()
im.save(b, "PNG", optimize=True)
logo = base64.b64encode(b.getvalue()).decode("ascii")
print(f"logo {im.width}x{im.height}, png {len(b.getvalue()):,} bytes")

js = f"""/* IFS chart font and logo for this dashboard, built by y0_ifs_assets.py.
   Font: a subset of Lato 2.015 Regular and Bold, Copyright (c) 2011-2015 by tyPoland Lukasz Dziedzic
   (http://www.typoland.com/), licensed under the SIL Open Font License 1.1 (http://scripts.sil.org/OFL).
   "Lato" is a Reserved Font Name, so this modified (subset) copy is named "{FAMILY}".
   Logo: the Institute for Family Studies "family studies" mark from the IFS chart template. */
(function () {{
  var FONTS = {{ 400: '{fonts[400]}', 700: '{fonts[700]}' }};
  var IFS = window.HP_IFS = {{ family: '{FAMILY}', logo: 'data:image/png;base64,{logo}', logoW: {im.width}, logoH: {im.height}, ready: null }};
  var loads = [];
  try {{
    Object.keys(FONTS).forEach(function (w) {{
      var s = atob(FONTS[w]), u = new Uint8Array(s.length);
      for (var i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
      var ff = new FontFace(IFS.family, u.buffer, {{ weight: w, style: 'normal' }});
      document.fonts.add(ff);
      loads.push(ff.load());
    }});
  }} catch (e) {{}}
  IFS.ready = Promise.all(loads).catch(function () {{}});
}})();
"""
open(out_js, "w", encoding="utf-8", newline="\n").write(js)
print(f"wrote {out_js}: {len(js):,} characters")
