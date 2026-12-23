"""Paints the skatepark behind Yuyu, pixel by pixel, in layers that skate.mjs moves things between:
the sky, clouds, the city, the park itself, and the light of the lamp that flickers.
Usage: python3 scripts/skatepark.py assets"""
import json, math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw

W, H, FLOOR = 720, 184, 150      # his wheels touch FLOOR
WALL = 92                        # top of the wall
rnd = random.Random(11)
OUT = Path(sys.argv[1])


def layer():
    """Starts a new transparent layer and draws on it from here on."""
    global im, d, px
    im = Image.new("RGBA", (W, H))
    d, px = ImageDraw.Draw(im), im.load()


def save(name, colors=64):
    im.quantize(colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(OUT / f"skatepark-{name}.png", optimize=True)


layer()
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def mix(under, color, t):
    """Color over what is there, which may be nothing yet."""
    a = under[3] / 255
    out = t + a * (1 - t)
    if out == 0:
        return (0, 0, 0, 0)
    return tuple(round((c * t + u * a * (1 - t)) / out) for u, c in zip(under[:3], color[:3])) + (round(out * 255),)



def glow(cx, cy, rx, ry, color, strength):
    """Light in dithered steps, as pixel art does it."""
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        for x in range(max(0, int(cx - rx)), min(W, int(cx + rx) + 1)):
            t = 1 - math.hypot((x - cx) / rx, (y - cy) / ry)
            if t > 0:
                step = int(t * 4 + BAYER[y % 4][x % 4] / 16) / 4
                px[x, y] = mix(px[x, y], color, step * strength)


# Sky, warmer towards the horizon
SKY = [rgb(c) for c in ("#0f0d24", "#17122f", "#211840", "#321d4c", "#4a2350", "#6a2a50")]
for y in range(WALL + 4):
    v = y / (WALL + 4) * (len(SKY) - 1)
    for x in range(W):
        i = int(v) + (v % 1 > (BAYER[y % 4][x % 4] + .5) / 16)
        px[x, y] = SKY[min(i, len(SKY) - 1)]
for _ in range(90):
    x, y = rnd.randrange(W), int(rnd.random() ** 1.6 * 58)
    px[x, y] = rgb(rnd.choice(("#8d86b8", "#5e578c", "#d9d4f0")))

# Moon
glow(336, 21, 44, 34, rgb("#7a6aa8"), .5)
d.ellipse((323, 8, 349, 34), fill=rgb("#efe6c8"))
for x, y, r in ((331, 16, 3), (341, 25, 2), (339, 14, 1), (330, 26, 1)):
    d.ellipse((x - r, y - r, x + r, y + r), fill=rgb("#d3c7a4"))

save("sky", 48)

# Clouds, on a strip that meets itself at the ends
layer()
for cx, cy, n in ((70, 34, 30), (250, 18, 40), (400, 46, 24), (560, 26, 36), (668, 48, 20)):
    for _ in range(n // 3):
        x, w, y = cx + rnd.randint(-n, n), rnd.randint(8, 22), cy + rnd.randint(-3, 3)
        for q in range(x - w, x + w):
            for k in range(3):
                if BAYER[(y + k) % 4][q % 4] > 3 or k == 1:
                    px[q % W, y + k] = rgb("#3b2c62" if k else "#54427f")
save("clouds", 8)

# Two rows of buildings
layer()
lit = []
def city(color, edge, low, high, wide, windows, chance):
    x = -rnd.randrange(8)
    while x < W:
        w, h = rnd.randint(*wide), rnd.randint(low, high)
        top = WALL - h
        d.rectangle((x, top, x + w - 1, WALL + 4), fill=rgb(color))
        d.line((x, top, x, WALL), fill=rgb(edge))
        d.line((x, top, x + w - 1, top), fill=rgb(edge))
        roof = rnd.random()
        if roof < .25:                                   # water tank
            d.rectangle((x + 5, top - 8, x + 12, top - 3), fill=rgb(color))
            d.line((x + 5, top - 9, x + 12, top - 9), fill=rgb(edge))
            for lx in (x + 6, x + 11):
                d.line((lx, top - 2, lx, top), fill=rgb(color))
        elif roof < .5:                                  # antenna
            d.line((x + w // 2, top - 11, x + w // 2, top), fill=rgb(edge))
            d.line((x + w // 2 - 2, top - 8, x + w // 2 + 2, top - 8), fill=rgb(edge))
        elif roof < .65:
            d.rectangle((x + w // 3, top - 4, x + w - 5, top), fill=rgb(color))
        for wy in range(top + 4, WALL - 2, 6):
            for wx in range(x + 4, x + w - 4, 5):
                if rnd.random() < chance:
                    d.rectangle((wx, wy, wx + 1, wy + 2), fill=rgb(rnd.choice(windows)))
                    if low < 20 and 0 < wx < W and wy < WALL - 18:
                        lit.append((wx, wy))
        x += w + rnd.choice((0, 0, 1, 3))


city("#2c1e4a", "#3d2a5e", 26, 62, (16, 34), ("#7a4c78", "#54407c"), .3)
city("#191231", "#2d2149", 10, 42, (22, 46), ("#f2c14e", "#e79a4a", "#ffe2a0", "#54407c"), .34)

# The railway, between the city and the park
d.rectangle((0, 76, W, 78), fill=rgb("#3a2f5c")); d.line((0, 75, W, 75), fill=rgb("#6a5c94")); d.line((0, 79, W, 79), fill=rgb("#1b1433"))
for x in range(20, W, 60):
    d.rectangle((x, 79, x + 5, WALL + 3), fill=rgb("#3a2f5c")); d.line((x, 79, x, WALL + 3), fill=rgb("#57497f"))
save("city", 48)

layer()
# Fence on the wall
for x in range(W):
    for y in range(WALL - 17, WALL):
        if (x + y) % 6 == 0 or (x - y) % 6 == 0:
            px[x, y] = mix(px[x, y], rgb("#8f88b4"), .34)
d.line((0, WALL - 18, W, WALL - 18), fill=rgb("#77709c"))
for x in range(14, W, 44):
    d.line((x, WALL - 20, x, WALL), fill=rgb("#8f88b4")); d.line((x + 1, WALL - 20, x + 1, WALL), fill=rgb("#4a4468"))

# The wall: concrete blocks, light enough for his dark clothes
BASE = rgb("#6d668c")
d.rectangle((0, WALL, W, FLOOR - 7), fill=BASE)
d.rectangle((0, WALL, W, WALL + 2), fill=rgb("#958eb4"))
d.line((0, WALL + 3, W, WALL + 3), fill=rgb("#4d4769"))
for r, y in enumerate(range(WALL + 4, FLOOR - 7, 12)):
    for x in range(-12 * (r % 2), W, 24):
        d.rectangle((x, y, x + 22, y + 10), fill=mix(BASE, rgb(rnd.choice(("#7c759c", "#625b80", "#6d668c"))), .6))
        d.line((x, y + 11, x + 23, y + 11), fill=rgb("#575073")); d.line((x + 23, y, x + 23, y + 11), fill=rgb("#575073"))
        if rnd.random() < .16:
            d.line((x + 6, y + 3, x + 9, y + 6), fill=rgb("#575073")); d.line((x + 9, y + 6, x + 8, y + 9), fill=rgb("#575073"))
for x in range(W):
    for k in range(6):
        if BAYER[k % 4][x % 4] < k * 3:
            px[x, FLOOR - 13 + k] = mix(px[x, FLOOR - 13 + k], rgb("#2c2744"), .45)

# Tags
def star(x, y, col):
    for dx, dy in ((0, -3), (0, -2), (-3, -1), (-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (3, -1), (-1, 0), (0, 0), (1, 0), (-2, 1), (-1, 1), (1, 1), (2, 1), (-2, 2), (2, 2)):
        px[x + dx, y + dy] = rgb(col)
for x, y, c in ((330, 110, "#4fc3b5"), (400, 118, "#f2c14e"), (500, 116, "#4fc3b5"), (206, 108, "#ff6b76"), (612, 110, "#f2c14e")):
    star(x, y, c)
def scribble(x, y, col):
    pts = [(x + i * 2, y + round(math.sin(i * 1.3) * 5)) for i in range(16)]
    d.line(pts, fill=rgb(col), width=2)
for x, c, e in ((262, "#d9d2ea", "#d62839"), (283, "#f2c14e", "#2b2858")):        # posters
    d.rectangle((x, 104, x + 15, 125), fill=rgb(c)); d.rectangle((x + 2, 107, x + 13, 115), fill=rgb(e))
    d.line((x + 2, 118, x + 13, 118), fill=rgb("#4d4769")); d.line((x + 2, 121, x + 9, 121), fill=rgb("#4d4769"))
    px[x + 15, 125] = BASE
scribble(150, 116, "#4fc3b5"); scribble(352, 118, "#ff6b76"); scribble(222, 122, "#f2c14e")

# The ground
G0 = FLOOR - 7
for y in range(G0, H):
    t = (y - G0) / (H - G0)
    for x in range(W):
        px[x, y] = mix(rgb("#57506f"), rgb("#2f2a45"), min(1, max(0, int(t * 7 + BAYER[y % 4][x % 4] / 16) / 7)))
d.line((0, G0, W, G0), fill=rgb("#2c2744"))
for i in range(-14, 30):                                 # joints, in perspective
    a, b = 360 + (i - 7) * 56, 360 + (i - 7) * 84
    d.line((a, G0 + 1, b, H), fill=rgb("#3c3655"))
for y in (G0 + 14, H - 5):
    d.line((0, y, W, y), fill=rgb("#3c3655"))
for _ in range(120):
    x, y = rnd.randrange(W), rnd.randrange(G0 + 2, H)
    px[x, y] = rgb(rnd.choice(("#6a6386", "#3c3655")))
for cx, cy, rx in ((250, 174, 34), (590, 176, 24)):      # puddles
    for y in range(cy - 4, cy + 5):
        half = int(rx * math.sqrt(max(0, 1 - ((y - cy) / 4.5) ** 2)))
        d.line((cx - half, y, cx + half, y), fill=rgb("#2b2858"))
    d.line((cx - rx // 2, cy - 2, cx, cy - 2), fill=rgb("#7d78c0")); d.line((cx - 4, cy + 1, cx + rx // 2, cy + 1), fill=rgb("#4c4788"))

# Quarter pipes at both ends, with the curve that yuyu-skate.py rides
RUN = json.loads((OUT / "yuyu-skate-run.json").read_text())
TOE, LIP, RISE = (RUN["ramp"][k] for k in ("toe", "lip", "height"))
def ramp(place):
    base = FLOOR + 1
    for i in range(TOE):
        x = place(i)
        t = min(1, (TOE - i) / (TOE - LIP))
        top = base - round(RISE * (1 - math.sqrt(1 - t * t)))
        for y in (base + 1, base + 2):
            px[x, y] = mix(px[x, y], rgb("#15102a"), .5)
        if top >= base:
            continue
        d.line((x, top, x, base), fill=rgb("#8a5a3c"))
        if i % 14 == 5 and base - top > 8:
            d.line((x, top + 5, x, base - 1), fill=rgb("#6b4430"))
        d.line((x, top, x, min(base, top + 2)), fill=rgb("#d9a066"))
        if base - top > 4:
            px[x, top + 3] = rgb("#4c2f28")
    a, b = sorted((place(0), place(LIP - 1)))
    d.rectangle((a, base - RISE, b, base - RISE + 2), fill=rgb("#b8b2d0"))
    lip = place(LIP)
    d.rectangle((lip - 1, base - RISE - 1, lip + 1, base - RISE + 1), fill=rgb("#ffffff"))
    star(place(15), base - 20, "#ff4d5e")
ramp(lambda i: i)
ramp(lambda i: W - 1 - i)

# Bench, bin, plants
d.rectangle((548, 131, 588, 133), fill=rgb("#c07a4a")); d.line((548, 134, 588, 134), fill=rgb("#6b4430"))
for x in (553, 581):
    d.rectangle((x, 135, x + 2, 144), fill=rgb("#2c2744"))
d.rectangle((561, 122, 577, 130), fill=rgb("#d62839")); d.rectangle((561, 122, 577, 123), fill=rgb("#ff6b76"))   # a boombox
for x in (565, 573):
    d.ellipse((x - 2, 125, x + 2, 129), fill=rgb("#231a3c")); px[x, 127] = rgb("#f2c14e")
d.line((563, 120, 575, 120), fill=rgb("#231a3c"))
d.rectangle((236, 127, 248, 144), fill=rgb("#3f6f6a")); d.rectangle((235, 125, 249, 127), fill=rgb("#5fa39a"))
for x in (239, 242, 245):
    d.line((x, 130, x, 142), fill=rgb("#2c4f50"))
# A vending machine, lit from inside
glow(460, 128, 34, 34, rgb("#7fe0d4"), .3)
d.rectangle((446, 100, 473, 145), fill=rgb("#231a3c")); d.rectangle((447, 101, 472, 143), fill=rgb("#d62839")); d.line((447, 101, 447, 143), fill=rgb("#ff6b76"))
d.rectangle((450, 104, 464, 134), fill=rgb("#bff3ea"))
for r_ in range(4):
    for c in range(4):
        d.rectangle((451 + c * 4 - (c > 2), 106 + r_ * 7, 452 + c * 4 - (c > 2), 109 + r_ * 7), fill=rgb(rnd.choice(("#d62839", "#f2c14e", "#3f6f6a", "#405c98"))))
    d.line((450, 111 + r_ * 7, 464, 111 + r_ * 7), fill=rgb("#6db5aa"))
d.rectangle((467, 106, 470, 112), fill=rgb("#f2c14e")); d.rectangle((467, 115, 470, 122), fill=rgb("#8e1e2a")); d.rectangle((450, 137, 464, 141), fill=rgb("#5a1820"))
for bx, n in ((112, 13), (500, 15), (636, 9)):
    for _ in range(n * 7):
        a, r = rnd.random() * math.pi, rnd.random() * n * .8
        x, y = int(bx + math.cos(a) * r * 1.2), int(143 - math.sin(a) * r)
        d.rectangle((x, y, x + 1, y + 1), fill=rgb(rnd.choice(("#2f6b45", "#3a7d50", "#25543a", "#5a9d62"))))

# Lamps
def light(x):
    glow(x + 13, 146, 58, 15, rgb("#ffd98a"), .42)
    glow(x + 13, 56, 24, 22, rgb("#ffd98a"), .55)
    glow(x + 13, 106, 34, 46, rgb("#ffd98a"), .2)
light(132)
for x in (132, 482):
    d.rectangle((x, 46, x + 1, 145), fill=rgb("#231a3c")); d.line((x + 2, 46, x + 2, 145), fill=rgb("#5a5278"))
    d.rectangle((x - 1, 141, x + 3, 146), fill=rgb("#231a3c"))
    d.line((x, 45, x + 12, 45), fill=rgb("#231a3c")); d.line((x, 44, x + 12, 44), fill=rgb("#5a5278"))
    d.rectangle((x + 8, 46, x + 18, 48), fill=rgb("#231a3c")); d.rectangle((x + 9, 49, x + 17, 50), fill=rgb("#fff3cf" if x < 300 else "#8a7f9c"))
save("park", 128)

layer()
light(482)
d.rectangle((491, 49, 499, 50), fill=rgb("#fff3cf"))
for box in ((482, 46, 484, 145), (481, 141, 485, 146), (482, 44, 494, 45), (490, 46, 500, 48)):
    d.rectangle(box, fill=(0, 0, 0, 0))      # the post stays in front of its own light
save("lamp", 24)

rnd.shuffle(lit)
(OUT / "skatepark.json").write_text(json.dumps({"width": W, "height": H, "floor": FLOOR, "windows": lit[:36]}) + "\n")
