"""Founder-strategy reel kit: frame builders, house-style illustrations, storyboard renderer.
Usage:
  python3 reelkit.py storyboard beats.json OUTDIR "Title"
Library:
  from reelkit import *   # place_print, place_photo, svg_frame, funnel, card, callout, t, dot, leader
"""
import io, os, sys, json, html, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 2160, 3840
CX, CY, BOX_W, BOX_H = 1080, 1040, 1320, 1500          # visual centre and max box
SUB_Y0, SUB_Y1, PRES_Y = 1900, 2120, 2160               # subtitle band, presenter zone
INK, CARD = "#1C1C1D", "#ECE8E1"
BLUE, GOLD, GREEN, TEAL, RED, ORANGE = "#3A44A6", "#EFA03A", "#3F967A", "#5FB9BE", "#E2452F", "#EE7F33"
WHITE = "#FFFFFF"; F = "Inter Tight"; DIM = .28
FONT_DIR = os.environ.get("FONT_DIR", os.path.expanduser("~/.fonts"))

# ---------- the green printed filter (content only; white stays white) ----------
def finish(img, grain=True):
    img = img.convert("RGB").filter(ImageFilter.GaussianBlur(1.1))
    a = np.asarray(img).astype(np.float32)
    m = (a.min(axis=2) < 250)[..., None]
    a = np.where(m, a * np.array([0.972, 1.0, 0.945]) + np.array([0, 3, 0]), a)
    if grain:
        rng = np.random.default_rng(3)
        a += m * rng.normal(0, 13, a.shape[:2])[..., None]
        a += m * (rng.normal(0, 7, a.shape[:2]) * (rng.random(a.shape[:2]) < .5))[..., None] * .6
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def paper(): return Image.new("RGB", (W, H), "white")

def fit(im, max_scale=1.0, w=BOX_W, h=BOX_H):
    s = min(w / im.width, h / im.height, max_scale)
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS), s

def place_print(src, out, max_scale=1.5):
    """Screenshots, headlines, logos: multiplied onto white so white UI disappears."""
    im, s = fit(Image.open(src).convert("RGB"), max_scale)
    c = paper(); x, y = CX - im.width // 2, CY - im.height // 2
    reg = np.asarray(c.crop((x, y, x + im.width, y + im.height))).astype(np.float32)
    c.paste(Image.fromarray((reg * np.asarray(im).astype(np.float32) / 255).astype(np.uint8)), (x, y))
    finish(c).save(out); return s

def place_photo(src, out):
    """Photos: portrait-ish cropped to 4:5 at 1200x1500, landscape kept whole at 1320 wide."""
    im = Image.open(src).convert("RGB")
    if im.width / im.height <= 1.2:
        t = 4 / 5
        if im.width / im.height > t:
            nw = int(im.height * t); im = im.crop(((im.width - nw) // 2, 0, (im.width - nw) // 2 + nw, im.height))
        else:
            nh = int(im.width / t); im = im.crop((0, (im.height - nh) // 4, im.width, (im.height - nh) // 4 + nh))
        im, s = fit(im, 1.0, 1200, 1500)
    else:
        im, s = fit(im, 1.0)
    c = paper(); c.paste(im, (CX - im.width // 2, CY - im.height // 2)); finish(c).save(out); return s

# ---------- illustration primitives (SVG, 2160x3840 canvas) ----------
def t(x, y, s, size, col=INK, w=800, anchor="middle"):
    return (f'<text x="{x}" y="{y}" font-family="{F}" font-weight="{w}" font-size="{size}" '
            f'letter-spacing="{-size * .045}" fill="{col}" text-anchor="{anchor}" dominant-baseline="central">{s}</text>')

def dot(x, y, r=17): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{INK}"/>'

def leader(x1, y1, x2, y2):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" stroke-width="7" '
            f'stroke-dasharray="0 17" stroke-linecap="round"/>')

def callout(x, y, lx, big, small="", side="right", size=96):
    """Dot on the shape, dotted leader, bold label, optional small line."""
    a = "start" if side == "right" else "end"; off = 20 if side == "right" else -20
    out = dot(x, y) + leader(x + (30 if side == "right" else -30), y, lx, y)
    out += t(lx + off, y - size * .12, big, size, INK, 900 if size > 120 else 800, a)
    if small: out += t(lx + off + (6 if side == "right" else -6), y + size * .55 + 30, small, 44, INK, 500, a)
    return out

def card(x, y, w, h, fill=CARD, bars=None):
    """A post / draft / doc: warm-grey card with pill bars."""
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="30" fill="{fill}"/>'
    bars = bars if bars is not None else [(.8, BLUE), (.6, BLUE), (.7, BLUE)]
    pad, bh = w * .13, h * .1; gap = (h - 2 * pad - len(bars) * bh) / max(len(bars) - 1, 1)
    for i, (f, c) in enumerate(bars):
        out += (f'<rect x="{x + pad}" y="{y + pad + i * (bh + gap)}" width="{(w - 2 * pad) * f}" '
                f'height="{bh}" rx="{bh / 2}" fill="{c}"/>')
    return out

def funnel(active=None, big=None, small=None, dim_others=False):
    """The one funnel geometry: blue Discover, gold Trust, green Buy. Never recolour."""
    cx, top, w0, bh, gap = 1080, 640, 1000, 250, 12
    slope = (w0 - 360) / (3 * bh + 2 * gap); Wf = lambda y: w0 - (y - top) * slope
    bands = [(BLUE, "Discover", "top of funnel", WHITE), (GOLD, "Trust", "middle of funnel", INK),
             (GREEN, "Buy", "bottom of funnel", WHITE)]
    out, centers = "", []
    for i, (col, lab, sub, tc) in enumerate(bands):
        y1 = top + i * (bh + gap); y2 = y1 + bh; a, b = Wf(y1) / 2, Wf(y2) / 2
        op = DIM if (dim_others and active is not None and i != active) else 1
        out += f'<g opacity="{op}"><path d="M{cx - a},{y1} L{cx + a},{y1} L{cx + b},{y2} L{cx - b},{y2} Z" fill="{col}"/>'
        yc = (y1 + y2) / 2; centers.append((yc, a, b))
        out += t(cx, yc - 26, lab, 84, tc) + t(cx, yc + 50, sub, 40, tc, 500) + "</g>"
    yb = top + 3 * bh + 2 * gap
    out += f'<rect x="{cx - 80}" y="{yb + gap}" width="160" height="120" fill="{GREEN}"/>'
    if active is not None and big:
        yc, a, b = centers[active]; edge = cx + (a + b) / 2
        out += callout(edge - 120, yc - 70, edge + 70, big, small or "", size=150)
    return out

def svg_frame(body, out_png, save_svg=True):
    """Render an SVG body onto the white 4K frame and apply the filter."""
    import cairosvg
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="#FFFFFF"/>{body}</svg>'
    if save_svg: open(out_png.rsplit(".", 1)[0] + ".svg", "w").write(svg)
    img = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=W, output_height=H)))
    finish(img).save(out_png)

# ---------- storyboard: each beat as it will look in the finished reel ----------
def _font(weight, size):
    for f in (f"inter-tight-{weight}.ttf", "inter-tight-800.ttf", "inter-tight-700.ttf"):
        p = os.path.join(FONT_DIR, f)
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def _wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if d.textlength(trial, font=font) <= maxw or not cur: cur = trial
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def presenter_layer(presenter_png=None):
    """Christian keyed in, shoulders up, bottom of frame. Uses a real cut-out if given, else a grey silhouette."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if presenter_png and os.path.exists(presenter_png):
        p = Image.open(presenter_png).convert("RGBA"); s = W * .92 / p.width
        p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
        lay.alpha_composite(p, ((W - p.width) // 2, H - p.height)); return lay
    d = ImageDraw.Draw(lay); g = (214, 214, 210, 255)
    d.ellipse((CX - 330, PRES_Y + 120, CX + 330, PRES_Y + 900), fill=g)              # head
    d.rectangle((CX - 170, PRES_Y + 820, CX + 170, PRES_Y + 1060), fill=g)           # neck
    d.rounded_rectangle((CX - 900, PRES_Y + 1000, CX + 900, H + 200), 420, fill=g)   # shoulders
    return lay

def storyboard_frame(visual_png, subtitle, out, presenter_png=None, scale=.25, desc=""):
    base = Image.open(visual_png).convert("RGB").resize((W, H)) if visual_png and os.path.exists(visual_png) else paper()
    if not (visual_png and os.path.exists(visual_png)):
        d0 = ImageDraw.Draw(base)
        d0.rectangle((360, 240, 1800, 1840), outline=(200, 200, 200), width=6)
        f0 = _font(500, 84)
        for i, ln in enumerate(_wrap(d0, "Needed: " + desc, f0, 1240)[:6]):
            d0.text((CX, 900 + i * 104), ln, font=f0, fill=(120, 120, 120), anchor="mm")
    base = base.convert("RGBA"); base.alpha_composite(presenter_layer(presenter_png))
    d = ImageDraw.Draw(base); size = 104
    while True:
        font = _font(800, size); lines = _wrap(d, subtitle, font, 1560)
        if len(lines) <= 2 or size <= 72: break
        size -= 8
    lines = lines[:3]; lh = int(size * 1.13)
    y = (SUB_Y0 + SUB_Y1) / 2 - lh * len(lines) / 2
    for ln in lines:
        d.text((CX, y + lh / 2), ln, font=font, fill=(17, 17, 17), anchor="mm"); y += lh
    base = base.convert("RGB")
    if scale != 1: base = base.resize((round(W * scale), round(H * scale)), Image.LANCZOS)
    base.save(out, quality=88)

PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@500;700;800&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light}}*{{box-sizing:border-box}}
body{{margin:0;background:#fff;color:#141414;font:15px/1.45 "Inter Tight",system-ui,sans-serif}}
.wrap{{max-width:1280px;margin:0 auto;padding:48px max(4vw,16px) 96px}}
h1{{font:800 clamp(36px,5vw,56px)/1.02 "Inter Tight";letter-spacing:-.045em;margin:0 0 12px}}
.lede{{color:#6b6b6b;max-width:64ch;margin:0}}
h2{{font:800 28px/1.1 "Inter Tight";letter-spacing:-.04em;margin:56px 0 18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:28px 18px}}
.fr img{{width:100%;aspect-ratio:9/16;display:block;outline:1px solid #e6e6e6;border-radius:6px}}
.n{{font-size:12px;color:#8a8a8a;margin-top:8px;font-variant-numeric:tabular-nums}}
.vo{{margin:2px 0 0;font-size:14px;line-height:1.35}}.vo b{{font-weight:800}}
.k{{font-size:12px;color:#6b6b6b;margin-top:4px}}.todo{{color:#E2452F}}
</style></head><body><div class="wrap">
<h1>{title}</h1><p class="lede">{lede}</p>
{sections}
</div></body></html>"""

def build_storyboard(beats_json, outdir, title, presenter_png=None):
    """beats.json: [{"n":"12","section":"The goal","line":"wants to generate pipeline","trigger":"pipeline",
       "visual":"frames/b012.png" or null,"kind":"Screenshot","desc":"HubSpot deal board","source":"url","status":"ready|needed"}]"""
    beats = json.load(open(beats_json)); os.makedirs(f"{outdir}/sb", exist_ok=True)
    base = os.path.dirname(os.path.abspath(beats_json)); secs, order = {}, []
    for b in beats:
        vis = b.get("visual"); vis = os.path.join(base, vis) if vis else None
        fn = f"sb/{b['n'].replace('.', '-')}.jpg"
        storyboard_frame(vis, b["line"], f"{outdir}/{fn}", presenter_png, desc=b.get("desc", ""))
        line = html.escape(b["line"]); trig = b.get("trigger")
        if trig and trig in b["line"]: line = line.replace(html.escape(trig), f"<b>{html.escape(trig)}</b>", 1)
        todo = ' <span class="todo">needed</span>' if b.get("status") == "needed" else ""
        cell = (f'<div class="fr"><img src="{fn}" alt="{html.escape(b.get("desc",""))}" loading="lazy">'
                f'<div class="n">{html.escape(b["n"])} · {html.escape(b.get("kind",""))}{todo}</div>'
                f'<p class="vo">{line}</p><div class="k">{html.escape(b.get("desc",""))}</div></div>')
        s = b.get("section", ""); secs.setdefault(s, []).append(cell)
        if s not in order: order.append(s)
    body = "".join(f"<h2>{html.escape(s)}</h2><div class=grid>{''.join(secs[s])}</div>" for s in order)
    lede = ("Every beat as it will look in the reel: white frame, one visual above, black subtitle, "
            "you keyed in below. Cut on the bold word.")
    open(f"{outdir}/index.html", "w").write(PAGE.format(title=html.escape(title), lede=lede, sections=body))

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "storyboard":
    build_storyboard(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "Storyboard")
