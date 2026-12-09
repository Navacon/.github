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
  Solid things (counterweights, cab, slab, pallet, pipes) are
  ray-cast with 3x3 samples per cell and shaded with a density ramp.

Every cell keeps a depth, so nearer things hide farther ones.

The Navacon wordmark letters and the chevron mark are cut from the real logo
(tools/logo_mask.txt, see tools/logo.py) and extruded into slabs (MaskPrism), then
shaded the same way; front faces and side faces are kept apart so each can take its
own colour.
"""
import math

FONT = 7.0                 # px; one character cell is 0.6em wide and one line tall.
                           # 7 px, not 6: at 6 px the grid has a third more glyphs and the banner
                           # measured about twice as slow per frame in headless Chrome (2026-12-09).
CW, CH = 0.6 * FONT, FONT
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
    "ladder": (None,      "H",     "/", "\\"),
    "rail":  ("-",        ":",     "/", "\\"),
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

    def __init__(self, cx, cy, z0, z1, r, r_in, bore=True, tone=0.0):
        self.cx, self.cy, self.z0, self.z1, self.r, self.ri, self.bore, self.tone = cx, cy, z0, z1, r, r_in, bore, tone

    def corners(self):
        return [(self.cx + sx * self.r, self.cy + sy * self.r, z) for z in (self.z0, self.z1) for sx in (-1, 1) for sy in (-1, 1)]

    def hit(self, u, v):
        best = None
        # the open near end: plane z = z0, a ring with a dark bore
        ex, ey = u - A * self.z0 - self.cx, v - B * self.z0 - self.cy
        d = math.hypot(ex, ey)
        if d <= self.r:
            if d >= self.ri:
                return (self.z0, (0.0, 0.0, -1.0), self.tone)
            if not self.bore:                                    # a socket: look on through it
                return None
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


def bell_pipe(cx, cy, z0, z1, r, r_in, rb, bl, near=True):
    """A sewer pipe pointing away from you with a bell (socket): a wider collar of radius rb and
    length bl. near=True puts the bell towards you, so you look into the socket and see the
    pipe's own end ring and bore through it; near=False puts it at the far end, where its
    collar shows round the barrel."""
    if near:
        # the bell's face is shaded darker than the pipe's end ring inside it, so the two rings read apart
        return [EndPipe(cx, cy, z0, z0 + bl, rb, r, bore=False, tone=-0.3), EndPipe(cx, cy, z0 + bl, z1, r, r_in)]
    return [EndPipe(cx, cy, z0, z1, r, r_in), EndPipe(cx, cy, z1 - bl, z1, rb, r, bore=False)]


class Cyl:
    """A solid upright cylinder (axis along y), for the slewing ring. Its top shows."""

    def __init__(self, cx, cz, r, y0, y1):
        self.cx, self.cz, self.r, self.y0, self.y1 = cx, cz, r, y0, y1

    def corners(self):
        return [(self.cx + sx * self.r, y, self.cz + sz * self.r) for y in (self.y0, self.y1) for sx in (-1, 1) for sz in (-1, 1)]

    def hit(self, u, v):
        best = None
        s = (v - self.y1) / B                          # top cap, plane y = y1
        if math.hypot(u - A * s - self.cx, s - self.cz) <= self.r:
            best = (s, (0.0, 1.0, 0.0), 0.0)
        p = u - self.cx                                # side: (p - A s)^2 + (s - cz)^2 = r^2
        qa, qb, qc = A * A + 1.0, -2.0 * (A * p + self.cz), p * p + self.cz * self.cz - self.r * self.r
        disc = qb * qb - 4 * qa * qc
        if disc >= 0:
            s = (-qb - math.sqrt(disc)) / (2 * qa)
            if self.y0 <= v - B * s <= self.y1 and (best is None or s < best[0]):
                best = (s, ((p - A * s) / self.r, 0.0, (s - self.cz) / self.r), 0.0)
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


def solid(cv, view, shapes, layer, ss=3, cover=0.42, lift=0.0, bias=0.0, front=None, side_layer=None):
    """Ray-cast a group of shapes (nearest hit wins) into the canvas.

    front, if given, is the one character for cells that mostly see a plain face pointing at
    you (as the letters use '#'); side_layer, if given, is the colour class for cells that
    mostly see anything else (barrels, tops, sides), so a face and its sides read apart."""
    pts = [view.px(*p) for s in shapes for p in s.corners()]
    c_lo = max(0, int(min(p[0] for p in pts) / CW) - 1)
    c_hi = min(cv.cols - 1, int(max(p[0] for p in pts) / CW) + 1)
    r_lo = max(0, int(min(p[1] for p in pts) / CH) - 1)
    r_hi = min(cv.rows - 1, int(max(p[1] for p in pts) / CH) + 1)
    for r in range(r_lo, r_hi + 1):
        for c in range(c_lo, c_hi + 1):
            hits, tot, zmin, nf, nf0 = 0, 0.0, math.inf, 0, 0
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
                        if best[1][2] < -0.9:
                            nf += 1
                            nf0 += best[2] == 0.0
            if hits >= cover * ss * ss:
                ch = front if (front and 2 * nf0 >= hits) else ramp(tot / hits)
                lay = side_layer if (side_layer and 2 * nf < hits) else layer
                cv.put(c, r, ch, lay, zmin, bias)


# ---------------------------------------------------------------- extruded logo shapes

class MaskPrism:
    """A flat shape cut from the logo mask and pushed back into a slab, like a sign letter.

    pix is a set of (x, y) mask pixels; scale is world units per pixel. Mask pixel
    (ox, oy) lands on local (0, 0); y grows up. The slab runs from z0 to z1 (front, back).
    Rays are marched through the slab: the front face is hit where the shape covers the
    entry point, else the first step that lands inside gives a side face, and its normal
    comes from the slope of a slightly blurred copy of the mask.
    """

    def __init__(self, pix, scale, ox, oy, z0, z1):
        xs = [x for x, _ in pix]
        ys = [y for _, y in pix]
        self.x0, self.y0 = min(xs) - 3, min(ys) - 3
        self.w, self.h = max(xs) - self.x0 + 4, max(ys) - self.y0 + 4
        self.grid = [[False] * self.w for _ in range(self.h)]
        for x, y in pix:
            self.grid[y - self.y0][x - self.x0] = True
        self.s, self.ox, self.oy, self.z0, self.z1 = scale, ox, oy, z0, z1
        # bounds in the local frame
        self.lx0, self.lx1 = (self.x0 - ox) * scale, (self.x0 + self.w - ox) * scale
        self.ly0, self.ly1 = (oy - self.y0 - self.h) * scale, (oy - self.y0) * scale
        self._blur = None

    def inside(self, x, y):
        gx = int(math.floor(self.ox + x / self.s)) - self.x0
        gy = int(math.floor(self.oy - y / self.s)) - self.y0
        return 0 <= gx < self.w and 0 <= gy < self.h and self.grid[gy][gx]

    def _field(self):
        if self._blur is None:
            r, w, h = 2, self.w, self.h
            f = [[0.0] * w for _ in range(h)]
            for y in range(h):
                for x in range(w):
                    n = t = 0
                    for yy in range(max(0, y - r), min(h, y + r + 1)):
                        row = self.grid[yy]
                        for xx in range(max(0, x - r), min(w, x + r + 1)):
                            t += row[xx]
                            n += 1
                    f[y][x] = t / n
            self._blur = f
        return self._blur

    def normal(self, x, y):
        f = self._field()
        gx = min(self.w - 2, max(1, int(math.floor(self.ox + x / self.s)) - self.x0))
        gy = min(self.h - 2, max(1, int(math.floor(self.oy - y / self.s)) - self.y0))
        nx = -(f[gy][gx + 1] - f[gy][gx - 1])
        ny = f[gy + 1][gx] - f[gy - 1][gx]
        m = math.hypot(nx, ny)
        return (nx / m, ny / m, 0.0) if m > 1e-9 else (0.0, 1.0, 0.0)

    def ray(self, o, d):
        """First hit of the ray o + t d (local frame, d[2] > 0): (t, normal) or None."""
        t0, t1 = (self.z0 - o[2]) / d[2], (self.z1 - o[2]) / d[2]
        ax, ay = o[0] + t0 * d[0], o[1] + t0 * d[1]
        bx, by = o[0] + t1 * d[0], o[1] + t1 * d[1]
        if max(ax, bx) < self.lx0 or min(ax, bx) > self.lx1 or max(ay, by) < self.ly0 or min(ay, by) > self.ly1:
            return None
        if self.inside(ax, ay):
            return t0, (0.0, 0.0, -1.0)
        n = max(2, int(math.hypot(bx - ax, by - ay) / (0.7 * self.s)) + 1)
        prev = t0
        for i in range(1, n + 1):
            t = t0 + (t1 - t0) * i / n
            if self.inside(o[0] + t * d[0], o[1] + t * d[1]):
                lo, hi = prev, t
                for _ in range(5):
                    m = (lo + hi) / 2
                    if self.inside(o[0] + m * d[0], o[1] + m * d[1]):
                        hi = m
                    else:
                        lo = m
                return hi, self.normal(o[0] + hi * d[0], o[1] + hi * d[1])
            prev = t
        return None


class Placed:
    """A MaskPrism set in the world without turning: its local origin sits at world (X, Y, 0)."""

    def __init__(self, prism, X, Y):
        self.p, self.X, self.Y = prism, X, Y

    def corners(self):
        p = self.p
        return [(self.X + x, self.Y + y, z) for x in (p.lx0, p.lx1) for y in (p.ly0, p.ly1) for z in (p.z0, p.z1)]

    def hit(self, u, v):
        h = self.p.ray((u - self.X, v - self.Y, 0.0), (-A, -B, 1.0))
        return (h[0], h[1], 0.0) if h else None


def face_cells(hit_at, cols, rows, ss=3, cover=0.42, lift=0.0, front=None):
    """Ray-cast a grid of cells. hit_at(c, r) -> (t, normal) or None, with c, r fractional cells.

    Returns {(r, c): (char, face, depth)}; face is "f" when most hits are on the front face
    (the one facing you), else "s" (a side: the slab's top, right or inner edges).
    front, if given, is the one character every front-face cell uses, so a face reads as one
    solid colour (the way the printed logo does) instead of a shaded texture."""
    out = {}
    for r in range(rows):
        for c in range(cols):
            hits, tot, nfront, zmin = 0, 0.0, 0, math.inf
            for j in range(ss):
                for i in range(ss):
                    h = hit_at(c + (i + 0.5) / ss, r + (j + 0.5) / ss)
                    if h:
                        hits += 1
                        tot += shade(h[1], lift)
                        nfront += h[1][2] < -0.9
                        zmin = min(zmin, h[0])
            if hits >= cover * ss * ss:
                face = "f" if 2 * nfront >= hits else "s"
                ch = front if (front and face == "f") else ramp(tot / hits)
                if ch != " ":
                    out[(r, c)] = (ch, face, zmin)
    return out


def placed_cells(view, placed, lift=0.0, front=None):
    """face_cells for an unturned piece at its place in the world, in absolute canvas cells."""
    pts = [view.px(*p) for p in placed.corners()]
    c_lo, c_hi = int(min(p[0] for p in pts) / CW) - 1, int(max(p[0] for p in pts) / CW) + 2
    r_lo, r_hi = int(min(p[1] for p in pts) / CH) - 1, int(max(p[1] for p in pts) / CH) + 2

    def hit_at(c, r):
        u, v = view.uv((c_lo + c) * CW, (r_lo + r) * CH)
        h = placed.hit(u, v)
        return h[:2] if h else None

    cells = face_cells(hit_at, c_hi - c_lo, r_hi - r_lo, lift=lift, front=front)
    return {(r + r_lo, c + c_lo): val for (r, c), val in cells.items()}


def letter_sprite(prism, theta_deg, k, cols, rows, ci, rb, lift=0.06, front=None):
    """Render one extruded letter turned theta about its upright axis.

    The axis foot (local origin: bottom centre of the letter) sits on the corner of
    cell (ci, rb): ci columns from the left, rb rows from the top.
    Returns {(r, c): (char, face, depth)} in the sprite grid.
    """
    th = math.radians(theta_deg)
    ct, st = math.cos(th), math.sin(th)

    def to_local(x, y, z):          # inverse of a turn about y
        return ct * x - st * z, y, st * x + ct * z

    def to_world(x, y, z):
        return ct * x + st * z, y, -st * x + ct * z

    d_l = to_local(-A, -B, 1.0)

    def hit_at(c, r):
        u = (c - ci) * CW / k
        v = (rb - r) * CH / k
        h = prism.ray(to_local(u, v, 0.0), d_l)
        return (h[0], to_world(*h[1])) if h else None

    return face_cells(hit_at, cols, rows, lift=lift, front=front)
