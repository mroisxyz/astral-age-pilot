#!/usr/bin/env python3
"""make_video.py - renders the "Astral Age" pilot.

A 48 second vertical (1080x1920) pilot for an 80s New Age space-magic
fantasy series: a hooded wanderer meets a rune gate, crosses a nebula and
returns changed.  Every visual is drawn procedurally with Pillow and every
sound is synthesised with the standard library; nothing is sampled,
borrowed or generated from any trained model.  The frames are streamed
into ffmpeg, muxed with the synthesised soundtrack and written as
video.mp4 (H.264 + AAC).

Run:  python3 make_video.py
Requires: Pillow, and ffmpeg with libx264 on PATH.
"""

import array
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import wave

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 24
DUR = 48.0
FRAMES = int(round(FPS * DUR))
SEED = 1987
SHOTS = 8
SHOT = DUR / SHOTS
FADE = 0.7

ROOT = os.path.dirname(os.path.abspath(__file__))

NIGHT_TOP = (12, 6, 34)
NIGHT_BOT = (34, 10, 60)
MAGENTA = (255, 45, 149)
CYAN = (53, 230, 255)
GOLD = (255, 207, 107)
VIOLET = (122, 60, 255)
CREAM = (255, 236, 190)

FONT_SERIF = 'C:/Windows/Fonts/georgiab.ttf'
FONT_SANS = 'C:/Windows/Fonts/arialbd.ttf'


# ---------------------------------------------------------------- helpers

def vgrad(top, bottom, size):
    w, h = size
    g = Image.new('RGB', (1, h))
    px = g.load()
    for y in range(h):
        f = y / max(1, h - 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * f) for i in range(3))
    return g.resize((w, h), Image.BILINEAR)


def radial(size, color, power=2.0):
    g = Image.radial_gradient('L').resize((size, size), Image.BICUBIC)
    a = g.point(lambda v: int(255 * (1 - v / 255.0) ** power))
    img = Image.new('RGBA', (size, size), color + (0,))
    img.putalpha(a)
    return img


def paste(base, sprite, cx, cy, scale=1.0, alpha=1.0):
    sp = sprite
    if scale != 1.0:
        sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.LANCZOS)
    if alpha < 1.0:
        sp = sp.copy()
        r, g, b, a = sp.split()
        sp = Image.merge('RGBA', (r, g, b, a.point(lambda v: int(v * alpha))))
    base.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)))
    return base


def star_field(n, seed):
    r = random.Random(seed)
    return [(r.uniform(0, W), r.uniform(0, H), r.uniform(0.5, 1.9),
             r.uniform(0, math.tau), r.uniform(0.4, 1.0)) for _ in range(n)]


def draw_stars(d, stars, t, speed=1.0, color=(230, 240, 255), drift=0.0):
    for x, y, rad, ph, br in stars:
        b = br * (0.55 + 0.45 * math.sin(t * speed * 2.1 + ph))
        a = int(90 + 165 * b)
        rr = rad * (0.8 + 0.4 * b)
        yy = (y + drift) % H
        d.ellipse([x - rr, yy - rr, x + rr, yy + rr], fill=color + (a,))
        if rad > 1.5:
            fl = rr * 4.5
            d.line([x - fl, yy, x + fl, yy], fill=color + (int(a * 0.45),), width=1)
            d.line([x, yy - fl, x, yy + fl], fill=color + (int(a * 0.45),), width=1)


def nebula_plate(seed, colors, top=NIGHT_TOP, bot=NIGHT_BOT):
    r = random.Random(seed)
    plate = vgrad(top, bot, (W, H)).convert('RGBA')
    small = Image.new('RGB', (W // 4, H // 4), (0, 0, 0))
    d = ImageDraw.Draw(small)
    for _ in range(20):
        c = r.choice(colors)
        x = r.uniform(0, W // 4)
        y = r.uniform(0, H // 4)
        rad = r.uniform(30, 150)
        d.ellipse([x - rad, y - rad * 1.5, x + rad, y + rad * 1.5],
                  fill=tuple(int(v * 0.42) for v in c))
    small = small.filter(ImageFilter.GaussianBlur(36)).resize((W, H), Image.BICUBIC)
    plate = ImageChops.screen(plate.convert('RGB'), small)
    return ImageEnhance.Brightness(plate).enhance(1.12).convert('RGBA')


_PLATES = {}


def plate(key, seed, colors, top=NIGHT_TOP, bot=NIGHT_BOT):
    if key not in _PLATES:
        _PLATES[key] = nebula_plate(seed, colors, top, bot)
    return _PLATES[key].copy()


# ---------------------------------------------------------------- sprites

def planet_sprite(size=760, base=(96, 40, 150), ring_col=(120, 200, 255), hi=(255, 170, 90)):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    ring = Image.new('RGBA', (int(size * 1.7), int(size * 0.8)), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    for k, alpha in ((0, 110), (12, 70), (-16, 60)):
        rd.ellipse([16, ring.height * 0.32 + k, ring.width - 16, ring.height * 0.68 + k],
                   outline=ring_col + (alpha,), width=12)
    img.alpha_composite(ring, (int(size * 0.5 - ring.width * 0.5), int(size * 0.5 - ring.height * 0.5)))

    body = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.ellipse([0, 0, size - 1, size - 1], fill=base + (255,))
    r = random.Random(SEED + 77)
    for i in range(10):
        y = size * 0.08 + i * size * 0.085
        bd.ellipse([-size * 0.15, y, size * 1.15, y + size * 0.07], fill=tuple(int(c * 0.75) for c in base) + (90,))
        bd.ellipse([-size * 0.15, y + size * 0.03, size * 1.15, y + size * 0.055],
                   fill=tuple(min(255, int(c * 1.3)) for c in hi) + (40,))
    mask = Image.new('L', (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    shade = Image.radial_gradient('L').resize((size, size), Image.BICUBIC)
    dark = Image.new('RGBA', (size, size), (2, 0, 10, 0))
    dark.putalpha(ImageChops.multiply(shade.point(lambda v: int(v * 0.9)), mask))
    body.alpha_composite(dark)
    hl = radial(int(size * 0.9), hi, 2.6)
    hl.putalpha(ImageChops.multiply(hl.split()[3], mask))
    body.alpha_composite(hl, (int(-size * 0.18), int(-size * 0.22)))
    bd2 = ImageDraw.Draw(body)
    bd2.arc([2, 2, size - 3, size - 3], 120, 300, fill=(200, 240, 255, 120), width=4)
    img.alpha_composite(body)

    front = ring.crop((0, ring.height // 2, ring.width, ring.height))
    img.alpha_composite(front, (int(size * 0.5 - ring.width * 0.5), int(size * 0.5)))
    return img


def sun_sprite(size=700, top=(255, 214, 120), bottom=(255, 60, 140)):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    grad = vgrad(top, bottom, (size, size))
    mask = Image.new('L', (size, size), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([0, 0, size - 1, size - 1], fill=255)
    for i in range(8):
        y = size * 0.52 + i * size * 0.06
        md.rectangle([0, y, size, y + size * 0.016 + i * size * 0.005], fill=0)
    img.paste(grad, (0, 0), mask)
    glow = radial(int(size * 1.5), (255, 120, 180), 2.4)
    out = Image.new('RGBA', (int(size * 1.5), int(size * 1.5)), (0, 0, 0, 0))
    out.alpha_composite(glow, (0, 0))
    out.alpha_composite(img, (int((out.width - size) / 2), int((out.height - size) / 2)))
    return out


def rune_ring(radius, color=GOLD, count=24, seed=5):
    size = int(radius * 2.6)
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2.0
    rnd = random.Random(seed)
    for k in range(3):
        rr = radius + k * 18
        d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=color + (150 - k * 35,), width=2)
    for _ in range(count):
        a = rnd.uniform(0, math.tau)
        ca, sa = math.cos(a), math.sin(a)
        x, y = c + radius * ca, c + radius * sa
        d.line([x - ca * 10, y - sa * 10, x + ca * 10, y + sa * 10], fill=color + (220,), width=3)
        kind = rnd.randint(0, 2)
        if kind == 0:
            d.line([x - sa * 8, y + ca * 8, x + sa * 8, y - ca * 8], fill=color + (170,), width=2)
        elif kind == 1:
            d.arc([x - 9, y - 9, x + 9, y + 9], rnd.randint(0, 180), rnd.randint(180, 380),
                  fill=color + (170,), width=2)
        else:
            d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=color + (170,), width=2)
    return img


def figure_sprite(height=900, rim=CYAN, eye=CYAN, staff=True):
    w = int(height * 0.60)
    hh = int(height * 1.05)
    img = Image.new('RGBA', (w, hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = w / 2.0
    robe = [(cx - 0.09 * w, 0.34 * hh), (cx - 0.20 * w, 0.55 * hh),
            (cx - 0.28 * w, 0.97 * hh), (cx - 0.16 * w, 0.93 * hh),
            (cx - 0.06 * w, 0.97 * hh), (cx + 0.04 * w, 0.93 * hh),
            (cx + 0.14 * w, 0.97 * hh), (cx + 0.26 * w, 0.94 * hh),
            (cx + 0.19 * w, 0.55 * hh), (cx + 0.09 * w, 0.34 * hh)]
    hood = [(cx + 0.09 * w, 0.34 * hh), (cx + 0.13 * w, 0.20 * hh),
            (cx + 0.05 * w, 0.10 * hh), (cx - 0.05 * w, 0.10 * hh),
            (cx - 0.13 * w, 0.20 * hh), (cx - 0.09 * w, 0.34 * hh)]
    d.polygon(robe, fill=(14, 8, 26, 255), outline=rim + (170,), width=3)
    d.polygon(hood, fill=(14, 8, 26, 255), outline=rim + (170,), width=3)
    d.ellipse([cx - 0.06 * w, 0.17 * hh, cx + 0.06 * w, 0.29 * hh], fill=(4, 2, 10, 255))
    for sx in (-1, 1):
        ex = cx + sx * 0.025 * w
        ey = 0.235 * hh
        d.ellipse([ex - 4, ey - 3, ex + 4, ey + 3], fill=eye + (255,))
    d.line([cx, 0.37 * hh, cx, 0.72 * hh], fill=rim + (90,), width=2)
    d.arc([cx - 0.05 * w, 0.42 * hh, cx + 0.05 * w, 0.52 * hh], 200, 340, fill=rim + (120,), width=2)
    if staff:
        sx = cx + 0.30 * w
        d.line([sx, 0.18 * hh, sx - 0.02 * w, 0.96 * hh], fill=(60, 46, 80, 255), width=7)
        orb = radial(int(0.16 * hh), (255, 220, 150), 1.6)
        img.alpha_composite(orb, (int(sx - orb.width / 2), int(0.12 * hh - orb.height / 2)))
        d.ellipse([sx - 7, 0.12 * hh - 7, sx + 7, 0.12 * hh + 7], fill=(255, 245, 220, 255))
    out = Image.new('RGBA', img.size, (0, 0, 0, 0))
    g = radial(int(w * 0.95), rim, 2.4)
    out.alpha_composite(g, (int(cx - g.width / 2), int(0.42 * hh - g.height / 2)))
    out.alpha_composite(img)
    return out


def crystal_sprite(seed, height=420, color=CYAN):
    r = random.Random(seed)
    w = int(height * 0.5)
    img = Image.new('RGBA', (w, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(4):
        x = r.uniform(0.25, 0.75) * w
        top = r.uniform(0, 0.25) * height
        bot = r.uniform(0.7, 1.0) * height
        wid = r.uniform(0.05, 0.13) * w
        d.polygon([(x, top), (x + wid, top + 0.25 * height), (x, bot), (x - wid, top + 0.25 * height)],
                  fill=color + (70,), outline=color + (200,))
    glow = radial(w, color, 2.0)
    out = Image.new('RGBA', (w, height), (0, 0, 0, 0))
    out.alpha_composite(glow, (0, int(height * 0.3)), )
    out.alpha_composite(img)
    return out


# ---------------------------------------------------------------- title

def title_layer(text, size, color=CREAM, spacing=1.0):
    f = ImageFont.truetype(FONT_SERIF, size)
    spaced = (' ' * max(1, int(round(spacing * 2)))).join(text)
    layer = Image.new('RGBA', (W, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    tw = d.textlength(spaced, font=f)
    d.text(((W - tw) / 2, 110), spaced, font=f, fill=color + (255,))
    glow = layer.filter(ImageFilter.GaussianBlur(14))
    r, g, b, a = glow.split()
    glow = Image.merge('RGBA', (r.point(lambda v: 255), g.point(lambda v: int(v * 0.6)),
                               b.point(lambda v: int(v * 0.7)), a))
    return layer, glow


TITLE, TITLE_GLOW = title_layer('ASTRAL AGE', 116)
SUB, SUB_GLOW = title_layer('THE  STAR  GATE', 48, (200, 240, 255), 0.2)


def fade(img, a):
    black = Image.new('RGBA', img.size, (0, 0, 0, 255))
    return Image.blend(black, img, max(0.0, min(1.0, a)))


# ---------------------------------------------------------------- scenes

STARS_FAR = star_field(260, SEED + 1)
STARS_NEAR = star_field(70, SEED + 2)
PLANET = planet_sprite()
SUN = sun_sprite()
FIGURE = figure_sprite(900)
RUNE = rune_ring(300)
RUNE_BIG = rune_ring(420, CYAN, 30, 9)


def shot_sun(t, u):
    frame = plate('sun', SEED + 11, [MAGENTA, VIOLET, CYAN])
    d = ImageDraw.Draw(frame)
    draw_stars(d, STARS_FAR, t, 0.6)
    grid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    horizon = int(H * 0.70)
    for i in range(-14, 15):
        x = W / 2 + i * 74
        gd.line([(W / 2, horizon), (x, H)], fill=MAGENTA + (70,), width=2)
    off = (t * 0.35) % 1.0
    for k in range(14):
        f = (k + off) / 14
        y = horizon + (H - horizon) * (f ** 2.4)
        gd.line([(0, y), (W, y)], fill=MAGENTA + (int(25 + 110 * f),), width=2)
    frame.alpha_composite(grid)
    rise = 0.72 * H + 0.20 * H * (1 - min(1, u * 1.15))
    paste(frame, SUN, W / 2, rise, scale=1.05 + 0.08 * u)
    paste(frame, PLANET, W * 0.79, H * 0.15, scale=0.38)
    paste(frame, FIGURE, W * 0.5, H * 0.795, scale=0.58)
    if u > 0.12:
        a = min(1.0, (u - 0.12) / 0.3)
        frame.alpha_composite(TITLE_GLOW, (0, int(H * 0.30)), )
        paste(frame, TITLE, W / 2, H * 0.30 + 150, alpha=a)
        paste(frame, SUB, W / 2, H * 0.30 + 250, alpha=a * 0.9)
    return frame


def shot_portal(t, u):
    frame = plate('portal', SEED + 12, [VIOLET, CYAN, MAGENTA], (4, 2, 14), (18, 6, 34))
    d = ImageDraw.Draw(frame)
    draw_stars(d, STARS_FAR, t, 0.8)
    sc = 0.55 + 0.45 * min(1, u * 1.4)
    cy = H * 0.34
    paste(frame, radial(int(600 * sc), MAGENTA, 2.2), W / 2, cy,
          alpha=0.45 + 0.2 * math.sin(t * 3))
    paste(frame, radial(int(300 * sc), CYAN, 1.6), W / 2, cy,
          alpha=0.30 + 0.15 * math.sin(t * 3 + 1))
    beam = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    bd.polygon([(W / 2 - 60 * sc, cy), (W / 2 + 60 * sc, cy),
                (W / 2 + 280, H * 0.90), (W / 2 - 280, H * 0.90)], fill=CYAN + (34,))
    beam = beam.filter(ImageFilter.GaussianBlur(30))
    frame.alpha_composite(beam)
    # the gate itself: a dark disc with a burning rim, so it reads as a doorway
    gate = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gate)
    gr = 250 * sc
    gd.ellipse([W / 2 - gr, cy - gr, W / 2 + gr, cy + gr], fill=(58, 12, 92, 170))
    for k in range(5):
        gd.ellipse([W / 2 - gr - k * 5, cy - gr - k * 5, W / 2 + gr + k * 5, cy + gr + k * 5],
                   outline=(255, 200, 120, 120 - k * 20), width=3)
    frame.alpha_composite(gate.filter(ImageFilter.GaussianBlur(1.5)))
    ring = RUNE.rotate(-t * 22, resample=Image.BICUBIC)
    paste(frame, ring, W / 2, cy, scale=sc)
    paste(frame, FIGURE, W / 2, H * 0.80, scale=0.62)
    r = random.Random(SEED + 3)
    for k in range(60):
        x = r.uniform(W * 0.15, W * 0.85)
        ph = r.uniform(0, math.tau)
        y = (r.uniform(0, H) - t * r.uniform(30, 90)) % H
        a = int(120 + 100 * math.sin(t * 2 + ph))
        rr = r.uniform(1.5, 4)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=GOLD + (max(30, a),))
    return frame


def shot_flight(t, u):
    frame = plate('flight', SEED + 13, [CYAN, VIOLET, MAGENTA], (2, 2, 12), (14, 6, 30))
    d = ImageDraw.Draw(frame)
    draw_stars(d, STARS_NEAR, t, 1.6, drift=-t * 420)
    paste(frame, PLANET, W * 0.15 + 160 * u, H * 0.30 - 40 * u, scale=1.05 + 0.1 * u)
    cr = crystal_sprite(SEED + 8, 460, CYAN)
    cr2 = crystal_sprite(SEED + 9, 380, MAGENTA)
    paste(frame, cr, W * 0.78, H * 0.62, scale=0.9 + 0.2 * u, alpha=0.85)
    paste(frame, cr2, W * 0.24, H * 0.78, scale=0.7 + 0.3 * u, alpha=0.8)
    comet = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(comet)
    x0 = W * (0.95 - 0.75 * u)
    y0 = H * (0.12 + 0.25 * u)
    for k in range(40):
        f = k / 39
        cd.ellipse([x0 + f * 260 - 3, y0 + f * 90 - 3, x0 + f * 260 + 3, y0 + f * 90 + 3],
                   fill=(255, 245, 220, int(220 * (1 - f))))
    frame.alpha_composite(comet.filter(ImageFilter.GaussianBlur(2)))
    paste(frame, radial(420, CYAN, 2.0), W * 0.5, H * 0.55, alpha=0.25 + 0.1 * math.sin(t * 2))
    return frame


def shot_close(t, u):
    frame = plate('close', SEED + 14, [VIOLET, MAGENTA], (6, 2, 18), (20, 6, 34))
    d = ImageDraw.Draw(frame)
    draw_stars(d, STARS_FAR, t, 0.5)
    paste(frame, radial(700, CYAN, 2.4), W * 0.5, H * 0.42, alpha=0.20 + 0.08 * math.sin(t * 2))
    bust_scale = 2.15
    Hs = FIGURE.height * bust_scale
    top = H * 0.40 - 0.23 * Hs
    paste(frame, FIGURE, W * 0.5, top + Hs / 2, scale=bust_scale)
    paste(frame, radial(240, GOLD, 1.4), W * 0.5 + 0.30 * FIGURE.width * bust_scale,
          top + 0.12 * Hs, alpha=0.6 + 0.3 * math.sin(t * 4))
    r = random.Random(SEED + 21)
    for k in range(26):
        x = r.uniform(0, W)
        y = r.uniform(0, H)
        rad = r.uniform(6, 26)
        a = int(50 + 40 * math.sin(t * 1.5 + k))
        d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=CYAN + (max(10, a),), width=2)
    return frame


def shot_ritual(t, u):
    frame = plate('ritual', SEED + 15, [MAGENTA, GOLD, VIOLET], (8, 2, 26), (30, 8, 40))
    d = ImageDraw.Draw(frame)
    draw_stars(d, STARS_FAR, t, 1.2)
    cx, cy = W / 2, H * 0.42
    rays = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for k in range(18):
        a = math.tau * k / 18 + t * 0.5
        rd.polygon([(cx, cy), (cx + math.cos(a - 0.02) * 1200, cy + math.sin(a - 0.02) * 1200),
                    (cx + math.cos(a + 0.02) * 1200, cy + math.sin(a + 0.02) * 1200)],
                   fill=GOLD + (34,))
    frame.alpha_composite(rays.filter(ImageFilter.GaussianBlur(6)))
    paste(frame, radial(620, MAGENTA, 2.0), cx, cy, alpha=0.5 + 0.2 * math.sin(t * 2.5))
    paste(frame, radial(240, (255, 250, 232), 1.2), cx, cy, alpha=0.9)
    paste(frame, RUNE_BIG.rotate(t * 60, resample=Image.BICUBIC), cx, cy, scale=0.9)
    paste(frame, RUNE.rotate(-t * 90, resample=Image.BICUBIC), cx, cy, scale=0.62)
    for k in range(8):
        a = math.tau * k / 8 + t * 1.3
        ox = cx + math.cos(a) * 300
        oy = cy + math.sin(a) * 170
        paste(frame, radial(110, CYAN, 1.5), ox, oy, alpha=0.85)
        d.ellipse([ox - 6, oy - 6, ox + 6, oy + 6], fill=(240, 255, 255, 240))
    paste(frame, FIGURE, W / 2, H * 0.82, scale=0.62)
    return frame


def shot_gateflare(t, u):
    frame = plate('flare', SEED + 17, [GOLD, MAGENTA, CYAN], (10, 3, 22), (30, 8, 40))
    d = ImageDraw.Draw(frame)
    draw_stars(d, STARS_FAR, t, 1.0)
    cx, cy = W / 2, H * 0.44
    paste(frame, radial(760, MAGENTA, 1.8), cx, cy, alpha=0.55 + 0.15 * math.sin(t * 2))
    paste(frame, radial(360, (255, 236, 190), 1.3), cx, cy, alpha=0.85)
    paste(frame, RUNE_BIG.rotate(40 + t * 80, resample=Image.BICUBIC), cx, cy, scale=2.0)
    paste(frame, RUNE.rotate(-20 - t * 120, resample=Image.BICUBIC), cx, cy, scale=1.3)
    for k in range(10):
        a = math.tau * k / 10 - t * 0.8
        rr = 330 + 40 * math.sin(t * 2 + k)
        ox = cx + math.cos(a) * rr
        oy = cy + math.sin(a) * rr * 0.62
        d.ellipse([ox - 4, oy - 4, ox + 4, oy + 4], fill=(255, 250, 235, 220))
    paste(frame, FIGURE, W / 2, H * 0.86, scale=0.46)
    return frame


def shot_return(t, u):
    frame = plate('return', SEED + 18, [MAGENTA, CYAN, VIOLET], (4, 2, 16), (20, 6, 34))
    d = ImageDraw.Draw(frame)
    draw_stars(d, STARS_NEAR, t, 1.2, drift=t * 260)
    paste(frame, radial(700, MAGENTA, 2.0), W * 0.55, H * 0.30, alpha=0.45)
    paste(frame, PLANET, W * 0.34, H * 0.80, scale=1.6)
    cr = crystal_sprite(SEED + 31, 520, MAGENTA)
    paste(frame, cr, W * 0.78, H * 0.38, scale=1.1, alpha=0.95)
    paste(frame, radial(260, CYAN, 1.8), W * 0.16, H * 0.20, alpha=0.65)
    for k in range(40):
        x = (k * 137 + t * 40) % W
        y = (k * 311 - t * 120) % H
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=GOLD + (150,))
    return frame


def shot_finale(t, u):
    frame = plate('finale', SEED + 16, [VIOLET, CYAN, MAGENTA], (3, 2, 12), (16, 6, 32))
    d = ImageDraw.Draw(frame)
    draw_stars(d, STARS_FAR, t, 0.7)
    paste(frame, PLANET, W * 0.22, H * 0.30, scale=0.40)
    cy = H * 0.46
    paste(frame, radial(560, CYAN, 2.2), W / 2, cy, alpha=0.35 + 0.15 * math.sin(t * 1.5))
    paste(frame, RUNE_BIG.rotate(t * 12, resample=Image.BICUBIC), W / 2, cy, scale=1.0)
    paste(frame, radial(260, (255, 240, 200), 1.6), W / 2, cy, alpha=0.55)
    paste(frame, FIGURE, W / 2, H * 0.80, scale=0.55)
    if u > 0.25:
        a = min(1.0, (u - 0.25) / 0.2)
        paste(frame, TITLE, W / 2, H * 0.13, alpha=a)
        paste(frame, SUB, W / 2, H * 0.175, alpha=a * 0.8)
    return frame


SCENES = [shot_sun, shot_portal, shot_flight, shot_close, shot_ritual,
          shot_gateflare, shot_return, shot_finale]


def render(i):
    tg = i / FPS
    si = min(SHOTS - 1, int(tg / SHOT))
    lt = tg - si * SHOT
    img = SCENES[si](lt, lt / SHOT)
    if si > 0 and lt < FADE:
        prev = SCENES[si - 1](SHOT + lt, 1.0)
        img = Image.blend(prev, img, lt / FADE)
    if tg < 1.0:
        img = fade(img, tg)
    if tg > DUR - 1.5:
        img = fade(img, (DUR - tg) / 1.5)
    return img.convert('RGB')


# ---------------------------------------------------------------- audio

SR = 44100


def synth_audio(path):
    n = int(SR * DUR)
    buf = array.array('d', bytes(8 * n))
    rnd = random.Random(SEED)
    chords = [(110.0, 164.81, 220.0, 261.63),
              (87.31, 130.81, 174.61, 220.0),
              (130.81, 196.0, 261.63, 329.63),
              (98.0, 146.83, 196.0, 246.94)]
    seg_len = DUR / SHOTS
    for sec in range(SHOTS):
        start = int(sec * seg_len * SR)
        end = min(n, int((sec + 1) * seg_len * SR))
        ch = chords[sec % 4]
        for idx, f in enumerate(ch):
            w = math.tau * f / SR
            amp = 0.040 if idx < 2 else 0.028
            vib = math.tau / (SR * (5.0 + idx))
            for i in range(end - start):
                buf[start + i] += amp * math.sin(w * i + 0.6 * math.sin(vib * i))
    # shimmering bells on the pentatonic scale
    for ev in range(30):
        t0 = rnd.uniform(0, DUR - 3)
        f = rnd.choice([440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5])
        s0 = int(t0 * SR)
        length = int(2.5 * SR)
        w = math.tau * f / SR
        for i in range(length):
            if s0 + i >= n:
                break
            env = math.exp(-i / (SR * 0.8))
            buf[s0 + i] += 0.075 * env * (math.sin(w * i) + 0.35 * math.sin(2 * w * i))
    # deep pulse under the whole piece
    for i in range(n):
        buf[i] += 0.030 * math.sin(math.tau * 55.0 * i / SR) * (0.6 + 0.4 * math.sin(math.tau * i / (SR * 2)))
    # riser into the finale
    s0 = int((DUR - 6) * SR)
    span = n - s0
    for i in range(span):
        env = (i / span) ** 2
        buf[s0 + i] += 0.05 * env * rnd.uniform(-1, 1)
    peak = max(1e-9, max(abs(v) for v in buf))
    gain = 0.85 / peak
    out = array.array('h')
    for i in range(n):
        v = buf[i] * gain
        v = math.tanh(v * 1.3)
        l = int(v * 30000)
        r = int((0.75 * v + 0.25 * (buf[i - 260] * gain if i >= 260 else 0.0)) * 30000)
        out.append(max(-32768, min(32767, l)))
        out.append(max(-32768, min(32767, r)))
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(out.tobytes())


# ---------------------------------------------------------------- encode

def ffmpeg_exe():
    p = shutil.which('ffmpeg')
    if not p:
        return 'ffmpeg'
    if p.startswith('/c/'):
        return 'C:/' + p[3:].replace('/', '/')
    if len(p) > 2 and p[2] == '/':
        return p[1].upper() + ':' + p[2:]
    return p


def main():
    tmp = tempfile.mkdtemp(prefix='astral-age-')
    audio = os.path.join(tmp, 'soundtrack.wav')
    print('synthesising the soundtrack ...', flush=True)
    synth_audio(audio)
    out = os.path.join(ROOT, 'video.mp4')
    cmd = [ffmpeg_exe(), '-y', '-loglevel', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H),
           '-r', str(FPS), '-i', '-', '-i', audio,
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(FRAMES):
            proc.stdin.write(render(i).tobytes())
            if i % 96 == 0:
                print('frame %d/%d' % (i, FRAMES), flush=True)
    finally:
        proc.stdin.close()
        rc = proc.wait()
    shutil.rmtree(tmp, ignore_errors=True)
    if rc != 0:
        sys.exit('ffmpeg failed with %d' % rc)
    print('wrote', out)


if __name__ == '__main__':
    main()
