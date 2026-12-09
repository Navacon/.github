"""A small 3D-to-ASCII renderer for the crane banner. Pure Python, no dependencies.

Same idea as ahrazkk/ahrazkk tools/ascii3d.py (shoot a ray through every
character cell, shade what it hits, pick a character by brightness), with two
changes that suit a building site better than a cat:

* Oblique projection. A world point (x, y, z) lands on screen at
  u = x + A*z, v = y + B*z (z grows away from you). Horizontal lines stay
  horizontal and upright lines stay upright, so the crane's jib and the row of
  letters read cleanly, while depth runs off up-and-right like a classic 3D
  block-letter drawing. Every box shows its front, top and right faces.
* Two kinds of thing. Steel members (mast, jib, beams, ropes) are thin lines,
  drawn with characters that follow their direction: | / \\ = - _ '.
  Solid things (counterweights, cab, slab, pallet, pipes, the letters) are
  ray-cast with 3x3 samples per cell and shaded with a density ramp.

Every cell keeps a depth, so nearer things hide farther ones.
"""
import math

CW, CH = 4.2, 7.0          # one character cell in px: 0.6em wide, 7px font, 7px line
A, B = 0.6, 0.4            # oblique depth direction (screen units per unit of z)
RAMP = " .:-=+*#%@"
LIGHT = (lambda x, y, z: (x / math.hypot(x, y, z), y / math.hypot(x, y, z), z / math.hypot(x, y, z)))(-0.35, 0.55, -0.76)


class View:
    """World units -> px. y0 is the px row of the ground (y = 0)."""

    def __init__(self, x0, y0, k):
        self.x0, self.y0, self.k = x0, y0, k

    def px(self, x, y, z):
        return self.x0 + self.k * (x + A * z), self.y0 - self.k * (y + B * z)

    def uv(self, px, py):
        return (px - self.x0) / self.k, (self.y0 - py) / self.k


class Canvas:
    def __init__(self, cols, rows):
        self.cols, self.rows = cols, rows
        self.ch = [[" "] * cols for _ in range(rows)]
        self.layer = [[None] * cols for _ in range(rows)]
        self.depth = [[math.inf] * cols for _ in range(rows)]

    def put(self, c, r, ch, layer, z, bias=0.0):
        if 0 <= r < self.rows and 0 <= c < self.cols and z - bias < self.depth[r][c]:
            self.ch[r][c], self.layer[r][c], self.depth[r][c] = ch, layer, z - bias

    def text(self):
        return ["".join(row).rstrip() for row in self.ch]


# ---------------------------------------------------------------- lines

STYLES = {
    #          horizontal  upright  /    \
    "heavy": ("=",        "|",     "/", "\\"),
    "light": (None,       ":",     "/", "\\"),
    "rope":  (None,       "|",     "/", "\\"),
}


def _flat(frac):
    """Character for a near-horizontal line by where it crosses the cell."""
    return "'" if frac < 0.3 else "_" if frac > 0.7 else "-"


def line(cv, view, p0, p1, layer, style="heavy", bias=0.02):
    x0, y0 = view.px(*p0)
    x1, y1 = view.px(*p1)
    ang = math.degrees(math.atan2(-(y1 - y0), x1 - x0)) % 180
    kind = 0 if ang < 18 or ang >= 162 else 2 if ang < 68 else 1 if ang < 112 else 3
    glyph = STYLES[style][kind]
    c0, r0, c1, r1 = x0 / CW, y0 / CH, x1 / CW, y1 / CH
    n = max(1, int(math.ceil(max(abs(c1 - c0), abs(r1 - r0)))))
    seen = set()
    for i in range(n + 1):
        t = i / n
        cx, cy = c0 + (c1 - c0) * t, r0 + (r1 - r0) * t
        c, r = int(math.floor(cx)), int(math.floor(cy))
        if (c, r) in seen:
            continue
        seen.add((c, r))
        z = p0[2] + (p1[2] - p0[2]) * t
        g = glyph if glyph else _flat(cy - r)
        cv.put(c, r, g, layer, z, bias)


# ---------------------------------------------------------------- solids

def ray_box(o, d, lo, hi):
    """Slab test. Returns (t, axis, sign) of the entry face, or None."""
    tn, tf, face = -math.inf, math.inf, None
    for ax in range(3):
        if abs(d[ax]) < 1e-12:
            if o[ax] < lo[ax] or o[ax] > hi[ax]:
                return None
            continue
        t1, t2 = (lo[ax] - o[ax]) / d[ax], (hi[ax] - o[ax]) / d[ax]
        sign = -1
        if t1 > t2:
            t1, t2, sign = t2, t1, 1
        if t1 > tn:
            tn, face = t1, (ax, sign)
        tf = min(tf, t2)
        if tn > tf:
            return None
    return tn, face[0], face[1]


class Box:
    def __init__(self, lo, hi):
        self.lo, self.hi = lo, hi

    def corners(self):
        return [(x, y, z) for x in (self.lo[0], self.hi[0]) for y in (self.lo[1], self.hi[1]) for z in (self.lo[2], self.hi[2])]

    def hit(self, u, v):
        # ray: (u - A s, v - B s, s), s = depth
        h = ray_box((u, v, 0.0), (-A, -B, 1.0), self.lo, self.hi)
        if not h:
            return None
        s, ax, sign = h
        n = [0.0, 0.0, 0.0]
        n[ax] = float(sign)
        return s, tuple(n), 0.0


class Pipe:
    """A hollow pipe lying along x (left to right). Its right end is open and faces you a little."""

    def __init__(self, x0, x1, cy, cz, r, r_in):
        self.x0, self.x1, self.cy, self.cz, self.r, self.ri = x0, x1, cy, cz, r, r_in

    def corners(self):
        return [(x, self.cy + sy * self.r, self.cz + sz * self.r) for x in (self.x0, self.x1) for sy in (-1, 1) for sz in (-1, 1)]

    def hit(self, u, v):
        best = None
        # the open right end: plane x = x1
        s = (u - self.x1) / A
        ey, ez = v - B * s - self.cy, s - self.cz
        d = math.hypot(ey, ez)
        if d <= self.r:
            if d >= self.ri:
                best = (s, (1.0, 0.0, 0.0), 0.42)
            else:
                best = (s + 0.3, (1.0, 0.0, 0.0), -9.0)        # the dark bore, drawn blank
        # the barrel: (v - B s - cy)^2 + (s - cz)^2 = r^2
        q = v - self.cy
        qa, qb, qc = B * B + 1.0, -2.0 * (B * q + self.cz), q * q + self.cz * self.cz - self.r * self.r
        disc = qb * qb - 4 * qa * qc
        if disc >= 0:
            s = (-qb - math.sqrt(disc)) / (2 * qa)
            if self.x0 <= u - A * s <= self.x1 and (best is None or s < best[0]):
                best = (s, (0.0, (q - B * s) / self.r, (s - self.cz) / self.r), 0.0)
        return best


class EndPipe:
    """A hollow pipe pointing straight away from you (along z). Its open near end faces you as a
    full ring, so a stack of them reads as pipe even at a 7 px font."""

    def __init__(self, cx, cy, z0, z1, r, r_in):
        self.cx, self.cy, self.z0, self.z1, self.r, self.ri = cx, cy, z0, z1, r, r_in

    def corners(self):
        return [(self.cx + sx * self.r, self.cy + sy * self.r, z) for z in (self.z0, self.z1) for sx in (-1, 1) for sy in (-1, 1)]

    def hit(self, u, v):
        best = None
        # the open near end: plane z = z0, a ring with a dark bore
        ex, ey = u - A * self.z0 - self.cx, v - B * self.z0 - self.cy
        d = math.hypot(ex, ey)
        if d <= self.r:
            if d >= self.ri:
                return (self.z0, (0.0, 0.0, -1.0), 0.0)
            best = (self.z0 + 0.3, (0.0, 0.0, -1.0), -9.0)      # the bore, drawn blank
        # the barrel: (p - A z)^2 + (q - B z)^2 = r^2, nearest root
        p, q = u - self.cx, v - self.cy
        qa, qb, qc = A * A + B * B, -2.0 * (A * p + B * q), p * p + q * q - self.r * self.r
        disc = qb * qb - 4 * qa * qc
        if disc >= 0:
            z = (-qb - math.sqrt(disc)) / (2 * qa)
            if self.z0 <= z <= self.z1 and (best is None or z < best[0]):
                best = (z, ((p - A * z) / self.r, (q - B * z) / self.r, 0.0), 0.0)
        return best


def shade(n, extra=0.0):
    lam = max(0.0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2])
    return max(0.0, min(1.0, 0.16 + 0.84 * lam + extra))


def ramp(val):
    """Brightness 0..1 -> character. Exactly 0 is a deliberate blank (it still hides what is behind)."""
    k = len(RAMP) - 1
    if val <= 0.0:
        return " "
    return RAMP[max(1, min(k, int(round(val * k))))]


def solid(cv, view, shapes, layer, ss=3, cover=0.42, lift=0.0, bias=0.0):
    """Ray-cast a group of shapes (nearest hit wins) into the canvas."""
    pts = [view.px(*p) for s in shapes for p in s.corners()]
    c_lo = max(0, int(min(p[0] for p in pts) / CW) - 1)
    c_hi = min(cv.cols - 1, int(max(p[0] for p in pts) / CW) + 1)
    r_lo = max(0, int(min(p[1] for p in pts) / CH) - 1)
    r_hi = min(cv.rows - 1, int(max(p[1] for p in pts) / CH) + 1)
    for r in range(r_lo, r_hi + 1):
        for c in range(c_lo, c_hi + 1):
            hits, tot, zmin = 0, 0.0, math.inf
            for j in range(ss):
                for i in range(ss):
                    u, v = view.uv((c + (i + 0.5) / ss) * CW, (r + (j + 0.5) / ss) * CH)
                    best = None
                    for s in shapes:
                        h = s.hit(u, v)
                        if h and (best is None or h[0] < best[0]):
                            best = h
                    if best:
                        hits += 1
                        tot += shade(best[1], best[2] + lift)
                        zmin = min(zmin, best[0])
            if hits >= cover * ss * ss:
                cv.put(c, r, ramp(tot / hits), layer, zmin, bias)


# ---------------------------------------------------------------- 3D block letters

GLYPHS = {
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "V": ["#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
}
DEPTH = 1.6     # how thick each letter is


def letter_boxes(ch):
    rows = GLYPHS[ch]
    out = []
    for j, row in enumerate(rows):
        y = len(rows) - 1 - j
        for i, cell in enumerate(row):
            if cell == "#":
                out.append(((i - 2.5, y, -DEPTH / 2), (i - 1.5, y + 1, DEPTH / 2)))
    return out


def letter_sprite(ch, theta_deg, k, cols, rows, ci, rb, ss=3, cover=0.42):
    """Render one letter turned theta about its upright axis.

    The axis foot (bottom centre of the letter) sits on the corner of cell
    (ci, rb): ci columns from the left, rb rows from the top. Returns rows of text.
    """
    th = math.radians(theta_deg)
    ct, st = math.cos(th), math.sin(th)
    boxes = letter_boxes(ch)

    def to_local(x, y, z):          # inverse of a turn about y
        return ct * x - st * z, y, st * x + ct * z

    def to_world(x, y, z):
        return ct * x + st * z, y, -st * x + ct * z

    d_l = to_local(-A, -B, 1.0)
    grid = []
    for r in range(rows):
        line_ = []
        for c in range(cols):
            hits, tot = 0, 0.0
            for j in range(ss):
                for i in range(ss):
                    u = ((c + (i + 0.5) / ss) - ci) * CW / k
                    v = (rb - (r + (j + 0.5) / ss)) * CH / k
                    o_l = to_local(u, v, 0.0)
                    best = None
                    for lo, hi in boxes:
                        h = ray_box(o_l, d_l, lo, hi)
                        if h and (best is None or h[0] < best[0]):
                            best = h
                    if best:
                        n = [0.0, 0.0, 0.0]
                        n[best[1]] = float(best[2])
                        hits += 1
                        tot += shade(to_world(*n), 0.06)
            line_.append(ramp(tot / hits) if hits >= cover * ss * ss else " ")
        grid.append("".join(line_))
    return grid
