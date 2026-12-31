#!/usr/bin/env python3
"""Draw the table at the top of the front page: five things from around the house, beside the Phylax D2.

    python3 site/front_scene.py              # write site/data/front.svg, and the strip of waves, front-meter.html; then build
    <a Python with Pillow> site/front_scene.py --cut      # cut the D2 out of the hero-smoke renders into img/d2/front/

The things are small solids standing on the same table, seen by the same camera, as the D2 in the hero-smoke render
(the numbers of CAM are the render's own). So the drawing and the picture agree, and a ring on the table is a circle
there. Each solid is cut into flat faces, every face gets one of 16 tones from the light at the upper left, and
css/front.css says what the tones are in each theme. What the circle shows inside a thing (its coil, its aerial) is in
the group "inner": js/front.js draws those lines, and without script they are simply there.
"""
import argparse
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AZ, EL, DIST, TARGET, FRAME, IMG_W, IMG_H = -26, 34, 640, (4, 24, 26), 163, 1800, 1200      # "hero" in the film's site_stills.py
TABLE = -6                                                     # the table, in the render's millimetres
SCREEN = ((541.3, 850.0), (872.3, 755.4), (995.6, 903.0), (650.3, 1006.7))      # the panel's corners in the render, 1800 wide
BOX = (300, 60, 1430, 1150)                                    # what is cut out of the render
# the drawing: its width and height, the scale of the render in it, and the render's x and y at its left top corner
VIEW = (1440, 650, .55, -1019, 10.7)

# ---- the camera ----
_a, _e = math.radians(AZ), math.radians(EL)
EYE = (TARGET[0] + DIST * math.sin(_a) * math.cos(_e), TARGET[1] - DIST * math.cos(_a) * math.cos(_e), TARGET[2] + DIST * math.sin(_e))
FWD = tuple((t - q) / DIST for t, q in zip(TARGET, EYE))
_n = math.hypot(FWD[0], FWD[1])
RIGHT = (FWD[1] / _n, -FWD[0] / _n, 0)
UP = (RIGHT[1] * FWD[2], -RIGHT[0] * FWD[2], RIGHT[0] * FWD[1] - RIGHT[1] * FWD[0])
FOCAL = IMG_H * DIST / FRAME
LIGHT = (-.60, -.08, .79)


def dot(a, b):
    return sum(i * j for i, j in zip(a, b))


class View:
    def __init__(self):
        self.w, self.h, self.s, self.ox, self.oy = VIEW
        self.out, self.inner = [], {}

    def p(self, x, y, z=0.0):
        d = (x - EYE[0], y - EYE[1], z + TABLE - EYE[2])
        w = dot(FWD, d)
        return ((IMG_W / 2 + FOCAL * dot(RIGHT, d) / w - self.ox) * self.s, (IMG_H / 2 - FOCAL * dot(UP, d) / w - self.oy) * self.s)

    def matrix(self):
        """The table's x, y in millimetres -> the drawing, as a 3x3 matrix."""
        t = TABLE - EYE[2]
        k = lambda v: (v[0], v[1], -v[0] * EYE[0] - v[1] * EYE[1] + v[2] * t)
        r, u, f = k(RIGHT), k(UP), k(FWD)
        return [[self.s * (FOCAL * a + (IMG_W / 2 - self.ox) * c) for a, c in zip(r, f)],
                [self.s * (-FOCAL * b + (IMG_H / 2 - self.oy) * c) for b, c in zip(u, f)], list(f)]

    def at(self, sx, sy):
        """The place on the table under a point of the drawing."""
        m = self.matrix()
        a, b = m[0][0] - sx * m[2][0], m[0][1] - sx * m[2][1]
        c, d = m[1][0] - sy * m[2][0], m[1][1] - sy * m[2][1]
        e, f = sx * m[2][2] - m[0][2], sy * m[2][2] - m[1][2]
        q = a * d - b * c
        return ((e * d - b * f) / q, (a * f - e * c) / q)

    # ---- drawing ----
    def d(self, pts, close=True):
        return self.path([self.p(*q) for q in pts], close)

    def path(self, pts, close=True):
        """The path in small steps from point to point, in tenths, as short as it can be written."""
        num = lambda v: ("%.1f" % (v / 10)).rstrip("0").rstrip(".").replace("0.", ".", 1) if abs(v) < 10 else ("%.1f" % (v / 10)).rstrip("0").rstrip(".")
        at, out = None, ""
        for x, y in pts:
            q = (round(x * 10), round(y * 10))
            if at is None:
                out = "M%s %sl" % (num(q[0]), num(q[1]))
            elif q != at:
                a, b = num(q[0] - at[0]) or "0", num(q[1] - at[1]) or "0"
                out += ("" if out[-1] == "l" or a[0] == "-" else " ") + a + ("" if b[0] == "-" else " ") + b
            at = q
        return out + ("z" if close else "")

    def face(self, pts, tone, extra=""):
        self.out.append('<path class="g%d%s" d="%s"/>' % (tone, extra, self.d(pts)))

    def line(self, pts, cls, close=False):
        self.out.append('<path class="%s" d="%s"/>' % (cls, self.d(pts, close)))

    def inside(self, name, pts, close=False, cls=""):
        self.inner.setdefault(name, []).append((cls, self.d(pts, close)))


def tone(m, n):
    q = math.sqrt(dot(n, n)) or 1
    lit = max(0.0, dot(n, LIGHT) / q)
    return max(0, min(15, round(15 * m * (.30 + .74 * lit))))


class Place:
    """Where a thing lies: x, y on the table and how far it is turned."""
    def __init__(self, v, xy, turn):
        self.v, (self.x, self.y) = v, xy
        self.c, self.s = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def __call__(self, x, y, z=0.0):
        return (self.x + x * self.c - y * self.s, self.y + x * self.s + y * self.c, z)

    def turn(self, n):
        return (n[0] * self.c - n[1] * self.s, n[0] * self.s + n[1] * self.c, n[2])


def rounded(w, h, r, cx=0, cy=0, n=0):
    """A rectangle with round corners, anticlockwise."""
    r = min(r, w / 2 - .001, h / 2 - .001)
    n = n or (4 if r > 4.5 else 3 if r > 3 else 2)
    out = []
    for x, y, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            out.append((cx + x + r * math.cos(t), cy + y + r * math.sin(t)))
    return out


def circle(r, cx=0, cy=0, n=28):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def inset(poly, b):
    """The outline drawn in by b (a convex one)."""
    out, n = [], len(poly)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i - 1], poly[i], poly[(i + 1) % n]
        n1 = (by - ay, ax - bx); n2 = (cy - by, bx - cx)
        q1, q2 = math.hypot(*n1) or 1, math.hypot(*n2) or 1
        nx, ny = n1[0] / q1 + n2[0] / q2, n1[1] / q1 + n2[1] / q2
        q = (nx * nx + ny * ny) / 2 or 1
        out.append((bx - b * nx / q, by - b * ny / q))
    return out


def wall(pl, low, high, z0, z1, m, rise=0.0):
    """The band between two outlines; neighbours of one tone become one face, and what looks away is left out."""
    v, n, run = pl.v, len(low), []
    strips = []
    for i in range(n):
        j = (i + 1) % n
        nx, ny = low[j][1] - low[i][1], low[i][0] - low[j][0]
        q = math.hypot(nx, ny)
        if q < 1e-6:
            continue
        nor = pl.turn((nx / q, ny / q, rise))
        c = pl(*low[i], z0)
        see = dot(nor, (EYE[0] - c[0], EYE[1] - c[1], EYE[2] - TABLE - c[2]))
        strips.append((i, j, tone(m, nor) if see > 0 else None))
    while strips and len({s[2] for s in strips}) > 1 and strips[0][2] == strips[-1][2]:
        strips.insert(0, strips.pop())
    for i, j, t in strips + [(0, 0, -1)]:
        if run and t != run[0][2]:
            if run[0][2] is not None:
                a = [pl(*low[r[0]], z0) for r in run] + [pl(*low[run[-1][1]], z0)]
                b = [pl(*high[r[0]], z1) for r in run] + [pl(*high[run[-1][1]], z1)]
                v.face(a + b[::-1], run[0][2])
            run = []
        run.append((i, j, t))


def solid(pl, poly, z, h, m, bevel=.8, top=None, edge=True):
    b = min(bevel, h * .5)
    wall(pl, poly, poly, z, z + h - b, m)
    small = inset(poly, b)
    if b:
        wall(pl, poly, small, z + h - b, z + h, m, 1.0)
    pl.v.face([pl(x, y, z + h) for x, y in small], tone(top if top is not None else m, (0, 0, 1)), " hl" if edge else "")


def shadow(pl, poly, h, k=1.0):
    """What the thing takes from the lamp: its outline, pushed away from the light, soft in css/front.css."""
    q = [pl(x, y) for x, y in poly]
    far = [(x + h * .62 * k, y + h * .08 * k, 0) for x, y, _ in q]
    pts = hull([(a, b) for a, b, _ in q + far])
    pl.v.out.append('<path class="sh" d="%s"/>' % pl.v.d([(a, b, 0) for a, b in pts]))


def hull(p):
    p = sorted(set(p))
    def half(q):
        o = []
        for c in q:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (c[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (c[0] - o[-2][0]) <= 0:
                o.pop()
            o.append(c)
        return o[:-1]
    return half(p) + half(p[::-1])


def rod(v, a, b, ra, rb, m):
    """A round stick between two points in the air, as the eye sees it: three bands of light along it."""
    (ax, ay), (bx, by) = v.p(*a), v.p(*b)
    q = math.hypot(bx - ax, by - ay)
    nx, ny = (by - ay) / q, (ax - bx) / q
    if nx > 0:
        nx, ny = -nx, -ny                                       # n points to the light, on the left
    k = v.s * FOCAL / DIST
    ra, rb = ra * k, rb * k
    def band(f0, f1, t):
        pts = [(ax + nx * ra * f0, ay + ny * ra * f0), (bx + nx * rb * f0, by + ny * rb * f0)]
        if f0 == 1 and f1 == -1:                                # the whole of it, with a round end
            t0 = math.atan2(ny, nx)
            s = 1 if math.cos(t0 + math.pi / 2) * (bx - ax) + math.sin(t0 + math.pi / 2) * (by - ay) > 0 else -1
            pts += [(bx + rb * math.cos(t0 + s * math.pi * i / 8), by + rb * math.sin(t0 + s * math.pi * i / 8)) for i in range(1, 8)]
        pts += [(bx + nx * rb * f1, by + ny * rb * f1), (ax + nx * ra * f1, ay + ny * ra * f1)]
        v.out.append('<path class="g%d" d="%s"/>' % (t, v.path(pts)))
    band(1, -1, round(15 * m * .55)); band(.82, -.1, round(15 * m * .8)); band(.6, .2, round(15 * m * 1.05))


def spiral(w, h, r, turns, gap, cx=0, cy=0):
    """The coil of a card: turns of wire, each inside the other."""
    out = []
    for t in range(turns):
        q = rounded(w - 2 * gap * t, h - 2 * gap * t, max(.6, r - gap * t), cx, cy, 4)
        out += q + [q[0]]
    return out


# ---- the things ----
def router(v, xy, turn, k=1.0):
    pl = Place(v, xy, turn)
    w, h, z = 66 * k, 42 * k, 9 * k
    body = rounded(w, h, 7 * k)
    v.out.append('<g class="t-wifi">')
    shadow(pl, body, 16 * k)
    # the cable, away over the back edge
    c = [pl(14 * k + 5 * k * math.sin(i / 3.2), h / 2 + i * 4 * k, .8) for i in range(0, 60)]
    c = [q for q in c if v.p(*q)[1] > v.table]
    v.line(c, "wire"); v.line(c, "wire-hi")
    for x, lean in ((-26, -5), (0, 0), (26, 5)):
        a, b = pl(x * k, h / 2 + 1 * k, 5 * k), pl((x + lean) * k, h / 2 + 3 * k, 39 * k)
        rod(v, a, b, 2.2 * k, 1.7 * k, .42)
    solid(pl, rounded(w - 5 * k, h - 5 * k, 5 * k), 0, 1.5 * k, .2, 0, edge=False)
    solid(pl, body, 1.5 * k, z - 1.5 * k, .52, 1.6 * k)
    for i in range(7):                                          # the vents
        y = (13 - i * 2.6) * k
        v.line([pl(-17 * k, y, z), pl(17 * k, y, z)], "cut")
    for i in range(4):
        v.out.append('<path class="%s" d="%s"/>' % ("led on" if i < 3 else "led", v.d([pl(x, y, z) for x, y in circle(.9 * k, (-9 + i * 6) * k, -13 * k, 10)])))
    v.out.append('</g>')
    # inside: the board, and the three aerials with their leads
    I = lambda pts, close=False, cls="": v.inside("wifi", pts, close, cls)
    I([pl(x, y, 4 * k) for x, y in rounded(w - 12 * k, h - 12 * k, 2 * k)], True)
    I([pl(x, y, 4 * k) for x, y in rounded(13 * k, 13 * k, 1 * k, 3 * k, 0)], True, "f")
    I([pl(x, y, 4 * k) for x, y in rounded(7 * k, 5 * k, .5 * k, -14 * k, -3 * k)], True)
    for x, lean in ((-26, -5), (0, 0), (26, 5)):
        I([pl(x * .12 * k + 3 * k, 6.5 * k, 4 * k), pl(x * .8 * k, 11 * k, 4 * k), pl(x * k, h / 2 + 1 * k, 5 * k), pl((x + lean * .4) * k, h / 2 + 2 * k, 20 * k)])
        I([pl((x + lean * .4) * k, h / 2 + 2 * k, 20 * k), pl((x + lean * .95) * k, h / 2 + 3 * k, 36 * k)], False, "b")
    v.src["wifi"] = pl(0, h / 2 + 1 * k); v.mid["wifi"] = pl(0, 6 * k, 14 * k)


def sensor(v, xy, turn, k=1.0):
    pl = Place(v, xy, turn)
    w, d, z = 19 * k, 14 * k, 41 * k
    v.out.append('<g class="t-weather">')
    shadow(pl, rounded(w, d, 3 * k), z)
    solid(pl, rounded(w - 1.5 * k, d - 1.5 * k, 2.5 * k), 0, 2 * k, .4, 0, edge=False)
    # the slats that let the air in: thin plates with dark gaps
    for i in range(5):
        solid(pl, rounded(w - 3 * k, d - 3 * k, 2 * k), (2 + i * 3.5) * k, 1.3 * k, .28, 0, edge=False)
        solid(pl, rounded(w, d, 3 * k), (3.4 + i * 3.5) * k, 1.9 * k, .86, .5 * k, edge=False)
    solid(pl, rounded(w, d, 3 * k), 20.7 * k, 19 * k, .9, 1.4 * k)
    solid(pl, rounded(6 * k, 4 * k, 1.6 * k), 39.7 * k, 2.6 * k, .7, .6 * k)
    # the front: a drop, and the lamp that blinks when it sends
    f = lambda x, q: pl(x * k, -d / 2 - .05, q * k)
    v.out.append('<path class="ink" d="%s"/>' % v.d([f(3.1 * math.sin(t) * (1 if math.cos(t) < 0 else 1 - .62 * math.cos(t)), 29 + (3.1 if math.cos(t) < 0 else 5.4) * math.cos(t)) for t in [2 * math.pi * i / 24 for i in range(24)]]))
    v.out.append('<path class="led" d="%s"/>' % v.d([f(a, 36 + b) for a, b in circle(.8, 0, 0, 10)]))
    v.out.append('</g>')
    I = lambda pts, close=False, cls="": v.inside("weather", pts, close, cls)
    I([f(-6.5, 21.5), f(6.5, 21.5), f(6.5, 37), f(-6.5, 37)], True)
    I([f(-2.6, 24), f(2.6, 24), f(2.6, 28.5), f(-2.6, 28.5)], True, "f")
    I([f(3.6 + 1.5 * math.cos(i * .9), 28 + i * .27) for i in range(0, 32)], False, "b")        # a little wound aerial
    for x in (-3.6, 3.6):
        I([f(x - 2.4, 4), f(x + 2.4, 4), f(x + 2.4, 18), f(x - 2.4, 18)], True)                     # two batteries
    v.src["weather"] = pl(0, 0); v.mid["weather"] = pl(0, 0, 22 * k)


def fob(v, xy, turn, k=1.0):
    pl = Place(v, xy, turn)
    w, h, z = 23 * k, 34 * k, 7 * k
    body = rounded(w, h, 8 * k)
    v.out.append('<g class="t-garage">')
    # a key on the ring first, under the remote's end
    kp = Place(v, pl(-3 * k, 31 * k)[:2], turn + 38)
    shadow(kp, [(-8 * k, 0), (8 * k, 0), (3 * k, 36 * k), (-3 * k, 36 * k)], 2)
    blade = [(-2.2, 7), (2.2, 7), (2.2, 25), (.9, 27.5), (-1, 27.5), (-2.2, 25.6), (-1.1, 23.6), (-2.2, 21.6), (-1.1, 19.4), (-2.2, 17), (-1.4, 15), (-2.2, 13)]
    v.face([kp(a * k, b * k, 1.4 * k) for a, b in blade], 9, " hl")
    v.line([kp(.5 * k, 8 * k, 1.5 * k), kp(.5 * k, 24.5 * k, 1.5 * k)], "cut")
    solid(kp, rounded(14 * k, 12 * k, 5 * k, 0, 2.5 * k), .5, 1.4 * k, .66, .3)
    v.out.append('<path class="hole" d="%s"/>' % v.d([kp(a, b, 2 * k) for a, b in circle(2.1 * k, 0, 0, 16)]))
    ring = [pl(a, b, 2.4 * k) for a, b in circle(8.6 * k, 0, 24.5 * k, 36)]
    shadow(pl, body, 9 * k)
    v.line(ring, "ring", True); v.line(ring, "ring-hi", True)
    solid(pl, rounded(9 * k, 8 * k, 3 * k, 0, h / 2), 1.4 * k, 3 * k, .4, .6 * k)
    solid(pl, body, 0, z, .46, 2 * k)
    v.line([pl(x, y, z + .02) for x, y in rounded(w - 6.4 * k, 14.5 * k, 5 * k, 0, 4.5 * k)], "cut", True)
    solid(pl, rounded(w - 7.4 * k, 13.4 * k, 4.6 * k, 0, 4.5 * k), z, 1.3 * k, .8, .7 * k)
    for x in (-4.1, 4.1):
        solid(pl, rounded(6.6 * k, 5.4 * k, 2.2 * k, x * k, -7.6 * k), z, 1 * k, .62, .5 * k)
    v.out.append('<path class="led" d="%s"/>' % v.d([pl(x, y, z) for x, y in circle(.9 * k, 0, 13.4 * k, 10)]))
    v.out.append('</g>')
    I = lambda pts, close=False, cls="": v.inside("garage", pts, close, cls)
    I([pl(x, y, 3 * k) for x, y in rounded(w - 5 * k, h - 5 * k, 5.6 * k)], True)
    I([pl(x, y, 3 * k) for x, y in circle(5.4 * k, 0, -5.8 * k, 24)], True)                       # its coin cell
    I([pl(x, y, 3 * k) for x, y in rounded(5 * k, 4 * k, .5 * k, -3 * k, 4.4 * k)], True, "f")
    loop = [(2, 4.4), (7, 4.4), (7, 11), (4.6, 13), (-4.6, 13), (-7, 11), (-7, 8.6), (-3, 8.6)]
    I([pl(x * k, y * k, 3 * k) for x, y in loop], False, "b")                                       # the aerial is a track on the board
    v.src["garage"] = pl(0, 4 * k); v.mid["garage"] = pl(0, 3 * k, 4 * k)


def card(v, xy, turn, k=1.0):
    pl = Place(v, xy, turn)
    w, h = 48 * k, 30 * k
    v.out.append('<g class="t-card">')
    # its strap, a loop on the table
    pts = []
    for i in range(41):
        t = i / 40 * 2 * math.pi
        pts.append(pl(-w / 2 - (17 - 15 * math.cos(t) - 4 * math.cos(2 * t)) * k - 5 * k, (15 * math.sin(t) + 5 * math.sin(2 * t)) * k, .4))
    v.line(pts, "strap-sh"); v.line(pts, "strap"); v.line(pts, "strap-hi")
    shadow(pl, rounded(w, h, 3 * k), 2.6)
    solid(pl, rounded(6.4 * k, 4.4 * k, 1 * k, -w / 2 - 2.6 * k, 0), .2, 1.1 * k, .6, .3)
    solid(pl, rounded(w, h, 3 * k), 0, 1.1 * k, .92, .35 * k)
    z = 1.12 * k
    v.out.append('<path class="hole" d="%s"/>' % v.d([pl(x, y, z) for x, y in rounded(1.9 * k, 7 * k, .9 * k, -w / 2 + 3 * k, 0)]))
    v.out.append('<path class="ink" d="%s"/>' % v.d([pl(x, y, z) for x, y in rounded(11 * k, 13 * k, 1 * k, -10 * k, -1 * k)]))
    head = circle(2.4 * k, -10 * k, 1.4 * k, 16); chest = [(-14, -7), (-14, -5), (-12.4, -2.6), (-7.6, -2.6), (-6, -5), (-6, -7)]
    v.out.append('<path class="pale" d="%s"/>' % v.d([pl(x, y, z) for x, y in head])); v.out.append('<path class="pale" d="%s"/>' % v.d([pl(x * k, y * k, z) for x, y in chest]))
    for y, l in ((5, 19), (1.6, 13), (-1.8, 16), (-7, 8)):
        v.line([pl(-1 * k, y * k, z), pl((-1 + l) * k, y * k, z)], "print")
    v.out.append('</g>')
    I = lambda pts, close=False, cls="": v.inside("card", pts, close, cls)
    I([pl(x, y, .6) for x, y in spiral(41 * k, 24 * k, 5 * k, 5, 1.25 * k, 1.5 * k, 0)], False, "b")
    I([pl(x, y, .6) for x, y in rounded(4.4 * k, 4.4 * k, .5 * k, 13 * k, -5 * k)], True, "f")
    v.src["card"] = pl(1.5 * k, 0); v.mid["card"] = pl(0, 0)
    v.card = [pl(1, 0)[i] - pl(0, 0)[i] for i in (0, 1)] + [w / 2, h / 2, 3 * k]


def remote(v, xy, turn, k=1.0):
    """The end that sends is at +y."""
    pl = Place(v, xy, turn)
    w, h, z = 21 * k, 80 * k, 6.5 * k
    v.out.append('<g class="t-tv">')
    body = rounded(w, h, 6 * k)
    shadow(pl, body, 8 * k)
    solid(pl, body, 0, z, .36, 1.9 * k)
    def b(x, y, r, m=.62):                                      # a round button: its side, and its top a little higher
        v.face([pl(p, q, z) for p, q in circle(r * k, x * k, y * k, 10)], 2)
        v.face([pl(p, q, z + .8 * k) for p, q in circle(r * k, x * k, y * k, 10)], tone(m, (0, 0, 1)))
    v.out.append('<g class="power">'); b(-5.6, 33, 2); v.out.append('</g>')
    b(5.6, 33, 2)
    for r in range(3):
        for c in (-5.6, 0, 5.6):
            b(c, 26 - r * 5.4, 1.75, .56)
    solid(pl, circle(7.6 * k, 0, 1.4 * k, 32), z, .9 * k, .58, .4 * k); solid(pl, circle(3.3 * k, 0, 1.4 * k, 20), z + .9 * k, .4 * k, .82, .2 * k)
    for x in (-5.2, 5.2):
        solid(pl, rounded(4.2 * k, 12 * k, 2 * k, x * k, -16 * k), z, .8 * k, .6, .3 * k, edge=False)
    b(0, -12, 1.75); b(0, -20, 1.75)
    for c in (-5.6, 0, 5.6):
        b(c, -28, 1.5, .5)
    v.out.append('</g>')
    I = lambda pts, close=False, cls="": v.inside("tv", pts, close, cls)
    I([pl(x, y, 3 * k) for x, y in rounded(w - 5 * k, h - 8 * k, 2 * k)], True)
    I([pl(x, y, 3 * k) for x, y in rounded(6 * k, 5 * k, .5 * k, 0, 16 * k)], True, "f")
    I([pl(-1.2 * k, 18.5 * k, 3 * k), pl(-1.2 * k, 34 * k, 3 * k)]); I([pl(1.2 * k, 18.5 * k, 3 * k), pl(1.2 * k, 34 * k, 3 * k)])
    I([pl(x * k, y * k, 3 * k) for x, y in [(-2.4, 34), (2.4, 34), (2.4, 38)] + [(2.4 * math.cos(math.pi * i / 10), 38 + 2.6 * math.sin(math.pi * i / 10)) for i in range(11)]], True, "b")
    for y in (-10, -23):
        I([pl(x, q, 3 * k) for x, q in rounded(8 * k, 11 * k, 1 * k, 0, y * k)], True)
    v.src["tv"] = pl(0, h / 2); v.mid["tv"] = pl(0, 4 * k, 3 * k); v.tv = [pl(0, 1)[i] - pl(0, 0)[i] for i in (0, 1)]


def draw():
    v = View()
    v.src, v.mid, v.table = {}, {}, 176
    sensor(v, v.at(165, 372), -14)
    router(v, v.at(388, 352), -20)
    remote(v, v.at(655, 428), -100)
    card(v, v.at(610, 558), -20)
    fob(v, v.at(265, 545), 8)
    return v


def svg(v):
    """Two drawings of one size: the things, with js/front.js's marks (where a signal starts on the table, and a thing's
    middle), and what the circle shows inside them. "still" is for a page without script: a few rings that stand."""
    names = ("weather", "wifi", "tv", "card", "garage")
    group = lambda q: "".join('<g class="t-%s">%s</g>' % (n, q(n)) for n in names)
    inner = group(lambda n: "".join('<path%s d="%s"/>' % (' class="%s"' % c if c else "", d) for c, d in v.inner[n]))
    marks = group(lambda n: "".join('<circle cx="%.0f" cy="%.0f" r=".5"/>' % v.p(*q[n]) for q in (v.src, v.mid)))
    def still(n):
        x, y, _ = v.src[n]
        ring = lambda r: '<path d="%s"/>' % v.d([(x + a, y + b, 0) for a, b in circle(r, n=36)])
        if n == "tv":
            a = math.atan2(v.tv[1], v.tv[0])
            arc = lambda r: [(x + r * math.cos(a + i * .08), y + r * math.sin(a + i * .08), 0) for i in range(-5, 6)]
            return "".join('<path class="ir" d="%s"/>' % v.d(arc(r), False) for r in (12, 24, 36, 48))
        return "".join(map(ring, {"wifi": (40, 49.5, 59), "weather": (26,), "garage": (36,), "card": ()}[n]))
    head = '<svg class="%s" viewBox="0 0 %d %d" aria-hidden="true" focusable="false">'
    return ((head + '<g class="still">%s</g>%s<g class="marks">%s</g></svg>') % ("scene", v.w, v.h, group(still), "".join(v.out), marks)
            + (head + '%s</svg>\n') % ("inner", v.w, v.h, inner))


def homography(quad, w=320, h=240):
    """The numbers of a CSS matrix3d that lays a w by h picture on these four corners."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = quad
    dx1, dx2, sx = x1 - x2, x3 - x2, x0 - x1 + x2 - x3
    dy1, dy2, sy = y1 - y2, y3 - y2, y0 - y1 + y2 - y3
    q = dx1 * dy2 - dx2 * dy1
    g, k = (sx * dy2 - dx2 * sy) / q, (dx1 * sy - sx * dy1) / q
    return [(x1 - x0 + g * x1) / w, (y1 - y0 + g * y1) / w, 0, g / w, (x3 - x0 + k * x3) / h, (y3 - y0 + k * y3) / h, 0, k / h, 0, 0, 1, 0, x0, y0, 0, 1]


def cut():
    """The D2 without the table it was rendered on. The outline is drawn by hand, in the render's pixels at 1800 wide."""
    from PIL import Image, ImageDraw, ImageFilter
    parts = [
        [(316, 238), (317, 228), (323, 220), (331, 215.5), (339, 214.5), (349, 216.5), (358, 223), (364, 233), (383, 275), (385, 285), (384, 295), (400, 338), (430, 415), (463, 501), (500, 598), (540, 706), (541, 720), (530, 738), (505, 746.5), (486, 742), (478, 728), (440, 616), (402, 500), (368, 400), (336, 308), (331, 295)],
        [(486, 742), (491, 765), (497, 777), (503, 786), (508, 800), (524, 824), (592, 806), (578, 780), (562, 757), (556, 744), (542, 726), (505, 740)],
        [(942, 100), (944.5, 88), (953, 77), (967, 72), (980, 77), (988, 88), (989.5, 98), (985, 125), (981, 150), (978, 163), (973, 175), (945, 303), (926, 403), (908, 502), (897, 570), (885, 638), (865, 645), (835, 638), (824, 628), (829, 602), (853, 500), (879, 400), (902, 300), (928, 172), (929, 152), (933, 137)],
        [(835, 634), (820, 645), (809, 657), (807, 675), (812, 692), (822, 706), (838, 724), (907, 704), (894, 674), (891, 661), (880, 648), (878, 634)],
        [(483, 885), (483, 868), (488, 848), (501, 832), (520, 822), (590, 801), (800, 742), (1100, 658.5), (1106, 654), (1109, 643), (1120, 637), (1226, 609.5), (1236, 610.5), (1246, 616), (1405, 769), (1413, 782), (1417.5, 800), (1417, 825), (1413, 895), (1409, 910), (1400, 918.5), (1281, 957), (1002, 1034), (723, 1112), (660, 1131), (636, 1138), (624, 1138.5), (614, 1132), (560, 1053), (492, 953), (484.5, 930), (482.5, 905)],
    ]
    to = os.path.join(ROOT, "img", "d2", "front")
    os.makedirs(to, exist_ok=True)
    for t in ("", "-light"):
        im = Image.open(os.path.join(ROOT, "img", "d2", "render", "hero-smoke-2700%s.webp" % t)).convert("RGB")
        k = 6                                                   # the mask is drawn at four times the picture's size
        m = Image.new("L", ((BOX[2] - BOX[0]) * k, (BOX[3] - BOX[1]) * k), 0)
        for q in parts:
            ImageDraw.Draw(m).polygon([((x - BOX[0]) * k, (y - BOX[1]) * k) for x, y in q], fill=255)
        im = im.crop([int(q * 1.5) for q in BOX])
        im.putalpha(m.resize(im.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(.7)))
        for w in (640, 1280):
            s = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)
            f = os.path.join(to, "d2-%d%s.webp" % (w, t))
            s.save(f, "WEBP", quality=84, method=6, alpha_quality=90)
            print(f, os.path.getsize(f))


def meter():
    """The strip further down the front page: one meter, and how much of a wave of each radio fits in it."""
    rows = (("125 kHz", "older key cards", 2398, "2.4 km"), ("13.56 MHz", "tap cards, NFC", 22.1, "22 m"), ("315 MHz", "garage remotes", .952, "95 cm"),
            ("433 MHz", "weather sensors", .691, "69 cm"), ("915 MHz", "LoRa messages", .328, "33 cm"), ("2.4 GHz", "Wi-Fi, Bluetooth", .123, "12 cm"), ("5 GHz", "Wi-Fi", .0545, "5 cm"))
    out = ""
    for band, use, wave, length in rows:
        # a sine from quarter waves is close enough to the eye as one curve for each half wave; long waves are a piece of one
        n, d = 1000 / (wave * 1000) * 2, ""
        if n > 1:
            half = wave * 500
            d = "M0 20" + "".join("q%.4g %d %.4g 0" % (half / 2, -32 if i % 2 == 0 else 32, half) for i in range(math.ceil(n)))
        else:
            d = "M0 20" + "".join("L%d %.4g" % (x, 20 - 16 * math.sin(2 * math.pi * x / (wave * 1000))) for x in range(100, 1001, 100))
        out += ('<li><b>%s</b><span>%s</span><svg viewBox="0 0 1000 40" preserveAspectRatio="none" aria-hidden="true"><path d="%s"/></svg><i>%s</i></li>\n'
                % (band, use, d, length))
    return '<ul class="meter">\n' + out + '</ul>\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cut", action="store_true", help="also cut the D2 out of the renders again (needs Pillow)")
    if ap.parse_args().cut:
        cut()
    with open(os.path.join(HERE, "data", "front-meter.html"), "w", encoding="utf-8") as o:
        o.write(meter())
    v = draw()
    f = os.path.join(HERE, "data", "front.svg")
    with open(f, "w", encoding="utf-8") as o:
        o.write(svg(v))
    print(f, os.path.getsize(f))
    print("for css/front.css, the D2 at", ["%.1f" % q for q in ((BOX[0] - v.ox) * v.s, (BOX[1] - v.oy) * v.s, (BOX[2] - BOX[0]) * v.s)])
    print("for js/front.js, the table to the drawing", [[float("%.6g" % q) for q in r] for r in v.matrix()])
    print("the panel on the drawing: matrix3d", ",".join("%.6g" % q for q in homography([((x - BOX[0]) * v.s, (y - BOX[1]) * v.s) for x, y in SCREEN])))
    print("the card, along its long side", ["%.4f" % q for q in v.card], "where the TV remote points", ["%.4f" % q for q in v.tv])


if __name__ == "__main__":
    main()
