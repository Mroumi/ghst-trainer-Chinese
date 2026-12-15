#!/usr/bin/env python3
"""GHST Trainer UI v0.3 mockups (Pillow). Draws ONLY with the renderer's primitives:
rect, rounded rect (fill/outline), circle, triangle, thick line, vertical/horizontal gradient, text (+1px shadow).
Backgrounds are original, drawn in code (no game footage, no real people).
Usage: python3 ui_v0_3_mockup.py [outdir]   (default: the design/ folder next to tools/)
The stand-in fonts (Selawik = metric-compatible with Segoe UI; Archivo Black for the wordmark) are used only here;
the DLL uses Segoe UI / Segoe UI Black from Windows through GDI."""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 3
W, H = 1920, 1080
FD = "/usr/share/fonts/truetype/sand-box/custom/Selawik/"
F_REG, F_SEMI = FD + "selawk.ttf", FD + "selawksb.ttf"
import glob
_black = glob.glob("/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf")
F_BLACK = _black[0] if _black else FD + "selawkb.ttf"

def hx(s, a=1.0):
    s = s.lstrip("#"); return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)

# ---- palette (see ui-v0.3.md section 3) ----
P = dict(
    ink_top=hx("#0D1520", .90), ink_bot=hx("#080D14", .90),
    head_top=hx("#122033", .94), head_bot=hx("#0B1320", .94),
    foot=hx("#070C13", .94),
    raised=hx("#121B28", 1.0), edge=hx("#2B3A4F", .90), stroke=hx("#6E839D", 1.0),
    text=hx("#E8F0F8"), text2=hx("#A8B8CA"), ph=hx("#8FA1B6"), dis=hx("#8497AD"),
    ecto=hx("#6FF2DE"), onecto=hx("#04120F"), sodium=hx("#FFB84D"), err=hx("#FF6B7A"), errtext=hx("#FF7A88"),
    white=hx("#FFFFFF"), black=hx("#000000"),
    off_track=hx("#33445B"), knob=hx("#C5D2E0"), slider_track=hx("#5C728D"),
)
def A(c, a): return (c[0], c[1], c[2], a)

class Fonts:
    def __init__(s):
        s.cache = {}
    def get(s, path, px):
        k = (path, px)
        if k not in s.cache: s.cache[k] = ImageFont.truetype(path, int(round(px * SS)))
        return s.cache[k]
FONTS = Fonts()
def body(): return FONTS.get(F_REG, 22)
def help_(): return FONTS.get(F_REG, 20)
def label(): return FONTS.get(F_SEMI, 18)
def display(): return FONTS.get(F_BLACK, 30)
def tw(font, t): return font.getlength(t) / SS

class Layer:
    def __init__(s, w=W, h=H):
        s.im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); s.w, s.h = w, h
    def _comp(s, mask, x0, y0, color, alpha=None, colimg=None):
        a = color[3] if alpha is None else alpha
        if a < 1: mask = mask.point(lambda v: int(v * a))
        if colimg is None:
            ov = Image.new("RGBA", mask.size, (color[0], color[1], color[2], 0))
        else:
            ov = colimg
        ov.putalpha(mask)
        X, Y = int(round(x0 * SS)), int(round(y0 * SS))
        # clip
        cx0, cy0 = max(0, -X), max(0, -Y)
        cx1, cy1 = min(ov.width, s.im.width - X), min(ov.height, s.im.height - Y)
        if cx1 <= cx0 or cy1 <= cy0: return
        ov = ov.crop((cx0, cy0, cx1, cy1))
        s.im.alpha_composite(ov, (X + cx0, Y + cy0))
    def _mask(s, x, y, w, h, pad=2):
        x0, y0 = math.floor(x) - pad, math.floor(y) - pad
        mw, mh = int(math.ceil(w)) + 2 * pad + 1, int(math.ceil(h)) + 2 * pad + 1
        return x0, y0, Image.new("L", (mw * SS, mh * SS), 0)
    # --- primitives ---
    def rect(s, x, y, w, h, c): s.rrect(x, y, w, h, 0, fill=c)
    def rrect(s, x, y, w, h, r, fill=None, outline=None, t=1.0, grad=None):
        """fill: color; grad: (c_top, c_bottom) vertical or (c_left, c_right, 'h') horizontal."""
        x0, y0, m = s._mask(x, y, w, h)
        d = ImageDraw.Draw(m)
        bx = [(x - x0) * SS, (y - y0) * SS, (x - x0 + w) * SS - 1, (y - y0 + h) * SS - 1]
        r = min(r, w / 2, h / 2)
        if fill is not None or grad is not None:
            d.rounded_rectangle(bx, radius=r * SS, fill=255)
            if grad is not None:
                horiz = len(grad) == 3
                c0, c1 = grad[0], grad[1]
                n = m.width if horiz else m.height
                t_ = np.linspace(0, 1, n)[:, None]
                arr = (np.array(c0, float)[None, :] * (1 - t_) + np.array(c1, float)[None, :] * t_)
                if horiz: arr = np.repeat(arr[None, :, :], m.height, axis=0)
                else: arr = np.repeat(arr[:, None, :], m.width, axis=1)
                col = Image.fromarray(arr[:, :, :3].astype("uint8")).convert("RGBA")
                alpha = arr[:, :, 3]
                mm = (np.array(m, float) * alpha).astype("uint8")
                s._comp(Image.fromarray(mm), x0, y0, (0, 0, 0, 1), alpha=1, colimg=col)
            else:
                s._comp(m, x0, y0, fill)
        if outline is not None:
            _, _, m2 = s._mask(x, y, w, h)
            d2 = ImageDraw.Draw(m2)
            d2.rounded_rectangle(bx, radius=r * SS, outline=255, width=max(1, int(round(t * SS))))
            s._comp(m2, x0, y0, outline)
    def circle(s, cx, cy, r, fill=None, outline=None, t=1.0):
        s.rrect(cx - r, cy - r, 2 * r, 2 * r, r, fill=fill, outline=outline, t=t)
    def tri(s, pts, c):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, y0, m = s._mask(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
        ImageDraw.Draw(m).polygon([((px - x0) * SS, (py - y0) * SS) for px, py in pts], fill=255)
        s._comp(m, x0, y0, c)
    def line(s, p0, p1, t, c):
        xs, ys = [p0[0], p1[0]], [p0[1], p1[1]]
        x0, y0, m = s._mask(min(xs) - t, min(ys) - t, abs(xs[0] - xs[1]) + 2 * t, abs(ys[0] - ys[1]) + 2 * t)
        d = ImageDraw.Draw(m)
        a, b = ((p0[0] - x0) * SS, (p0[1] - y0) * SS), ((p1[0] - x0) * SS, (p1[1] - y0) * SS)
        d.line([a, b], fill=255, width=int(round(t * SS)))
        rr = t * SS / 2
        for q in (a, b): d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=255)
        s._comp(m, x0, y0, c)
    def text(s, x, base, txt, font, c, shadow=True, clip=None, dx=0):
        """x left, base = baseline y (1080p px). shadow = 1px black a.60 offset (0,+1). clip=(y0,y1) rows only."""
        if not txt: return
        wpx = tw(font, txt) + 6
        asc = font.size / SS
        x0, y0 = math.floor(x) - 3, math.floor(base - asc * 1.1)
        hh = int(asc * 1.5) + 2
        def mk():
            m = Image.new("L", (int(wpx + 6) * SS, hh * SS), 0)
            ImageDraw.Draw(m).text(((x - x0) * SS, (base - y0) * SS), txt, font=font, fill=255, anchor="ls")
            if clip:
                a = np.array(m); ys = np.arange(m.height)[:, None] / SS + y0
                a = (a * ((ys >= clip[0]) & (ys < clip[1]))).astype("uint8"); m = Image.fromarray(a)
            return m
        m = mk()
        if shadow: s._comp(m, x0 + dx, y0 + 1, P["black"], alpha=0.60)
        s._comp(m, x0 + dx, y0, c)
    def to_image(s):
        return s.im.resize((s.w, s.h), Image.BOX)

def trunc(font, t, maxw):
    if tw(font, t) <= maxw: return t
    while t and tw(font, t + "...") > maxw: t = t[:-1]
    return t.rstrip() + "..."

# ---------------- background (original, drawn in code) ----------------
def grad_v(h, stops):
    ys = np.linspace(0, 1, h); out = np.zeros((h, 3))
    for i in range(len(stops) - 1):
        (p0, c0), (p1, c1) = stops[i], stops[i + 1]
        m = (ys >= p0) & (ys <= p1); t = ((ys[m] - p0) / (p1 - p0))[:, None]
        out[m] = np.array(c0) * (1 - t) + np.array(c1) * t
    return out

def make_bg(kind, seed):
    rnd = random.Random(seed); nrs = np.random.RandomState(seed)
    if kind == "sunset":
        sky = grad_v(H, [(0, (22, 12, 58)), (.35, (96, 24, 104)), (.55, (214, 62, 96)), (.68, (255, 132, 66)), (.74, (255, 214, 130)), (.75, (40, 22, 60)), (1, (14, 10, 30))])
    else:
        sky = grad_v(H, [(0, (6, 10, 28)), (.5, (16, 26, 58)), (.72, (44, 40, 86)), (.75, (14, 12, 30)), (1, (6, 6, 16))])
    arr = np.repeat(sky[:, None, :], W, axis=1)
    im = Image.fromarray(arr.astype("uint8")).convert("RGBA")
    # glow layers (bright regions behind the panel on purpose: worst case for legibility)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    if kind == "sunset":
        gd.ellipse([1640 - 300, 330 - 300, 1640 + 300, 330 + 300], fill=(255, 190, 110, 255))
        glow = glow.filter(ImageFilter.GaussianBlur(70))
        im.alpha_composite(glow)
        sun = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sun)
        sd.ellipse([1640 - 170, 330 - 170, 1640 + 170, 330 + 170], fill=(255, 238, 190, 255))
        for k in range(8):  # slat cuts through the sun
            y = 330 + k * 19 - 10; sd.rectangle([1440, y, 1860, y + 2 + k], fill=(0, 0, 0, 0))
        im.alpha_composite(sun)
    else:
        for _ in range(26):  # neon bloom
            cx, cy, r = rnd.randint(900, 1900), rnd.randint(60, 700), rnd.randint(30, 110)
            col = rnd.choice([(255, 60, 140), (60, 220, 255), (255, 190, 60), (150, 90, 255), (255, 255, 255)])
            gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (rnd.randint(90, 200),))
        glow = glow.filter(ImageFilter.GaussianBlur(26)); im.alpha_composite(glow)
    d = ImageDraw.Draw(im)
    # skyline: three depth layers
    base_y = int(H * 0.75)
    for layer, (tone, hmin, hmax, wmin, wmax) in enumerate([((64, 26, 82), 120, 330, 50, 120), ((34, 16, 52), 90, 400, 60, 140), ((12, 8, 22), 60, 480, 70, 170)]):
        if kind == "night": tone = tuple(int(v * .7) for v in tone)
        x = -rnd.randint(0, 80)
        while x < W:
            bw, bh = rnd.randint(wmin, wmax), rnd.randint(hmin, hmax)
            d.rectangle([x, base_y - bh, x + bw, base_y], fill=tone + (255,))
            if layer >= 1:
                for wy in range(base_y - bh + 14, base_y - 8, 22):
                    for wx in range(x + 8, x + bw - 10, 18):
                        if rnd.random() < (.22 if layer == 1 else .35):
                            col = rnd.choice([(255, 214, 120), (255, 160, 90), (150, 240, 255), (255, 120, 180)])
                            d.rectangle([wx, wy, wx + 6, wy + 9], fill=col + (rnd.randint(150, 255),))
            x += bw + rnd.randint(-10, 14)
    # palms (silhouettes: curved trunk + fronds from thick lines)
    for px, ph, lean in [(150, 640, -60), (330, 520, 40), (1320, 600, -40), (1790, 700, 70)]:
        by = H
        pts = [(px + lean * (t / 24) ** 2, by - ph * t / 24) for t in range(25)]
        for a, b in zip(pts, pts[1:]): d.line([a, b], fill=(8, 6, 16, 255), width=14)
        tx, ty = pts[-1]
        for k in range(9):
            ang = -math.pi / 2 + (k - 4) * 0.55; ln = 150
            prev = (tx, ty)
            for st in range(1, 9):
                u = st / 8
                nx = tx + math.cos(ang) * ln * u; ny = ty + math.sin(ang) * ln * u + 90 * u * u
                d.line([prev, (nx, ny)], fill=(8, 6, 16, 255), width=max(2, int(11 * (1 - u))))
                prev = (nx, ny)
    # road + light streaks
    d.rectangle([0, int(H * .88), W, H], fill=(10, 8, 18, 255))
    for _ in range(90):
        x = rnd.randint(0, W); y = rnd.randint(int(H * .76), H); L = rnd.randint(40, 320)
        col = rnd.choice([(255, 90, 90), (255, 220, 160), (120, 220, 255)])
        d.line([(x, y), (x + L, y + rnd.randint(-4, 4))], fill=col + (rnd.randint(50, 160),), width=rnd.choice([2, 3, 5]))
    # busy mid-air detail: rain-like diagonal specks + bokeh
    bok = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(bok)
    for _ in range(70):
        cx, cy, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(6, 30)
        col = rnd.choice([(255, 180, 90), (255, 90, 160), (110, 220, 255), (255, 255, 255)])
        bd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (rnd.randint(30, 90),))
    bok = bok.filter(ImageFilter.GaussianBlur(3)); im.alpha_composite(bok)
    arr = np.array(im.convert("RGB")).astype(float)
    arr += nrs.normal(0, 7, arr.shape[:2])[:, :, None]  # grain
    yy, xx = np.mgrid[0:H, 0:W]; v = 1 - 0.28 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    arr *= v[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8")).convert("RGBA")

# ---------------- icons (24x24 cell, centred on cx, cy) ----------------
def bust(L, cx, cy, sc, c, outline=False, t=1.6):
    if outline:
        L.circle(cx, cy - 5 * sc, 4.5 * sc, outline=c, t=t)
        L.rrect(cx - 8 * sc, cy + 1 * sc, 16 * sc, 10 * sc, 5 * sc, outline=c, t=t)
    else:
        L.circle(cx, cy - 5 * sc, 4.5 * sc, fill=c)
        L.rrect(cx - 8 * sc, cy + 1 * sc, 16 * sc, 10 * sc, 5 * sc, fill=c)

def icon(L, name, cx, cy, c):
    if name == "player": bust(L, cx, cy, 1.0, c)
    elif name == "character":
        bust(L, cx + 4, cy, .8, A(c, c[3] * .65), outline=True, t=1.4); bust(L, cx - 3, cy + 1, .85, c)
    elif name == "weapons":
        L.rrect(cx - 11, cy - 7, 22, 6.5, 2, fill=c); L.rrect(cx - 10, cy - 2, 7, 12, 1.8, fill=c)
        L.rrect(cx - 3, cy - 1, 8, 6, 2.4, outline=c, t=1.6)
    elif name == "vehicles":
        L.rrect(cx - 11, cy - 1, 22, 8, 3, fill=c); L.rrect(cx - 6.5, cy - 7, 13, 7, 3.4, fill=c)
        L.circle(cx - 6.5, cy + 7.5, 3, fill=c); L.circle(cx + 6.5, cy + 7.5, 3, fill=c)
    elif name == "boats":
        L.rect(cx - 1, cy - 10, 2, 12, c); L.tri([(cx + 1.5, cy - 9), (cx + 1.5, cy + .5), (cx + 10, cy + .5)], c)
        L.tri([(cx - 1.5, cy - 6), (cx - 1.5, cy + .5), (cx - 8, cy + .5)], c)
        L.rrect(cx - 11, cy + 3, 22, 6, 3, fill=c)
    elif name == "aircraft":
        L.rrect(cx - 2.6, cy - 11, 5.2, 22, 2.6, fill=c); L.rrect(cx - 11.5, cy - 2.5, 23, 5, 2, fill=c)
        L.rrect(cx - 6.5, cy + 6.5, 13, 3.6, 1.6, fill=c)
    elif name == "teleport":
        L.circle(cx, cy, 8, outline=c, t=1.9); L.circle(cx, cy, 2.6, fill=c)
        for dx, dy, w_, h_ in ((-1, -12, 2, 4.5), (-1, 7.5, 2, 4.5), (-12, -1, 4.5, 2), (7.5, -1, 4.5, 2)):
            L.rrect(cx + dx, cy + dy, w_, h_, 1, fill=c)
    elif name == "world":
        L.circle(cx, cy, 10, outline=c, t=1.8); L.rect(cx - 10, cy - .9, 20, 1.8, c)
        L.rrect(cx - 4.5, cy - 10, 9, 20, 4.5, outline=c, t=1.5)
    elif name == "settings":
        for i, (yy, kx) in enumerate(((-7, -3), (0, 4), (7, -5))):
            L.rrect(cx - 11, cy + yy - 1, 22, 2, 1, fill=c); L.circle(cx + kx, cy + yy, 3.2, fill=c)
TABS = ["player", "character", "weapons", "vehicles", "boats", "aircraft", "teleport", "world", "settings"]
TABNAMES = ["Player", "Character", "Weapons", "Vehicles", "Boats", "Aircraft", "Teleport", "World", "Settings"]

def ghost(L, x, y, c, eye, s=1.0, outline=False):
    w = 22 * s
    L.rrect(x, y, w, 22 * s, 11 * s, fill=c); L.rect(x, y + 11 * s, w, 11 * s, c)
    r = w / 6
    for i in range(3): L.circle(x + r + i * 2 * r, y + 22 * s, r, fill=c)
    L.rrect(x + 6 * s, y + 8 * s, 3.2 * s, 5.6 * s, 1.6 * s, fill=eye); L.rrect(x + 12.8 * s, y + 8 * s, 3.2 * s, 5.6 * s, 1.6 * s, fill=eye)

def chevron(L, cx, cy, d, c, sz=5, t=2.0):
    """d: 'r','l','u','d' stroked chevron from two lines."""
    if d == "r": L.line((cx - sz / 2, cy - sz), (cx + sz / 2, cy), t, c); L.line((cx + sz / 2, cy), (cx - sz / 2, cy + sz), t, c)
    if d == "l": L.line((cx + sz / 2, cy - sz), (cx - sz / 2, cy), t, c); L.line((cx - sz / 2, cy), (cx + sz / 2, cy + sz), t, c)

def glyph_status(L, kind, cx, cy, c):
    if kind == "error":
        L.circle(cx, cy, 10, fill=c); L.line((cx - 4, cy - 4), (cx + 4, cy + 4), 2.2, P["onecto"]); L.line((cx + 4, cy - 4), (cx - 4, cy + 4), 2.2, P["onecto"])
    elif kind == "warn":
        L.tri([(cx, cy - 10), (cx + 11, cy + 8), (cx - 11, cy + 8)], c)
        L.rrect(cx - 1.1, cy - 3.5, 2.2, 7, 1, fill=P["onecto"]); L.circle(cx, cy + 5.4, 1.3, fill=P["onecto"])
    elif kind == "ok":
        L.circle(cx, cy, 10, fill=c); L.line((cx - 4.5, cy + .5), (cx - 1.5, cy + 4), 2.2, P["onecto"]); L.line((cx - 1.5, cy + 4), (cx + 5, cy - 3.5), 2.2, P["onecto"])
    elif kind == "info":
        L.circle(cx, cy, 10, outline=c, t=1.8); L.circle(cx, cy - 4, 1.4, fill=c); L.rrect(cx - 1.1, cy - 1, 2.2, 6.5, 1, fill=c)
    elif kind == "work":
        for i in range(3): L.circle(cx - 7 + i * 7, cy, 2.3 + (1.0 if i == 1 else 0), fill=A(c, c[3] * (0.45 + .27 * i)))

def magnifier(L, cx, cy, c):
    L.circle(cx - 1.5, cy - 1.5, 6, outline=c, t=2.0); L.line((cx + 2.8, cy + 2.8), (cx + 8, cy + 8), 2.4, c)

# ---------------- panel (all coordinates panel-local at 1080p; OX, OY = panel origin) ----------------
PW = 480; HEAD = 64; TABH = 52; SECT = 36; ROWH = 40; NROWS = 11; FOOT = 64; HINT = 36
Y_TABS = HEAD; Y_SECT = Y_TABS + TABH; Y_LIST = Y_SECT + SECT; Y_FOOT = Y_LIST + ROWH * NROWS; Y_HINT = Y_FOOT + FOOT; PH = Y_HINT + HINT

def panel_frame(L, ox, oy, status="Ready", status_kind="ok"):
    # backing (rounded 14, vertical gradient, 90% opaque), outer dark ring, 1px edge
    L.rrect(ox - 1, oy - 1, PW + 2, PH + 2, 15, outline=A(P["black"], .35), t=1)
    L.rrect(ox, oy, PW, PH, 14, grad=(P["ink_top"], P["ink_bot"]))
    # header band
    L.rrect(ox, oy, PW, HEAD, 14, grad=(P["head_top"], P["head_bot"]))
    L.rect(ox, oy + 30, PW, HEAD - 30, A(P["head_bot"], 0))  # (no-op, keeps draw order explicit)
    L.rect(ox, oy + HEAD - 2, PW, 2, A(P["ecto"], .0))
    L.rrect(ox + 0, oy + HEAD - 2, PW, 2, 0, grad=(A(P["ecto"], .85), A(P["ecto"], 0.0), "h"))
    # ghost + afterimage outline, wordmark with a sliced echo
    ghost(L, ox + 24, oy + 17, A(P["ecto"], .40), P["black"], 1.15)
    ghost(L, ox + 18, oy + 15, P["text"], P["head_bot"], 1.15)
    wx, base = ox + 62, oy + 42
    for i, ch in enumerate("GHST"):
        x = wx + sum(tw(display(), c_) + 5 for c_ in "GHST"[:i])
        L.text(x, base, ch, display(), P["text"], shadow=True, clip=(oy, base - 9))
        L.text(x, base, ch, display(), P["ecto"], shadow=False, clip=(base - 9, base + 12), dx=3)
    # status chip (right)
    col = P["ecto"] if status_kind == "ok" else P["sodium"]
    stw = tw(label(), status)
    L.circle(ox + PW - 16 - stw - 12, oy + 32, 4, fill=col)
    L.text(ox + PW - 16 - stw, oy + 38, status, label(), P["text2"])

def panel_edge(L, ox, oy):
    L.rrect(ox, oy, PW, PH, 14, outline=P["edge"], t=1)

def tab_strip(L, ox, oy, cur, disabled=()):
    y = oy + Y_TABS
    for i, nm in enumerate(TABS):
        cx = ox + 6 + 52 * i + 26
        sel = i == cur
        if sel:
            L.rrect(cx - 23, y + 5, 46, 40, 9, fill=A(P["white"], .08), outline=A(P["ecto"], .35), t=1)
            L.rrect(cx - 12, y + 46, 24, 3, 1.5, fill=P["ecto"])
        col = P["ecto"] if sel else (P["dis"] if i in disabled else P["text2"])
        icon(L, nm, cx, y + 25, col)

def section_bar(L, ox, oy, title, right, crumb=None):
    y = oy + Y_SECT
    L.rect(ox, y, PW, SECT, A(P["foot"], .55)); L.rect(ox, y, PW, 1, A(P["edge"], .8)); L.rect(ox, y + SECT - 1, PW, 1, A(P["edge"], .8))
    x = ox + 18
    if crumb:
        L.text(x, y + 24, crumb, label(), P["text2"]); x += tw(label(), crumb) + 10
        chevron(L, x, y + 18, "r", P["text2"], 4, 1.8); x += 12
    L.text(x, y + 24, title, label(), P["text"])
    L.text(ox + PW - 18 - tw(label(), right), y + 24, right, label(), P["text2"])

def plate(L, ox, y, a=1.0, warn=False, pressed=False):
    col = P["sodium"] if warn else P["ecto"]
    L.rrect(ox + 8, y + 2, 458, 36, 8, fill=A(col, (.30 if pressed else .16) * a), outline=A(col, .5 * a), t=1)
    L.rrect(ox + 13, y + 10, 3.5 if not pressed else 5, 20, 1.75, fill=A(col, a))

def row_base(L, ox, oy, i, label_txt, sel=False, echo=0.0, dis=False, pressed=False, query="", right_w=0):
    y = oy + Y_LIST + i * ROWH
    if echo > 0: plate(L, ox, y, echo)
    if sel: plate(L, ox, y, 1.0, warn=dis, pressed=pressed)
    col = P["dis"] if dis else (P["white"] if sel else P["text"])
    maxw = 424 - right_w - 28
    t = trunc(body(), label_txt, maxw)
    x = ox + 28; base = y + 28
    if query:
        low = t.lower(); q = query.lower(); k = 0
        while True:
            j = low.find(q, k)
            if j < 0: break
            x0 = x + tw(body(), t[:j]); w_ = tw(body(), t[j:j + len(q)])
            L.rrect(x0 - 1, y + 8, w_ + 2, 24, 4, fill=A(P["sodium"], .34))
            L.rect(x0, base + 3, w_, 2, P["sodium"])
            k = j + len(q)
    L.text(x, base, t, body(), col)
    return y

R = 452  # right content edge, panel-local

def r_toggle(L, ox, y, on, sel=False, dis=False):
    x = ox + R - 40; cy = y + 20
    if dis:
        L.rrect(x, cy - 11, 40, 22, 11, outline=P["dis"], t=1.5); L.circle(x + (29 if on else 11), cy, 6, fill=P["dis"]); return
    if on:
        L.rrect(x, cy - 11, 40, 22, 11, fill=P["ecto"]); L.circle(x + 29, cy, 7.5, fill=P["onecto"])
        L.line((x + 25.8, cy + .2), (x + 28.2, cy + 2.8), 1.8, P["ecto"]); L.line((x + 28.2, cy + 2.8), (x + 32.6, cy - 2.4), 1.8, P["ecto"])
    else:
        L.rrect(x, cy - 11, 40, 22, 11, fill=P["off_track"], outline=(P["ecto"] if False else P["stroke"]), t=1.5)
        L.circle(x + 11, cy, 6.5, fill=P["knob"])

def r_slider(L, ox, y, val, vmax, text, sel=False, active=False, ticks=0):
    tx0, tx1 = ox + 280, ox + 392; cy = y + 20
    L.rrect(tx0, cy - 3, tx1 - tx0, 6, 3, fill=P["slider_track"])
    f = (tx0 + (tx1 - tx0) * val / vmax)
    if val > 0: L.rrect(tx0, cy - 3, f - tx0, 6, 3, fill=P["ecto"])
    for k in range(ticks + 1):
        xx = tx0 + (tx1 - tx0) * k / ticks
        if abs(xx - f) > 7: L.circle(xx, cy, 1.5, fill=A(P["text"], .55))
    if active: L.circle(f, cy, 12, fill=A(P["ecto"], .30))
    L.circle(f, cy, 9 if active else 7, fill=P["white"], outline=A(P["ecto"], 1) if sel else None, t=2)
    tcol = P["ecto"] if active else (P["white"] if sel else P["text"])
    L.text(ox + R - tw(body(), text), y + 28, text, body(), tcol)

def r_choice(L, ox, y, text, sel=False, dis=False, pressed=None):
    w_ = tw(body(), text); x = ox + R - 14 - w_ - 14
    col = P["white"] if sel else P["text"]
    L.text(ox + R - 16 - w_, y + 28, text, body(), P["dis"] if dis else col)
    if dis: return
    ac = P["ecto"] if sel else A(P["text2"], .55)
    lx = ox + R - 16 - w_ - 12 - (2 if pressed == "l" else 0); rx = ox + R + 1 + (2 if pressed == "r" else 0)
    L.tri([(lx + 4, y + 14), (lx + 4, y + 26), (lx - 4, y + 20)], ac)
    L.tri([(rx - 4, y + 14), (rx - 4, y + 26), (rx + 4, y + 20)], ac)

def r_segment(L, ox, y, opts, idx, sel=False):
    sw = 92; x = ox + R - 2 * sw; cy = y + 20
    L.rrect(x, cy - 15, 2 * sw, 30, 15, fill=P["raised"], outline=(P["ecto"] if sel else P["stroke"]), t=1.5)
    L.rrect(x + 3 + idx * (sw - 3), cy - 12, sw - 3 + (3 if idx else 0) - 3 + 3, 24, 12, fill=P["ecto"])
    for i, o in enumerate(opts):
        cx = x + sw / 2 + i * sw
        L.text(cx - tw(label(), o) / 2, cy + 6, o, label(), P["onecto"] if i == idx else P["text2"], shadow=(i != idx))

def r_chev(L, ox, y, sel=False, dis=False):
    chevron(L, ox + R - 4, y + 20, "r", P["dis"] if dis else (P["white"] if sel else P["text2"]), 5, 2)

def r_run(L, ox, y):
    L.tri([(ox + R - 9, y + 13), (ox + R - 9, y + 27), (ox + R + 1, y + 20)], P["ecto"])

def r_info(L, ox, y):
    glyph_status(L, "info", ox + R - 8, y + 20, P["dis"])

def r_check_chip(L, ox, y, txt="Current"):
    w_ = tw(label(), txt) + 34
    x = ox + R - w_
    L.rrect(x, y + 9, w_, 22, 11, outline=P["ecto"], t=1.5)
    L.line((x + 9, y + 20.5), (x + 12.2, y + 24), 2, P["ecto"]); L.line((x + 12.2, y + 24), (x + 18.5, y + 16.6), 2, P["ecto"])
    L.text(x + 24, y + 25, txt, label(), P["ecto"], shadow=False)

def scrollbar(L, ox, oy, n, shown, first):
    if n <= shown: return
    x = ox + 470; top = oy + Y_LIST + 8; hh = ROWH * NROWS - 16
    L.rrect(x, top, 4, hh, 2, fill=A(P["white"], .14))
    th = max(24, hh * shown / n); ty = top + (hh - th) * first / (n - shown)
    L.rrect(x, ty, 4, th, 2, fill=A(P["ecto"], .9))

def footer(L, ox, oy, kind, text, progress=1.0, fade=1.0):
    y = oy + Y_FOOT
    L.rrect(ox, y, PW, FOOT, 0, fill=P["foot"])
    L.rect(ox, y, PW, 1, A(P["edge"], .9))
    if kind == "help":
        t_ = text
        lines = wrap(help_(), t_, 448)
        if len(lines) > 2: lines = lines[:2]; lines[1] = trunc(help_(), lines[1] + " ...", 448)
        off = 8 if len(lines) == 1 else 0
        for i, ln in enumerate(lines):
            L.text(ox + 16, y + 28 + off + i * 24, ln, help_(), P["text"])
        return
    col = {"error": P["err"], "warn": P["sodium"], "ok": P["ecto"], "work": P["text2"], "info": P["text2"]}[kind]
    tint = A(col, .14 * fade)
    L.rect(ox, y + 1, PW, FOOT - 1, tint)
    L.rect(ox, y + 1, 4, FOOT - 1, A(col, fade))
    glyph_status(L, kind, ox + 30, y + 31, A(col, fade))
    lines = wrap(help_(), text, 412)
    if len(lines) > 2: lines = lines[:2]; lines[1] = trunc(help_(), lines[1] + " ...", 412)
    off = 8 if len(lines) == 1 else 0
    for i, ln in enumerate(lines):
        L.text(ox + 54, y + 28 + off + i * 24, ln, help_(), A(P["text"], fade))
    if kind in ("error", "warn") and progress is not None:
        L.rect(ox + 4, y + FOOT - 3, (PW - 4) * progress, 3, A(col, .9 * fade))

def wrap(font, text, width):
    lines, cur = [], ""
    for w_ in text.split():
        cand = (cur + " " + w_).strip()
        if tw(font, cand) > width and cur: lines.append(cur); cur = w_
        else: cur = cand
    if cur: lines.append(cur)
    return lines

# ---- hints (keyboard / pad glyphs) ----
def keycap(L, x, cy, txt=None, arrow=None):
    if arrow:
        w_ = 24
        L.rrect(x, cy - 12, w_, 24, 6, fill=P["raised"], outline=P["stroke"], t=1.4)
        a = P["text"]
        pts = {"u": [(x + 12, cy - 5), (x + 7, cy + 3), (x + 17, cy + 3)], "d": [(x + 12, cy + 5), (x + 7, cy - 3), (x + 17, cy - 3)],
               "l": [(x + 7, cy), (x + 15, cy - 5), (x + 15, cy + 5)], "r": [(x + 17, cy), (x + 9, cy - 5), (x + 9, cy + 5)]}[arrow]
        L.tri(pts, a); return w_
    w_ = max(24, tw(label(), txt) + 14)
    L.rrect(x, cy - 12, w_, 24, 6, fill=P["raised"], outline=P["stroke"], t=1.4)
    L.text(x + 7, cy + 6, txt, label(), P["text"], shadow=False); return w_

def padbtn(L, x, cy, letter):
    col = {"A": "#7BD88F", "B": "#FF8A8A", "X": "#7DB7FF", "Y": "#FFD66B"}[letter]
    L.circle(x + 12, cy, 12, fill=hx(col)); L.text(x + 12 - tw(label(), letter) / 2, cy + 6, letter, label(), P["onecto"], shadow=False); return 24

def pill(L, x, cy, txt):
    w_ = tw(label(), txt) + 16
    L.rrect(x, cy - 10, w_, 20, 10, fill=P["raised"], outline=P["stroke"], t=1.4); L.text(x + 8, cy + 6, txt, label(), P["text"], shadow=False); return w_

def dpad(L, x, cy, hl=("u", "d")):
    c = P["text2"]
    L.rrect(x + 8, cy - 12, 8, 24, 2, fill=c); L.rrect(x, cy - 4, 24, 8, 2, fill=c)
    if "u" in hl: L.rrect(x + 8, cy - 12, 8, 11, 2, fill=P["ecto"])
    if "d" in hl: L.rrect(x + 8, cy + 1, 8, 11, 2, fill=P["ecto"])
    if "l" in hl: L.rrect(x, cy - 4, 11, 8, 2, fill=P["ecto"])
    if "r" in hl: L.rrect(x + 13, cy - 4, 11, 8, 2, fill=P["ecto"])
    return 24

def hint_bar(L, ox, oy, kind, mode="list"):
    y = oy + Y_HINT; cy = y + 18
    L.rrect(ox, y, PW, HINT, 14, fill=P["foot"]); L.rect(ox, y, PW, 14, P["foot"]); L.rect(ox, y, PW, 1, A(P["edge"], .9))
    x = ox + 14
    def lab(t_):
        nonlocal x
        L.text(x, cy + 6, t_, label(), P["text2"]); x += tw(label(), t_) + 12
    if kind == "kb":
        if mode == "list":
            x += keycap(L, x, cy, arrow="u") + 3; x += keycap(L, x, cy, arrow="d") + 6; lab("Move")
            x += keycap(L, x, cy, "Enter") + 6; lab("Select"); x += keycap(L, x, cy, "Bksp") + 6; lab("Back"); x += keycap(L, x, cy, "Tab") + 6; lab("Tabs")
        elif mode == "search":
            x += keycap(L, x, cy, "A-Z") + 6; lab("Type"); x += keycap(L, x, cy, arrow="u") + 3; x += keycap(L, x, cy, arrow="d") + 6; lab("Move")
            x += keycap(L, x, cy, "Enter") + 6; lab("Select"); x += keycap(L, x, cy, "Bksp") + 6; lab("Erase")
        elif mode == "slider":
            x += keycap(L, x, cy, arrow="l") + 3; x += keycap(L, x, cy, arrow="r") + 6; lab("Adjust")
            x += keycap(L, x, cy, "Bksp") + 6; lab("Back"); x += keycap(L, x, cy, "Tab") + 6; lab("Tabs")
    else:
        if mode == "list":
            x += dpad(L, x, cy) + 6; lab("Move"); x += padbtn(L, x, cy, "A") + 6; lab("Select"); x += padbtn(L, x, cy, "B") + 6; lab("Back")
            x += pill(L, x, cy, "LB") + 3; x += pill(L, x, cy, "RB") + 6; lab("Tabs")
        elif mode == "slider":
            x += dpad(L, x, cy, ("l", "r")) + 6; lab("Adjust"); x += padbtn(L, x, cy, "B") + 6; lab("Back")
            x += pill(L, x, cy, "LB") + 3; x += pill(L, x, cy, "RB") + 6; lab("Tabs")

# ---- search field ----
def search_field(L, ox, oy, query, state, count_hint="Type to search 412 models"):
    """The field is live on every searchable page (letters type at once, as in v0.3.0).
    state: 'empty' | 'text' | 'typed' (a key was pressed in the last 600 ms: solid caret + glow ring)."""
    y = oy + Y_LIST
    fx, fy, fw, fh = ox + 8, y + 4, 458, 32
    if state == "typed": L.rrect(fx - 2, fy - 2, fw + 4, fh + 4, 12, outline=A(P["ecto"], .22), t=3)
    L.rrect(fx, fy, fw, fh, 10, fill=P["raised"], outline=(P["ecto"] if state == "typed" else A(P["ecto"], .60)), t=(2.0 if state == "typed" else 1.5))
    magnifier(L, fx + 20, fy + 15, P["ecto"])
    tx = fx + 40
    if query:
        L.text(tx, fy + 23, query, body(), P["white"])
        cx = tx + tw(body(), query) + 1.5; L.rrect(cx, fy + 7, 2, 19, 1, fill=P["ecto"])
        cx = fx + fw - 22; L.circle(cx, fy + 16, 9, fill=A(P["white"], .14))
        L.line((cx - 3.5, fy + 12.5), (cx + 3.5, fy + 19.5), 1.8, P["text"]); L.line((cx + 3.5, fy + 12.5), (cx - 3.5, fy + 19.5), 1.8, P["text"])
    else:
        L.text(tx + 4, fy + 23, count_hint, body(), P["ph"])
        L.rrect(tx, fy + 7, 2, 19, 1, fill=P["ecto"])

def empty_state(L, ox, oy, query):
    cx = ox + PW / 2; cy = oy + Y_LIST + 40 + 120
    ghost(L, cx - 22, cy - 92, A(P["text2"], .55), P["black"], 2.0)
    for ex in (cx - 9, cx + 9):  # x eyes
        L.line((ex - 3.5, cy - 66), (ex + 3.5, cy - 58), 2, P["ink_bot"]); L.line((ex + 3.5, cy - 66), (ex - 3.5, cy - 58), 2, P["ink_bot"])
    t1 = 'No model matches "%s"' % trunc(body(), query, 200)
    L.text(cx - tw(body(), t1) / 2, cy - 4, t1, body(), P["text"])
    t2 = "Check the spelling, or clear the search."
    L.text(cx - tw(help_(), t2) / 2, cy + 26, t2, help_(), P["text2"])
    # clear action chip
    t3 = "Clear search"; w_ = tw(label(), t3) + 28
    L.rrect(cx - w_ / 2, cy + 46, w_, 28, 14, outline=P["ecto"], t=1.5); L.text(cx - tw(label(), t3) / 2, cy + 66, t3, label(), P["ecto"], shadow=False)

# ---------------- screens ----------------
def player_screen(L, ox, oy):
    panel_frame(L, ox, oy)
    tab_strip(L, ox, oy, 0)
    section_bar(L, ox, oy, "Player", "8 / 16")
    rows = [("Infinite stamina", "t", False), ("Fast run", "t", True), ("Bulletproof", "t", False), ("Fireproof", "t", True),
            ("Explosion-proof", "t", False), ("No fall damage", "t", True), ("No ragdoll", "t", False),
            ("Wanted level", "s", 2), ("Clear wanted level", "a", None), ("Never wanted", "t", False), ("Criminal status", "d", None)]
    for i, (nm, kind, v) in enumerate(rows):
        sel = (i == 7); echo = .30 if i == 6 else (.12 if i == 5 else 0)
        dis = kind == "d"
        y = row_base(L, ox, oy, i, nm, sel=sel, echo=echo, dis=dis, right_w=(130 if kind == "s" else 0))
        if kind == "t": r_toggle(L, ox, y, v, sel)
        elif kind == "s": r_slider(L, ox, y, v, 5, "2", sel=True, active=True, ticks=5)
        elif kind == "d": r_info(L, ox, y)
    scrollbar(L, ox, oy, 16, 11, 3)
    footer(L, ox, oy, "error", "Not done: the game's cheat input was not found in this build. See ghst-trainer.log.", progress=0.62)
    hint_bar(L, ox, oy, "kb", "slider"); panel_edge(L, ox, oy)

CHAR_POOL = ["Marina Deckhand", "Marathon Runner", "Farmer Market Seller", "Marsh Guide", "Martial Arts Coach", "Mariachi Player",
             "Marine Veteran", "Hallmark Courier", "Smart Casual Tourist", "Tamarind Cart Cook", "Seamstress Marianne", "Summer Marcher",
             "Postmark Clerk", "Landmark Surveyor"]

def character_screen(L, ox, oy, query="mar", state="text", empty=False):
    panel_frame(L, ox, oy)
    tab_strip(L, ox, oy, 1)
    if empty:
        section_bar(L, ox, oy, "Character", "0 of 412")
        search_field(L, ox, oy, query, "typed")
        empty_state(L, ox, oy, query)
        footer(L, ox, oy, "help", "Ped models are swapped on your next spawn; your weapons and health carry over.")
        hint_bar(L, ox, oy, "kb", "search"); panel_edge(L, ox, oy); return
    res = [n for n in CHAR_POOL if query.lower() in n.lower()]
    section_bar(L, ox, oy, "Character", "%d of 412" % len(res))
    search_field(L, ox, oy, query, state)
    cur, selidx = 2, 1
    for i, nm in enumerate(res[:10]):
        sel = (i == selidx)
        y = row_base(L, ox, oy, i + 1, nm, sel=sel, echo=(.30 if i == 0 else 0), query=query, right_w=(100 if i == cur else 0))
        if i == cur: r_check_chip(L, ox, y)
        elif sel: r_run(L, ox, y)
    scrollbar(L, ox, oy, len(res), 10, 0)
    if state == "typed": footer(L, ox, oy, "help", "Ped models are swapped on your next spawn; your weapons and health carry over.")
    else: footer(L, ox, oy, "ok", "Ped model set to Marathon Runner.", progress=None)
    hint_bar(L, ox, oy, "kb", "search"); panel_edge(L, ox, oy)

def weapons_screen(L, ox, oy):
    panel_frame(L, ox, oy)
    tab_strip(L, ox, oy, 2)
    section_bar(L, ox, oy, "Weapons", "63 weapons")
    search_field(L, ox, oy, "", "empty", "Type to search 63 weapons")
    y = row_base(L, ox, oy, 1, "Give to", sel=True); r_segment(L, ox, y, ["On me", "On floor"], 1, sel=True)
    row_base(L, ox, oy, 2, "Give loadout (F6)")
    def group(i, name):
        gy = oy + Y_LIST + i * ROWH
        L.text(ox + 20, gy + 26, name, label(), P["text2"]); L.rect(ox + 20 + tw(label(), name) + 10, gy + 20, 440 - tw(label(), name) - 40, 1, A(P["stroke"], .8))
    group(3, "Handguns")
    for i, nm in enumerate(["Duke 1922", "Wortham W-14", "Kozlov KZ-59"]):
        y = row_base(L, ox, oy, 4 + i, nm, right_w=(0 if i != 1 else 100))
        if i == 1: r_check_chip(L, ox, y, "Carried")
    group(7, "Shotguns")
    row_base(L, ox, oy, 8, "Fortune & Son Moreland 850"); row_base(L, ox, oy, 9, "Wortham W-10")
    y = row_base(L, ox, oy, 10, "Sawn-off (not in this build)", dis=True); r_info(L, ox, y)
    scrollbar(L, ox, oy, 63, 11, 0)
    footer(L, ox, oy, "help", "On me gives weapons straight to you. On floor drops them as pickups at your feet.")
    hint_bar(L, ox, oy, "kb", "search"); panel_edge(L, ox, oy)

# ---------------- state sheet ----------------
def card(L, x, y, w_, h_):
    L.rrect(x, y, w_, h_, 14, grad=(P["ink_top"], P["ink_bot"])); L.rrect(x, y, w_, h_, 14, outline=P["edge"], t=1)

def note(L, x, y, txt, size=16):
    f = FONTS.get(F_REG, size); L.text(x - tw(f, txt), y + 5, txt, f, hx("#D6E2EE"), shadow=True)

def title(L, x, y, txt):
    L.text(x, y, txt, FONTS.get(F_SEMI, 22), P["white"])

def states_screen(L, ox, oy):
    C1, C2, C3 = 200, 830, 1400
    title(L, 40, 56, "GHST Trainer UI v0.3 - component states (1080p, 1 px = 1 px)")
    # ---- column 1: rows ----
    y0 = 90; n = 13 + 5 + 3 + 2
    # rows card
    title(L, C1, y0 - 4, "List rows")
    card(L, C1, y0, PW, 40 * 13 + 8)
    def R(i, text, **kw): return row_base(L, C1, y0 + 4 - Y_LIST, i, text, **kw)
    ys = lambda i: y0 + 4 + i * 40
    y = R(0, "Heal"); note(L, C1 - 12, ys(0) + 20, "default (action)")
    y = R(1, "Heal", sel=True); r_run(L, C1, y); note(L, C1 - 12, ys(1) + 20, "selected / focused")
    y = R(2, "Heal", sel=True, pressed=True); r_run(L, C1, y); note(L, C1 - 12, ys(2) + 20, "pressed (Enter held)")
    y = R(3, "Echo trail (just left)", echo=.35); R(4, "Selected now", sel=True); note(L, C1 - 12, ys(3) + 20, "afterimage, fades 260 ms"); note(L, C1 - 12, ys(4) + 20, "selected")
    y = R(5, "Relationship status", dis=True); r_info(L, C1, y); note(L, C1 - 12, ys(5) + 20, "disabled (reason in footer)")
    y = R(6, "Relationship status", dis=True, sel=True); r_info(L, C1, y); note(L, C1 - 12, ys(6) + 20, "disabled + selected")
    y = R(7, "Weather"); r_chev(L, C1, y); note(L, C1 - 12, ys(7) + 20, "submenu")
    y = R(8, "Weather", sel=True); r_chev(L, C1, y, sel=True); note(L, C1 - 12, ys(8) + 20, "submenu selected")
    y = R(9, "Fast run"); r_toggle(L, C1, y, False); note(L, C1 - 12, ys(9) + 20, "toggle off")
    y = R(10, "Fast run"); r_toggle(L, C1, y, True); note(L, C1 - 12, ys(10) + 20, "toggle on")
    y = R(11, "Fast run", sel=True); r_toggle(L, C1, y, True, sel=True); note(L, C1 - 12, ys(11) + 20, "toggle on + selected")
    y = R(12, "Engine", dis=True); r_toggle(L, C1, y, True, dis=True); note(L, C1 - 12, ys(12) + 20, "toggle disabled")
    # selectors + slider card
    yb = y0 + 40 * 13 + 8 + 36
    title(L, C1, yb - 6, "Selector, segmented, slider")
    card(L, C1, yb, PW, 40 * 8 + 8)
    def R2(i, text, **kw): return row_base(L, C1, yb + 4 - Y_LIST, i, text, **kw)
    y2 = lambda i: yb + 4 + i * 40
    y = R2(0, "Weather"); r_choice(L, C1, y, "Overcast"); note(L, C1 - 12, y2(0) + 20, "selector default")
    y = R2(1, "Weather", sel=True); r_choice(L, C1, y, "Overcast", sel=True); note(L, C1 - 12, y2(1) + 20, "selector selected")
    y = R2(2, "Weather", sel=True, pressed=True); r_choice(L, C1, y, "Rain", sel=True, pressed="r"); note(L, C1 - 12, y2(2) + 20, "Right pressed")
    y = R2(3, "Weather", dis=True); r_choice(L, C1, y, "Overcast", dis=True); note(L, C1 - 12, y2(3) + 20, "selector disabled")
    y = R2(4, "Give to"); r_segment(L, C1, y, ["On me", "On floor"], 0); note(L, C1 - 12, y2(4) + 20, "segmented (2-3 options)")
    y = R2(5, "Wanted level", right_w=130); r_slider(L, C1, y, 2, 5, "2", ticks=5); note(L, C1 - 12, y2(5) + 20, "slider default")
    y = R2(6, "Wanted level", sel=True, right_w=130); r_slider(L, C1, y, 2, 5, "2", sel=True, ticks=5); note(L, C1 - 12, y2(6) + 20, "slider selected")
    y = R2(7, "Wanted level", sel=True, right_w=130, pressed=True); r_slider(L, C1, y, 3, 5, "3", sel=True, active=True, ticks=5); note(L, C1 - 12, y2(7) + 20, "slider active")
    # ---- column 2: search, footers, hints ----
    title(L, C2, y0 - 4, "Search field (live on searchable pages)")
    card(L, C2, y0, PW, 40 * 4 + 8)
    def S(i, q, st): search_field(L, C2, y0 + 4 - Y_LIST + i * 40, q, st)
    S(0, "", "empty"); note(L, C2 - 12, y0 + 24, "empty, placeholder")
    S(1, "mar", "text"); note(L, C2 - 12, y0 + 64, "has text")
    S(2, "mar", "typed"); note(L, C2 - 12, y0 + 104, "just typed (600 ms)")
    S(3, "Marathon Runner Mar", "text"); note(L, C2 - 12, y0 + 144, "long text")
    yf = y0 + 40 * 4 + 8 + 36
    title(L, C2, yf - 6, "Footer status line")
    kinds = [("help", "Hold Left or Right to step the value; it repeats faster the longer you hold.", None, 1, "help (idle)"),
             ("ok", "Ped model set to Marathon Runner.", None, 1, "success"),
             ("warn", "Unavailable: no player yet. Load into the world first.", .70, 1, "warning (dimmed row)"),
             ("error", "Not done: no open water within 40 m of you, so the boat was not spawned.", .45, 1, "error, 10 s countdown"),
             ("error", "Not done: no open water within 40 m of you, so the boat was not spawned.", .02, .35, "error, last 500 ms fade"),
             ("work", "Applying ped model...", None, 1, "working (pulses)")]
    card(L, C2, yf, PW, 64 * 6 + 8)
    for i, (k, t_, pr, fd, nt) in enumerate(kinds):
        oyy = yf + 4 - Y_FOOT + i * 64
        footer(L, C2, oyy, k, t_, progress=pr, fade=fd)
        note(L, C2 - 12, yf + 4 + i * 64 + 32, nt)
    yh = yf + 64 * 6 + 8 + 36
    title(L, C2, yh - 6, "Hint bar (follows the last device used)")
    card(L, C2, yh, PW, 36 * 4 + 8)
    for i, (kd, md, nt) in enumerate([("kb", "list", "keyboard, list"), ("kb", "search", "keyboard, searchable page"), ("pad", "list", "pad, list"), ("pad", "slider", "pad, slider")]):
        hint_bar(L, C2, yh + 4 - Y_HINT + i * 36, kd, md); note(L, C2 - 12, yh + 4 + i * 36 + 18, nt)
    # ---- column 3: tabs, icons, brand, palette ----
    title(L, C3, y0 - 4, "Tab strip")
    card(L, C3, y0, PW, 52 * 2 + 8)
    tab_strip(L, C3, y0 + 4 - Y_TABS, 1); tab_strip(L, C3, y0 + 4 + 52 - Y_TABS, 6, disabled=(5,)); note(L, C3 - 12, y0 + 30, "tab current"); note(L, C3 - 12, y0 + 82, "Aircraft off")
    yi = y0 + 52 * 2 + 8 + 36
    title(L, C3, yi - 6, "Icons (24 px cell), brand")
    card(L, C3, yi, PW, 150)
    for i, nm in enumerate(TABS):
        cx = C3 + 30 + 52 * i
        icon(L, nm, cx, yi + 28, P["text"]); icon(L, nm, cx, yi + 66, P["ecto"])
        L.text(cx - tw(FONTS.get(F_REG, 12), TABNAMES[i]) / 2, yi + 98, TABNAMES[i], FONTS.get(F_REG, 12), P["text2"])
    ghost(L, C3 + 26, yi + 108, P["text"], P["head_bot"], 1.15); ghost(L, C3 + 62, yi + 108, A(P["ecto"], .45), P["black"], 1.15)
    wx, base = C3 + 108, yi + 134
    for i, ch in enumerate("GHST"):
        x = wx + sum(tw(display(), c_) + 5 for c_ in "GHST"[:i])
        L.text(x, base, ch, display(), P["text"], clip=(yi, base - 9)); L.text(x, base, ch, display(), P["ecto"], shadow=False, clip=(base - 9, base + 12), dx=3)
    L.text(C3 + 270, yi + 120, "wordmark: top in bone,", label(), P["text2"]); L.text(C3 + 270, yi + 142, "last 9 px in ecto, +3 px x", label(), P["text2"])
    yp = yi + 150 + 36
    title(L, C3, yp - 6, "Palette")
    sw = [("ink", "#0A1018", "panel backing, a .90"), ("ink deep", "#070C13", "footer, hint bar, a .94"), ("raised", "#121B28", "search, segmented"),
          ("edge", "#2B3A4F", "panel + dividers"), ("stroke", "#6E839D", "control outlines"), ("bone", "#E8F0F8", "text"),
          ("mist", "#A8B8CA", "text, secondary"), ("fog", "#8497AD", "text, disabled"), ("ecto", "#6FF2DE", "accent, focus, on"),
          ("sodium", "#FFB84D", "match, warning"), ("signal", "#FF6B7A", "error"), ("off track", "#33445B", "toggle off")]
    card(L, C3, yp, PW, 30 * len(sw) + 12)
    for i, (nm, hx_, role) in enumerate(sw):
        yy = yp + 8 + 30 * i
        L.rrect(C3 + 16, yy + 2, 24, 22, 5, fill=hx(hx_), outline=A(P["white"], .35), t=1)
        L.text(C3 + 52, yy + 19, nm, label(), P["text"]); L.text(C3 + 140, yy + 19, hx_, label(), P["text2"]); L.text(C3 + 226, yy + 19, role, help_(), P["text2"])

def compose(bg, draw_fn, ox, oy, **kw):
    L = Layer(); draw_fn(L, ox, oy, **kw)
    out = bg.copy(); out.alpha_composite(L.to_image()); return out.convert("RGB")

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    ox, oy = 1920 - 40 - PW, 40
    bg1 = make_bg("sunset", 7)
    compose(bg1, player_screen, ox, oy).save(os.path.join(out, "ui-v0.3-mockup.png"))
    bg2 = make_bg("night", 11)
    compose(bg2, character_screen, ox, oy, query="mar", state="text").save(os.path.join(out, "ui-v0.3-mockup-character.png"))
    compose(bg2, character_screen, ox, oy, query="mar", empty=False, state="typed").save(os.path.join(out, "ui-v0.3-mockup-character-typing.png"))
    compose(bg2, character_screen, ox, oy, query="xyzq", empty=True).save(os.path.join(out, "ui-v0.3-mockup-character-empty.png"))
    compose(bg1, weapons_screen, ox, oy).save(os.path.join(out, "ui-v0.3-mockup-weapons.png"))
    bg3 = make_bg("night", 3).filter(ImageFilter.GaussianBlur(10))
    compose(bg3, states_screen, 0, 0).save(os.path.join(out, "ui-v0.3-states.png"))
    print("done")
