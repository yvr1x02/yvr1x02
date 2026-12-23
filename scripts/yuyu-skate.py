"""Draws Yuyu skating: a small pixel-art puppet (his own head and hoodie, jointed arms and legs, a
board that turns in 3D) posed by keyframes at 20 fps, with dust, sparks and speed lines.
Usage: python3 scripts/yuyu-skate.py <buddy.png> <out-dir> [--gifs <dir>]   (buddy.png: NockDock's sheet)

Writes yuyu-skate.png/json (one animation per row) and yuyu-skate-run.png/json (the session
the README plays, as a grid, with where he is at every frame)."""
import json, math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image

SRC, OUT = sys.argv[1], Path(sys.argv[2])
GIFS = Path(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[3] == "--gifs" else None
FPS = 20
FW, FH = 128, 112        # frame size: room behind him for dust, above him for air
BX = 64                  # the board's centre
GROUND = FH - 6          # wheels touch this row
DECK = GROUND - 8        # the deck's surface when the board is on the ground
RAIL = 15                # how high the grind rail lifts the board
CRUISE = 4.6             # sprite pixels per frame, when an animation plays on its own

O = (4, 6, 22, 255)
GRIP, GRIP_L = (44, 44, 54, 255), (72, 72, 84, 255)
WOOD, WOOD_D = (222, 178, 118, 255), (168, 124, 76, 255)
RED, RED_L, RED_D = (214, 40, 57, 255), (255, 107, 118, 255), (150, 28, 42, 255)
WHITE, BOLT = (246, 244, 238, 255), (170, 170, 178, 255)
METAL, METAL_L, METAL_D = (150, 152, 164, 255), (206, 208, 218, 255), (92, 94, 108, 255)
WHEEL, WHEEL_L, WHEEL_D = (236, 232, 220, 255), (255, 255, 250, 255), (176, 170, 156, 255)
SLEEVE = ((74, 74, 86, 255), (54, 54, 62, 255), (32, 32, 41, 255))   # light, base, shade
SLEEVE_FAR = ((56, 56, 66, 255), (40, 40, 48, 255), (26, 26, 34, 255))
PANTS = ((68, 70, 84, 255), (48, 49, 60, 255), (30, 30, 40, 255))
PANTS_FAR = ((54, 55, 67, 255), (38, 39, 48, 255), (25, 25, 34, 255))
SKIN, SKIN_D = (250, 211, 192, 255), (222, 148, 132, 255)
HAIR, HAIR_D = (215, 160, 92, 255), (176, 118, 76, 255)

YY, XX = np.mgrid[0:FH, 0:FW]
PX, PY = XX + 0.5, YY + 0.5


# --- pixels -----------------------------------------------------------------------
def over(dst, src):
    a = src[..., 3:4].astype(np.uint16)
    m = a[..., 0] > 0
    out = (src[..., :3].astype(np.uint16) * a + dst[..., :3].astype(np.uint16) * (255 - a)) // 255
    solid = dst[..., 3] > 0
    dst[m & solid, :3] = out[m & solid].astype(np.uint8)
    dst[m & ~solid] = src[m & ~solid]
    dst[m, 3] = np.maximum(dst[m, 3], src[m, 3])


def outlined(layer, color=O):
    m = layer[..., 3] > 0
    grow = np.zeros_like(m)
    grow[1:] |= m[:-1]; grow[:-1] |= m[1:]; grow[:, 1:] |= m[:, :-1]; grow[:, :-1] |= m[:, 1:]
    layer[grow & ~m] = color
    return layer


def epx(a):
    """Scale2x: doubles pixel art keeping its edges crisp, so that it rotates cleanly."""
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)))
    c, u, d, l, r = p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    eq = lambda s, t: (s == t).all(-1)
    out = np.repeat(np.repeat(c, 2, 0), 2, 1)
    for (oy, ox), s, t, n1, n2 in (((0, 0), u, l, r, d), ((0, 1), u, r, l, d), ((1, 0), d, l, r, u), ((1, 1), d, r, l, u)):
        m = eq(s, t) & ~eq(s, n1) & ~eq(t, n2)
        out[oy::2, ox::2][m] = s[m]
    return out


class Part:
    """A piece of the original sprite that turns around a pivot."""
    def __init__(self, art, pivot):
        self.big, self.pivot = epx(epx(epx(art))), pivot

    def draw(self, x, y, deg):
        a = math.radians(deg)
        dx, dy = PX - round(x), PY - round(y)
        u = dx * math.cos(a) + dy * math.sin(a) + self.pivot[0]
        v = -dx * math.sin(a) + dy * math.cos(a) + self.pivot[1]
        iu, iv = np.floor(u * 8).astype(int), np.floor(v * 8).astype(int)
        h, w = self.big.shape[:2]
        ok = (iu >= 0) & (iv >= 0) & (iu < w) & (iv < h)
        out = np.zeros((FH, FW, 4), np.uint8)
        out[ok] = self.big[iv[ok], iu[ok]]
        return out


class Upright(Part):
    """A piece that never turns: it slants a whole pixel at a time, so its drawing stays intact."""
    def __init__(self, art, pivot):
        self.art, self.pivot = art, pivot

    def draw(self, x, y, slant=0.0):
        out = np.zeros((FH, FW, 4), np.uint8)
        px, py = self.pivot
        for v, u in zip(*np.nonzero(self.art[..., 3])):
            X, Y = round(x) + u - px + round(slant * (py - v) / 16), round(y) + v - py
            if 0 <= X < FW and 0 <= Y < FH:
                out[Y, X] = self.art[v, u]
        return out


# --- Yuyu's own head and hoodie, cut from his idleSide frames -----------------------
sheet = np.array(Image.open(SRC).convert("RGBA"))


def cut_head(i, flutter):
    a = sheet[:, (8 + i) * 48:(9 + i) * 48].copy()
    a[35:] = 0
    a[32, :17] = 0; a[33, :20] = 0; a[34, :24] = 0; a[34, 31:] = 0; a[33, 32:] = 0
    # Locks at the back of the head, blown by the ride.
    for y, n in ((22 + flutter % 2, 2 + flutter % 3), (26 - flutter % 2, 3 - flutter % 2)):
        x = next(x for x in range(48) if a[y, x, 3])
        for k in range(n + 1):
            a[y, x - k] = O if k == n else (HAIR if k == 0 else HAIR_D)
            for yy in (y - 1, y + 1):
                if not a[yy, x - k, 3]:
                    a[yy, x - k] = O
    return Upright(a, (24, 35))


HEADS = [cut_head(0, k) for k in range(6)]
HAPPY = [cut_head(5, k) for k in range(6)]


def cut_torso():
    a = sheet[:, 8 * 48:9 * 48].copy()
    a[:32] = 0; a[51:] = 0
    a[32:35, 21:] = 0
    a[33:36, 19:30] = (22, 22, 30, 255)          # collar, behind the chin
    a[38:51, :20] = 0; a[38:51, 31:] = 0         # both arms go: they get joints
    for y in range(38, 51):
        a[y, 17:21] = SLEEVE_FAR[1] if y < 48 else SLEEVE_FAR[2]
        a[y, 16:18] = 0; a[y, 17] = O; a[y, 31] = O
    a[50, 17:32] = O
    return Upright(a, (24, 50))


TORSO = cut_torso()


def limb(points, r, tone, taper=0.0):
    """A sleeve or a trouser leg along the joints, lit from above left."""
    out = np.zeros((FH, FW, 4), np.uint8)
    best = np.full((FH, FW), 9.0)
    side = np.zeros((FH, FW))
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(points, points[1:])):
        vx, vy = x1 - x0, y1 - y0
        n = max(1e-6, vx * vx + vy * vy)
        t = np.clip(((PX - x0) * vx + (PY - y0) * vy) / n, 0, 1)
        qx, qy = PX - x0 - t * vx, PY - y0 - t * vy
        d = np.hypot(qx, qy) + taper * (i + t)
        m = d < best
        best[m] = d[m]
        side[m] = (qx * 0.55 + qy * 0.85)[m]
    m = best < r
    out[m] = tone[1]
    out[m & (side < -r * 0.45)] = tone[0]
    out[m & (side > r * 0.4)] = tone[2]
    return outlined(out)


STRETCH = [1.0]          # how far any leg was pulled past its length


def bend(a, b, l1, l2, direction):
    """Two-bone IK: the joint between a and b, stretching a little past full reach."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1e-3, math.hypot(dx, dy))
    if d > (l1 + l2) * 0.995:
        k = d / ((l1 + l2) * 0.995)
        STRETCH.append(k)
        l1, l2 = l1 * k, l2 * k
    d = max(d, abs(l1 - l2) + 0.01)
    c = max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    t = math.atan2(dy, dx) + direction * math.acos(c)
    return a[0] + math.cos(t) * l1, a[1] + math.sin(t) * l1


SHOE = [".kkk....",
        "kddwk...",
        "kdddwwk.",
        "kssssSSk",
        ".kkkkkk."]
SHOE_KEY = {"k": O, "d": (62, 64, 80, 255), "w": (232, 236, 246, 255), "s": (246, 248, 252, 255), "S": (176, 184, 204, 255)}
shoe_art = np.zeros((7, 10, 4), np.uint8)
for _y, _r in enumerate(SHOE):
    for _x, _c in enumerate(_r):
        if _c != ".":
            shoe_art[_y + 1, _x + 1] = SHOE_KEY[_c]
FOOT_R = Part(shoe_art, (4.5, 5.5))


# --- the board, ray-cast from boxes so that it can flip and spin ----------------------
def rot(yaw, pitch, roll):
    y, p, r = (math.radians(v) for v in (yaw, pitch, roll))
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rp = np.array([[math.cos(p), -math.sin(p), 0], [math.sin(p), math.cos(p), 0], [0, 0, 1]])
    rr = np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])
    return rp @ ry @ rr


# (centre, half size, pitch of the box, kind); y is up, z goes away from us
BOXES = [((0, 0, 0), (11.5, 1.5, 4), 0, "deck"), ((13.5, .8, 0), (3, 1.5, 3.6), 24, "deck"), ((-13.5, .8, 0), (3, 1.5, 3.6), -24, "deck")]
for _x in (-9, 9):
    BOXES += [((_x, -2.4, 0), (1.2, 1.4, 3), 0, "truck")]
    BOXES += [((_x, -4.7, z), (1.7, 1.6, 1.1), 0, "wheel") for z in (-3.4, 3.4)]
YI = ["W.W.WWW", "W.W..W.", ".W...W.", ".W...W.", ".W..WWW"]


def board(x, row, pitch=0, roll=0, yaw=0, phase=0, mirror=False):
    R = rot(yaw, pitch, roll)
    out = np.zeros((FH, FW, 4), np.uint8)
    depth = np.full((FH, FW), 1e9)
    P = np.stack([PX - x, row + 1.5 - PY, np.full_like(PX, -60.0)], -1)
    for c, h, tilt, kind in BOXES:
        M = R @ rot(0, tilt, 0)
        o = P @ M - (np.array(c) @ R.T) @ M
        d = np.array([0, 0, 1.0]) @ M
        d = np.where(np.abs(d) < 1e-6, 1e-6, d)
        t1, t2 = (-np.array(h) - o) / d, (np.array(h) - o) / d
        near = np.minimum(t1, t2)
        t0, tf = near.max(-1), np.maximum(t1, t2).min(-1)
        axis = near.argmax(-1)
        hit = (t0 <= tf) & (t0 < depth)
        if not hit.any():
            continue
        if kind == "wheel":      # round them off
            e = o + t0[..., None] * d
            hit &= ~((np.abs(e[..., 0]) > 1.2) & (np.abs(e[..., 1]) > 1.1) & (axis == 2))
        q = o + t0[..., None] * d
        for Y, X in zip(*np.nonzero(hit)):
            lx, ly, lz = q[Y, X]
            ax = axis[Y, X]
            if kind == "deck":
                if ax == 1 and ly > 0:
                    col = GRIP_L if (int(lx * 3 + 90) * 7 + int(lz * 5 + 40) * 13) % 9 == 0 else GRIP
                    if tilt == 0 and 7 < abs(lx) < 11 and int(abs(lz)) == 1 and int(abs(lx)) % 2:
                        col = BOLT
                elif ax == 1:
                    col = RED if abs(lz) < 3 else RED_D
                    u, v = int(math.floor(lx + 3.5)), int(math.floor((lz + 2.7) * .95))
                    u = 6 - u if mirror else u        # so that it still reads once the frame is flipped
                    if tilt == 0 and 0 <= u < 7 and 0 <= v < 5 and YI[v][u] == "W":
                        col = WHITE
                else:
                    col = GRIP if ly > .5 else (WOOD if ly > -.5 else (RED_L if int(lx + 40) % 8 in (3, 4) else RED))
                    if tilt and col == WOOD:
                        col = WOOD_D
            elif kind == "truck":
                col = METAL if ly > 0 else METAL_D
            else:
                col = WHEEL_L if ly > .4 or lx < -.6 else WHEEL
                if ax == 2 and abs(lx) < .6 and abs(ly) < .6:
                    col = RED
                elif ax == 2:
                    a = (math.atan2(ly, lx) / (math.pi / 2) + phase) % 4
                    col = WHEEL_D if a < 1 else col
            out[Y, X] = col
        depth[hit] = t0[hit]
    return outlined(out)


# --- proportions, measured on the original sprite: the same in every pose --------------------
LEG = (5.7, 5.7)         # thigh, shin
ARM = (4.7, 3.3, 3.4)    # upper arm, forearm, hand: at rest the fingers reach just below the hem
SHOULDER = (5, 11)       # from the hips
STANCE = 6               # each foot from the board's centre

# --- poses ------------------------------------------------------------------------------
# Heights grow upwards. The feet follow a line of their own (fl, fa), so the board can leave them.
REST = dict(
    bl=0, ba=0, roll=0, yaw=0,             # board: lift, pitch (nose up +), flip, spin
    fl=0, fa=0,                            # the feet's line: lift and pitch
    bfx=0, bfy=0, ffx=0, ffy=0,            # back and front foot, away from their spot on the deck
    hx=0, hy=12, lean=1,                   # hips over the feet; how many pixels the shoulders lean forward
    hdx=0, hdy=0,                          # head offset
    ua=-16, ea=-6, ub=18, eb=34,           # arms from straight down: back (upper, fore), front
    happy=0)


def keys(n, *ks):
    """Eases between keyframes: ks are (frame, changes from REST, or None to rest)."""
    ks = [(f, {**REST, **(p or {})}) for f, p in ks]
    out = []
    for f in range(n):
        i = max(k for k in range(len(ks)) if ks[k][0] <= f)
        f0, p0 = ks[i]
        f1, p1 = ks[min(i + 1, len(ks) - 1)]
        t = 0 if f1 == f0 else (f - f0) / (f1 - f0)
        t = t * t * (3 - 2 * t)
        out.append({k: p0[k] + (p1[k] - p0[k]) * t for k in REST})
    return out


def air(poses, start, end, peak, h0=0, h1=0, drop=None):
    """Adds a jump: a parabola from h0 to h1. drop: (from, to, px) the board falls away from the feet."""
    for f, p in enumerate(poses):
        if f <= start:
            h = h0
        elif f >= end:
            h = h1
        else:
            t = (f - start) / (end - start)
            h = h0 + (h1 - h0) * t + 4 * peak * t * (1 - t)
        gap = 0
        if drop and drop[0] < f < drop[1]:
            gap = drop[2] * math.sin(math.pi * (f - drop[0]) / (drop[1] - drop[0]))
        p["fl"] += h
        p["bl"] += h - gap
    return poses


def spin(poses, start, end, roll=0, yaw=0):
    for f, p in enumerate(poses):
        t = max(0, min(1, (f - start) / (end - start)))
        p["roll"] += roll * t % 360
        p["yaw"] += yaw * t % 360
    return poses


CROUCH = dict(hy=9, hx=-1, lean=4, hdy=-1, ua=-34, ea=-12, ub=10, eb=30)
POP = dict(ba=22, fa=15, hy=11.5, hx=-1, lean=0, ua=-46, ea=-66, ub=48, eb=80)
LEVEL = dict(ba=8, fa=8, hy=10, hx=0, lean=3, ua=-62, ea=-80, ub=56, eb=84)
FLOAT = dict(ba=-2, fa=-2, hy=10, hx=0, lean=3, ua=-58, ea=-70, ub=54, eb=78)
REACH = dict(hy=12, lean=1, ua=-52, ea=-60, ub=50, eb=70)
STOMP = dict(hy=9, lean=4, hdy=-1, ua=-44, ea=-26, ub=40, eb=52)
REBOUND = dict(hy=12, lean=1, ua=-26, ea=-18, ub=26, eb=44)


def ride(n=24):
    out = keys(n, (0, None))
    for f, p in enumerate(out):
        s, w = math.sin(2 * math.pi * f / 12), math.sin(2 * math.pi * f / 24)
        p["hy"] += .8 * s - .3
        p["lean"] += 1.2 * w
        p["ua"] += 6 * w; p["ea"] += 8 * w
        p["ub"] += 6 * w; p["eb"] += 8 * w
    return out


def push():
    # Weight over the front foot; the back one plants beside the board, sweeps back and swings home.
    F = dict(hx=3, ffx=-2)
    return keys(22, (0, None),
                (3, dict(F, hy=11, lean=2, bfx=5, bfy=3, ua=-6, ea=14, ub=14, eb=26)),
                (6, dict(F, hy=7, lean=4, bfx=9, bfy=-8, ua=20, ea=44, ub=-12, eb=8)),
                (9, dict(F, hy=6.5, lean=5, bfx=4, bfy=-8, ua=2, ea=22, ub=8, eb=32)),
                (12, dict(F, hy=7, lean=6, bfx=-1, bfy=-7, ua=-32, ea=-24, ub=34, eb=66)),
                (14, dict(F, hy=8.5, lean=6, bfx=-2, bfy=-3, ua=-42, ea=-36, ub=40, eb=76)),
                (18, dict(F, hy=11, hx=2, lean=3, bfx=-1, bfy=3, ua=-24, ea=-14, ub=24, eb=46)),
                (21, None))


def ollie():
    return air(keys(30, (0, None), (5, CROUCH), (7, CROUCH), (9, POP), (13, LEVEL), (17, FLOAT), (21, REACH),
                    (24, STOMP), (27, REBOUND), (29, None)), 8, 22, 28)


def kickflip():
    kick = dict(LEVEL, ffx=4, ffy=2, ba=0)
    open_ = dict(FLOAT, bfy=1, ffy=2, ba=0, fa=0)
    k = keys(31, (0, None), (5, CROUCH), (7, CROUCH), (9, POP), (12, kick), (16, open_), (19, open_), (22, REACH),
             (25, STOMP), (28, REBOUND), (30, None))
    return spin(air(k, 8, 23, 30, drop=(10, 21, 10)), 10, 20, roll=360)


def treflip():
    open_ = dict(FLOAT, bfy=2, ffy=2, ba=0, fa=0, lean=2, ua=-66, ea=-86, ub=62, eb=92)
    k = keys(32, (0, None), (5, CROUCH), (7, CROUCH), (9, POP), (13, open_), (19, open_), (23, REACH),
             (26, STOMP), (29, REBOUND), (31, None))
    return spin(air(k, 8, 24, 31, drop=(9, 22, 12)), 10, 21, roll=360, yaw=360)


def heelflip():
    kick = dict(LEVEL, ffx=5, ffy=1, ba=0, ua=-80, ub=30, eb=44)
    open_ = dict(FLOAT, bfy=2, ffy=1, ba=0, fa=0, lean=0, ua=-84, ea=-104, ub=40, eb=52)
    k = keys(31, (0, None), (5, CROUCH), (7, CROUCH), (9, POP), (12, kick), (16, open_), (19, open_), (22, REACH),
             (25, STOMP), (28, REBOUND), (30, None))
    return spin(air(k, 8, 23, 31, drop=(10, 21, 11)), 10, 20, roll=-360)


def turn180():
    """An ollie that lands facing the other way: the half that turns is drawn by the flip in the run."""
    tuck = dict(FLOAT, hy=8, lean=1, ua=-20, ea=40, ub=16, eb=-44)
    k = keys(30, (0, None), (5, CROUCH), (7, dict(CROUCH, ua=30, ea=50, ub=60, eb=90)), (9, POP), (13, tuck), (17, tuck), (21, REACH),
             (24, STOMP), (27, REBOUND), (29, None))
    for f, p in enumerate(air(k, 8, 22, 26)):
        if 10 <= f < 20:         # edge-on in the middle, when he flips
            p["yaw"] = (f - 10) * 20 if f < 15 else 280 + (f - 15) * 20
    return k


def boardslide():
    """Across the rail on the middle of the board, which points at us."""
    on = dict(hy=9, yaw=90, bfx=2, ffx=-2, lean=2)
    a, b, c = (dict(on, ua=-62, ea=-80, ub=58, eb=80), dict(on, hx=-1, lean=0, ua=-46, ea=-56, ub=72, eb=96),
               dict(on, hx=1, lean=3, ua=-74, ea=-96, ub=48, eb=62))
    k = keys(GRIND_END, (0, None), (3, CROUCH), (5, CROUCH), (7, POP), (GRIND_IN, dict(a, hy=8)), (20, a), (27, b), (33, c),
             (GRIND_OUT, dict(c, hy=12)), (44, dict(FLOAT, yaw=0)), (53, REACH), (56, STOMP), (60, REBOUND), (GRIND_END - 1, None))
    air(k, 6, GRIND_IN, 16, 0, RAIL - 4)
    return k[:GRIND_OUT] + air(k[GRIND_OUT:], 0, 54 - GRIND_OUT, 14, 0, 4 - RAIL)


def manual():
    m = dict(ba=12, fa=12, bl=3, fl=3, hx=-3, hy=10.5, lean=-1)
    return keys(30, (0, None), (4, dict(CROUCH, hy=9)),
                (8, dict(m, ua=-44, ea=-58, ub=46, eb=66)), (13, dict(m, ba=14, fa=14, lean=1, ua=-34, ea=-42, ub=60, eb=84)),
                (18, dict(m, ba=10, fa=10, lean=-2, ua=-60, ea=-78, ub=40, eb=54)), (23, dict(m, ua=-44, ea=-54, ub=50, eb=72)),
                (26, dict(CROUCH, hy=9)), (29, None))


GRIND_IN, GRIND_OUT, GRIND_END = 14, 38, 64      # frames: on the rail, off it, and the end


def grind(five_o=False):
    """Ollie onto the rail, slide it, leave with a kickflip (50-50) or a spin (5-0)."""
    if five_o:
        s = dict(ba=14, fa=14, bl=3, fl=3, hx=-4, hy=10, lean=0)
        a, b, c = (dict(s, ua=-54, ea=-70, ub=46, eb=66), dict(s, ba=16, fa=16, lean=2, ua=-40, ea=-50, ub=60, eb=86),
                   dict(s, ba=12, fa=12, lean=-1, ua=-62, ea=-80, ub=44, eb=60))
    else:
        s = dict(hy=9, lean=3)
        a, b, c = (dict(s, ua=-50, ea=-62, ub=46, eb=66), dict(s, lean=2, ua=-36, ea=-44, ub=58, eb=82),
                   dict(s, lean=4, ua=-58, ea=-74, ub=40, eb=56))
    open_ = dict(FLOAT, bfy=2, ffy=2, ba=0, fa=0)
    low = dict(CROUCH, ba=8, fa=8, bl=2, fl=2) if five_o else CROUCH
    k = keys(GRIND_END, (0, None), (3, CROUCH), (5, CROUCH), (7, POP), (10, LEVEL), (GRIND_IN, dict(a, hy=9)),
             (18, a), (25, b), (32, c), (35, low), (GRIND_OUT, POP), (42, open_), (48, open_), (53, REACH),
             (56, STOMP), (60, REBOUND), (GRIND_END - 1, None))
    air(k, 6, GRIND_IN, 16, 0, RAIL)
    tail = air(k[GRIND_OUT:], 0, 54 - GRIND_OUT, 24, 0, -RAIL, drop=(1, 51 - GRIND_OUT, 11))
    spin(tail, 2, 50 - GRIND_OUT, roll=360 if not five_o else 0, yaw=0 if not five_o else 360)
    return k[:GRIND_OUT] + tail


def cheer():
    up = dict(hy=12, lean=1, happy=1, ua=-122, ea=-146, ub=16, eb=32)
    return keys(26, (0, None), (4, dict(CROUCH, hy=10, happy=1)), (8, up), (11, dict(up, hy=11, ua=-106, ea=-122)), (14, up),
                (17, dict(up, hy=11, ua=-106, ea=-122)), (20, up), (25, None))


# --- effects: they stay put in the world while he rides away -----------------------------------
def effects(rnd, kind, f0, x, y):
    out = []
    if kind == "dust":
        for k in range(9):
            out.append(dict(f=f0, life=rnd.randint(7, 12), x=x + rnd.uniform(-16, 14), y=y, vx=rnd.uniform(-1.4, 1.9),
                            vy=rnd.uniform(.25, 1.1), g=-.05, kind="dust", r=rnd.choice((1, 2, 2, 3))))
    elif kind == "puff":
        for k in range(4):
            out.append(dict(f=f0, life=rnd.randint(5, 9), x=x + rnd.uniform(-3, 3), y=y, vx=rnd.uniform(-1.2, .2),
                            vy=rnd.uniform(.2, .8), g=-.04, kind="dust", r=rnd.choice((1, 2))))
    elif kind == "spark":
        for k in range(3):
            out.append(dict(f=f0, life=rnd.randint(4, 8), x=x + rnd.uniform(-1, 1), y=y, vx=rnd.uniform(.4, 3.6),
                            vy=rnd.uniform(.3, 2.7), g=.32, kind="spark", r=1))
    return out


def draw_effects(img, parts, f, X):
    for p in parts:
        t = f - p["f"]
        if not 0 <= t < p["life"]:
            continue
        x = p["x"] + p["vx"] * t * (.9 ** t if p["kind"] == "dust" else 1) - X
        y = GROUND - (p["y"] + p["vy"] * t - p["g"] * t * t / 2)
        y = min(y, GROUND)
        k = t / p["life"]
        if p["kind"] == "dust":
            r = p["r"] * (1 - k * .6)
            m = np.abs(PX - x) + np.abs(PY - y) < r + .3
            layer = np.zeros((FH, FW, 4), np.uint8)
            layer[m] = (150, 150, 166, 230) if k < .35 else ((112, 112, 128, 180) if k < .7 else (82, 82, 96, 120))
            over(img, layer)
        else:
            col = (255, 250, 214, 255) if k < .3 else ((255, 196, 81, 255) if k < .7 else (255, 107, 60, 255))
            for s in range(2):
                X_, Y_ = int(x - s * p["vx"] * .25 + s), int(y + s)
                if 0 <= X_ < FW and 0 <= Y_ < FH:
                    img[Y_, X_] = col


def rail_pixels(img, x0, x1):
    """The rail, for animations that play on their own (skate.mjs draws its own)."""
    top = GROUND - RAIL - 2
    a, b = max(0, int(x0)), min(FW, int(x1))
    if a >= b:
        return
    img[top, a:b] = METAL_L; img[top + 1, a:b] = METAL; img[top + 2, a:b] = METAL_D
    for lx in (int(x0) + 6, int(x1) - 8):
        for x in (lx, lx + 1):
            if 0 <= x < FW:
                img[top + 3:GROUND + 1, x] = METAL if x == lx else METAL_D


# --- a frame --------------------------------------------------------------------------------------
def draw(p, f, X, speed, parts=(), rail=None, ground=True, mirror=False):
    img = np.zeros((FH, FW, 4), np.uint8)
    lift = max(0, p["bl"])
    # Shadow, shrinking as he climbs.
    w, dark = max(8, 17 - lift * .2), int(max(70, 150 - lift * 2))
    if ground:
        img[((PX - BX) / w) ** 2 + ((PY - GROUND - 1.5) / 1.8) ** 2 < 1] = (0, 0, 0, dark)
    if rail:
        rail_pixels(img, rail[0] - X, rail[1] - X)
    # Speed lines: streaks that stay in the world, longer the faster he goes.
    if speed > 3.4:
        for k in range(5):
            y = GROUND - [16, 27, 38, 49, 22][k] - round(p["fl"] * .7)
            n = int((speed - 2.4) * [4, 6, 3, 5, 2][k])
            x = 38 - (f * (speed + 3) + k * 29) % 74
            for q in range(max(0, int(x)), min(BX - 22, int(x) + n)):
                img[y, q] = (150, 150, 166, 150 if q - x > n * .5 else 80)
    fline = DECK - p["fl"]
    fa = math.radians(p["fa"])
    foot = lambda s, dx, dy: (BX + s * math.cos(fa) + dx, fline - s * math.sin(fa) - dy)
    back, front = foot(-STANCE, p["bfx"], p["bfy"]), foot(STANCE, p["ffx"], p["ffy"])
    hip = (BX + p["hx"], fline - p["hy"])
    up = lambda dx, dy: (hip[0] + dx + p["lean"] * dy / 16, hip[1] - dy)

    def leg(hipx, ft, knee, tone, part, pushing=False):
        a = (hip[0] + hipx, hip[1] - 1)
        tilt = -p["fa"] if not pushing else (28 if p["bfx"] < -1.5 and p["bfy"] > -7.5 else 0)
        ank = (ft[0], ft[1] - 3.5)
        return [limb([a, bend(a, ank, *LEG, knee), ank], 2.7, tone, .1), part.draw(ft[0], ft[1], tilt)]

    def arm(sx, sy, u, e, tone):
        s = up(sx, sy)
        pt = lambda o, a, l: (o[0] + math.sin(math.radians(a)) * l, o[1] + math.cos(math.radians(a)) * l)
        el = pt(s, u, ARM[0])
        wr = pt(el, e, ARM[1])
        hand = np.zeros((FH, FW, 4), np.uint8)
        hp = pt(wr, e, ARM[2])
        d = np.hypot(PX - hp[0], PY - hp[1])
        hand[d < 1.75] = SKIN
        hand[(d < 1.75) & (PY > hp[1] + .6)] = SKIN_D
        return [outlined(hand), limb([s, el, wr], 2.75, tone, .22)]

    pushing = p["bfy"] < -1 or p["bfx"] < -3
    bd = board(BX, DECK - p["bl"], p["ba"], p["roll"], p["yaw"], phase=X * .35, mirror=mirror)
    legs_f = leg(3, front, -1, PANTS_FAR, FOOT_R)
    legs_b = leg(-3, back, -1, PANTS, FOOT_R, pushing)
    layers = [*arm(SHOULDER[0], SHOULDER[1], p["ub"], p["eb"], SLEEVE_FAR), bd, *legs_f]
    # When the board flips it passes in front of the shoes.
    layers += legs_b
    layers.append(TORSO.draw(hip[0], hip[1] + 1, p["lean"]))
    raised = p["ua"] < -95           # a raised arm goes behind his head, not over his face
    near = arm(-SHOULDER[0], SHOULDER[1], p["ua"], p["ea"], SLEEVE)
    layers += near if raised else []
    neck = up(0, 14)
    heads = HAPPY if p["happy"] > .5 else HEADS
    layers.append(heads[f // 2 % 6].draw(neck[0] + p["hdx"], neck[1] - p["hdy"]))
    layers += [] if raised else near
    for l in layers:
        over(img, l)
    draw_effects(img, parts, f, X)
    return img


def happenings(name, at, X, rnd):
    """Dust and sparks of an animation that starts at frame `at`; X is the distance at every frame."""
    out = []
    def ev(kind, f, dx, y):
        out.extend(effects(rnd, kind, at + f, X[at + f] + BX + dx, y))
    if name == "push":
        ev("puff", 7, 2, 1); ev("puff", 11, -14, 1)
    if name in ("ollie", "kickflip", "treflip", "heelflip", "turn180"):
        ev("puff", 9, -17, 1); ev("dust", {"kickflip": 23, "heelflip": 23, "treflip": 24}.get(name, 22), 0, 1)
    if name == "manual":
        ev("puff", 26, 9, 1)
    if name in GRINDS:
        ev("puff", 7, -17, 1); ev("dust", 54, 0, 1)
        for f in range(GRIND_IN, GRIND_OUT):
            ev("spark", f, 0 if name == "boardslide" else -10, RAIL + 3)
            if f % 2 and name == "grind":
                ev("spark", f, 10, RAIL + 3)
    return out


GRINDS = ("grind", "fiveo", "boardslide")
MOVES = {"ride": ride, "push": push, "ollie": ollie, "kickflip": kickflip, "treflip": treflip, "manual": manual,
         "heelflip": heelflip, "turn180": turn180, "boardslide": boardslide, "grind": grind, "fiveo": lambda: grind(True), "cheer": cheer}


def rail_at(at, X):
    # Under the board from the frame he lands on it to the one he leaves it.
    return X[at + GRIND_IN] + BX - 16, X[at + GRIND_OUT] + BX + 6


def film(plan, speeds):
    """Renders a list of (move, frames or None); returns frames, distances and rails."""
    X = [0.0]
    for v in speeds:
        X.append(X[-1] + v)
    rnd, poses, parts, rails = random.Random(7), [], [], []
    for name, n in plan:
        at = len(poses)
        ps = ride(n) if name == "ride" and n else MOVES[name]()
        parts += happenings(name, at, X, rnd)
        if name in GRINDS:
            rails.append(rail_at(at, X))
        poses += ps
    return poses, X, parts, rails


def palette(img):
    """Few colours, so the PNG stays light."""
    return img.quantize(96, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


# --- one row per animation ----------------------------------------------------------------------------
rows, meta = [], {}
for name in MOVES:
    n = len(MOVES[name]())
    poses, X, parts, rails = film([(name, None)], [CRUISE] * n)
    fr = [draw(p, f, X[f], CRUISE, parts, rails[0] if rails else None) for f, p in enumerate(poses)]
    if name == "turn180":
        fr[15:] = [a[:, ::-1] for a in fr[15:]]
    meta[name] = {"row": len(rows), "count": n, "fps": FPS, "loop": name == "ride"}
    rows.append(fr)
sheet_img = np.zeros((FH * len(rows), FW * max(map(len, rows)), 4), np.uint8)
for r, fr in enumerate(rows):
    for c, a in enumerate(fr):
        sheet_img[r * FH:(r + 1) * FH, c * FW:(c + 1) * FW] = a
palette(Image.fromarray(sheet_img)).save(OUT / "yuyu-skate.png", optimize=True)
info = {"frameWidth": FW, "frameHeight": FH, "boardCenterX": BX, "groundY": GROUND, "animations": meta}
(OUT / "yuyu-skate.json").write_text(json.dumps(info, indent=2) + "\n")

# --- the run: a session in the park, back and forth between two quarter pipes ---------------------------
# Where things stand in the park, in the same pixels (skatepark.py draws them from here).
PARK_W, TOE, LIP, RAMP_H = 720, 90, 30, 40       # the left ramp; the right one mirrors it
V = 4.5                                          # pixels a frame, on the flat
FLAT = round((PARK_W - 2 * TOE) / V)
CROSSINGS = [                                    # each one fills the flat; odd ones go left
    [("ride", 6), ("kickflip", None), ("grind", None), ("ride", 19)],
    [("treflip", None), ("ride", 1), ("fiveo", None), ("push", None), ("ride", 1)],
    [("heelflip", None), ("ride", 6), ("boardslide", None), ("ride", 19)],
    [("push", None), ("manual", None), ("turn180", None), ("ride", 8), ("turn180", None)],
]
ENDS = ["grab", "stall", "air", "stall"]         # what he does at the top after each crossing


def slope(t):
    """Height and angle of the ramp, t pixels in from its toe."""
    q = min(.9995, t / (TOE - LIP))
    root = math.sqrt(1 - q * q)
    return RAMP_H * (1 - root), min(50, math.degrees(math.atan(RAMP_H / (TOE - LIP) * q / root)))


def on_ramp(angle, **more):
    """Leaning off the surface, head up; angle is the nose's, up or down."""
    a = math.sin(math.radians(angle))
    base = dict(REST, ba=angle, fa=angle, hy=9.5, hx=-5 * a, lean=-1 * a + 1, ua=-46, ea=-58, ub=44, eb=64)
    return {**base, **more}


def ramp_visit(kind, hold=0):
    """Up, something at the top, down the other way: (pose, pixels past the toe, height, turned)."""
    up, out = 18, []
    climb = [(TOE - LIP) * (1 - (1 - f / up) ** 1.6) for f in range(up)]
    for f, t in enumerate(climb):
        h, a = slope(t)
        crouch = math.sin(math.pi * f / up)
        out.append((on_ramp(a, hy=10.5 - 2.5 * crouch), t, h, False))
    top = TOE - LIP
    if kind == "stall":                                  # trucks on the coping, arms up, back in
        n = 26 + hold
        for f in range(n):
            settle = min(1, f / 6)
            wave = math.sin(f / 26 * 4 * math.pi)
            leave = max(0, (f - (n - 7)) / 7)
            tilt = 50 * (1 - settle) + 3 * settle
            p = dict(REST, ba=tilt, fa=tilt, hx=-4 * (1 - settle), hy=9 + 3 * settle - 4 * leave, lean=1,
                     ua=-46 - 70 * settle * (1 - leave) + 8 * wave, ea=-58 - 80 * settle * (1 - leave) + 12 * wave,
                     ub=44 - 16 * settle, eb=64 - 20 * settle, happy=1 if 5 < f < n - 7 else 0)
            out.append((p, top + 4 * settle, RAMP_H - 1, False))
        n = 9
        for f in range(n):                               # a small hop to turn round
            u = f / n
            turned = u >= .5
            tilt = 3 if not turned else -50 * (u - .5) * 2
            p = on_ramp(tilt, hy=8, yaw=(u * 180) % 360 if not turned else (180 + u * 180) % 360)
            out.append((p, top + 4 * (1 - u), RAMP_H - 1 + 8 * math.sin(math.pi * u), turned))
    else:                                                # off the lip, turning in the air
        n, peak = (24, 27) if kind == "grab" else (20, 21)
        for f in range(n):
            u = f / n
            turned = u >= .5
            tilt = 50 - 64 * u if not turned else -18 - 64 * (u - .5)
            yaw = (u * 180) % 360 if not turned else (180 + u * 180) % 360
            tuck = math.sin(math.pi * u)
            p = on_ramp(tilt, hy=9.5 - 2 * tuck, yaw=yaw, ua=-46 - 50 * tuck, ea=-58 - 60 * tuck)
            if kind == "grab":                           # the front hand on the board
                p.update(ub=44 - 34 * tuck, eb=64 - 70 * tuck, hy=9.5 - 3 * tuck, lean=1 + 3 * tuck)
            else:
                p.update(ub=44 + 36 * tuck, eb=64 + 50 * tuck)
            out.append((p, top - 3 * tuck, RAMP_H + 4 * peak * u * (1 - u), turned))
    for t in reversed(climb):
        h, a = slope(t)
        out.append((on_ramp(-a, hy=9.5 - 1.5 * math.sin(math.pi * t / top)), t, h, True))
    return out


def session(hold):
    frames, xs, ys, rails = [], [], [], []
    for i, (plan, end) in enumerate(zip(CROSSINGS, ENDS)):
        left = i % 2 == 1
        place = lambda d: PARK_W - TOE - d if left else TOE + d
        poses, X, parts, _ = film(plan, [V] * 200)
        assert len(poses) == FLAT, (i, len(poses), FLAT)
        at, fakie = 0, False
        switches = []
        for name, n in plan:
            if name == "turn180":
                switches.append(at + 15)
            if name in GRINDS:
                ends = [place(X[at + GRIND_IN] - 16), place(X[at + GRIND_OUT] + 6)]
                rails.append((min(ends), max(ends)))
            at += n or len(MOVES[name]())
        for f, p in enumerate(poses):
            fakie ^= f in switches
            flip = left ^ fakie
            # Riding backwards, the world still goes by the way he moves: draw it from there.
            if fakie:
                a = draw(p, f, -X[f], 0, [dict(q, x=2 * BX - q["x"], vx=-q["vx"]) for q in parts], mirror=flip)
            else:
                a = draw(p, f, X[f], V, parts, mirror=flip)
            frames.append(a[:, ::-1] if flip else a)
            xs.append(place(X[f])); ys.append(0)
        for p, t, h, turned in ramp_visit(end, hold if i == 3 else 0):
            flip = left ^ turned
            a = draw(p, len(frames), len(frames) * 3.0, 0, ground=False, mirror=flip)
            frames.append(a[:, ::-1] if flip else a)
            xs.append(TOE - t if left else PARK_W - TOE + t); ys.append(h)
    return frames, xs, ys, rails


def main_run():
    cols = 16
    frames, xs, ys, rails = session(0)
    if len(frames) % cols:       # a longer rest on the last lip fills the grid, or the loop would drift
        frames, xs, ys, rails = session(cols - len(frames) % cols)
    boxes = np.nonzero(np.max([a[..., 3].max(1) for a in frames], 0))[0]
    top, bottom = int(boxes[0]), int(boxes[-1]) + 1
    h = bottom - top
    grid = np.zeros((h * (len(frames) // cols), FW * cols, 4), np.uint8)
    for i, a in enumerate(frames):
        r, c = divmod(i, cols)
        grid[r * h:(r + 1) * h, c * FW:(c + 1) * FW] = a[top:bottom]
    palette(Image.fromarray(grid)).save(OUT / "yuyu-skate-run.png", optimize=True)
    (OUT / "yuyu-skate-run.json").write_text(json.dumps({
        "frameWidth": FW, "frameHeight": h, "frames": len(frames), "columns": cols, "fps": FPS,
        "boardCenterX": BX, "groundY": GROUND - top, "railHeight": RAIL + 2,
        "rail": [round(min(r[0] for r in rails)), round(max(r[1] for r in rails))],
        "ramp": {"toe": TOE, "lip": LIP, "height": RAMP_H},
        "x": [round(x, 1) for x in xs], "y": [round(y, 1) for y in ys]}) + "\n")
    print("run", len(frames), "frames,", len(frames) / FPS, "s; rails", rails)


main_run()

if GIFS:
    GIFS.mkdir(parents=True, exist_ok=True)
    for name, fr in zip(MOVES, rows):
        big = [Image.fromarray(a).resize((FW * 4, FH * 4), Image.Resampling.NEAREST) for a in fr]
        flat = []
        for im in big:           # GIF has no soft edges: half-transparent pixels sit on the card's dark
            a = np.array(im)
            m = (a[..., 3] > 0) & (a[..., 3] < 255)
            t = a[m, 3:4] / 255
            a[m, :3] = a[m, :3] * t + np.array([24, 24, 30]) * (1 - t)
            a[m, 3] = 255
            flat.append(Image.fromarray(a))
        flat[0].save(GIFS / f"{name}.gif", save_all=True, append_images=flat[1:], duration=50, loop=0, disposal=2)
