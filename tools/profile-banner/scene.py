"""The building site: a hammerhead tower crane, a steel frame, a pallet and a pipe stack,
laid out so the finished frame is the Navacon logo: the chevron mark stands on the ground
at the left and the wordmark sits on the frame's deck, tucked into the mark's notch as in
the real logo.

Everything here is static: it is drawn once into the SVG and never moves, so detail in
this file costs file size but not smoothness. Only the hook, the trolley, the letters, the
mark pieces, the beacons and the signaller's arms are animated (see make_crane.py).

All sizes are in world units (1 unit = K px). Ground is y = 0, z grows away from you.
"""
import math

from crane3d import CW, CH, A, B, Box, Canvas, Cyl, Pipe, Placed, View, bell_pipe, line, solid
import logo

W, H = 900, 390
K = 8.4                       # px per world unit: one unit is about 2.3 columns wide
VIEW = View(x0=14, y0=H - 22, k=K)
COLS, ROWS = int(W / CW) + 1, int(H / CH) + 1

# crane
MAST_X0, MAST_X1, MAST_Z0, MAST_Z1 = 9.5, 12.5, 0.0, 3.0
MAST_Y0, MAST_Y1 = 1.0, 30.6  # the mast stands on the cross base and carries the slewing ring
DECK = 32.6                   # underside of the jib and counter-jib
JIB_TOP = 35.4
JIB_Z = 2.2                   # depth of the jib (the mast is 3.0)
JIB_END = 93.0
APEX = (11.0, 40.6, 1.5)
AXIS_Z = 1.5                  # the hook, the trolley and the letters hang on this line

# the logo: the mark stands on the ground in front of the frame's left end
MARK_Z0, MARK_Z1 = -2.0, -0.6
MARK_X = 16.5                 # world x of the logo's left edge, on the mark's front face
LETTER_Z0 = AXIS_Z - logo.LETTER_DEPTH / 2
# put each letter's front face exactly where the logo has it, seen through the oblique view
_dx, _dy = A * (MARK_Z0 - LETTER_Z0), B * (MARK_Z0 - LETTER_Z0)
SLOTS = [MARK_X + logo.letter_x(i) + _dx for i in range(7)]
SLAB_TOP = (logo.MH - logo.BASE) * logo.SCALE + _dy
_lb = [logo.bbox(c) for c in logo.LETTERS]
BLD_X0 = MARK_X + _lb[0][0] * logo.SCALE + _dx + 0.6
BLD_X1 = MARK_X + _lb[6][2] * logo.SCALE + _dx - 0.6
BAY = (BLD_X1 - BLD_X0) / 7

PALLET_X, PALLET_TOP = 88.5, 0.6
CARRY_BASE = SLAB_TOP + logo.CAP + 1.4     # bottom of a letter while it travels (clears the placed row)
WORKER_X = 94.3


def mark_pieces():
    """The five chevron pieces, placed: [(colour, Placed)]."""
    return [(k, Placed(p, MARK_X, 0.0)) for k, p in logo.mark_prisms(MARK_Z0, MARK_Z1)]


def paint_face(cv, box, face, fn, layer, bias=0.15):
    """Draw marks onto one face of a Box: fn(c, r, a, b) -> char or None, where (a, b) are the
    face's own coordinates (across, up) of the cell centre. face is "front" (z = lo) or "right" (x = hi)."""
    (x0, y0, z0), (x1, y1, z1) = box.lo, box.hi
    pts = [VIEW.px(*q) for q in box.corners()]
    for r in range(int(min(q[1] for q in pts) / CH), int(max(q[1] for q in pts) / CH) + 1):
        for c in range(int(min(q[0] for q in pts) / CW), int(max(q[0] for q in pts) / CW) + 1):
            u, v = VIEW.uv((c + 0.5) * CW, (r + 0.5) * CH)
            if face == "front":
                a, b, z = u - A * z0, v - B * z0, z0
                ok = x0 <= a <= x1 and y0 <= b <= y1
            else:
                z = (u - x1) / A
                a, b = z, v - B * z
                ok = z0 <= a <= z1 and y0 <= b <= y1
            if ok:
                ch = fn(c, r, a, b)
                if ch:
                    cv.put(c, r, ch, layer, z, bias)


def window(a0, a1, b0, b1):
    """A glazed pane on a face: glare streaks on dark glass."""
    def fn(c, r, a, b):
        if a0 <= a <= a1 and b0 <= b <= b1:
            return "/" if (c + r) % 4 == 0 else "."
        return None
    return fn


def crane(cv):
    hv, lt = "crane", "crane2"
    mx = (MAST_X0 + MAST_X1) / 2
    mz = (MAST_Z0 + MAST_Z1) / 2

    # cross base: two steel beams in a plus, each arm end on a concrete footing
    arm = 4.2
    pads = [(mx - arm, mz), (mx + arm, mz), (mx, mz - arm + 1.2), (mx, mz + arm)]
    solid(cv, VIEW, [Box((x - 0.9, 0.0, z - 0.9), (x + 0.9, 0.45, z + 0.9)) for x, z in pads], "conc")
    solid(cv, VIEW, [Box((mx - arm - 0.6, 0.45, mz - 0.5), (mx + arm + 0.6, MAST_Y0, mz + 0.5)),
                     Box((mx - 0.5, 0.45, mz - arm + 0.6), (mx + 0.5, MAST_Y0, mz + arm + 0.6))], "cab", bias=0.05)
    for sx in (-1, 1):                                  # raking struts from the arm ends to the mast
        line(cv, VIEW, (mx + sx * (arm - 0.3), MAST_Y0, MAST_Z0), (mx + sx * 1.5, MAST_Y0 + 3.2, MAST_Z0), hv, "heavy", bias=0.1)

    # mast: a square lattice tower. Front and right faces get their bracing;
    # the far chords show through behind them, and a ladder climbs up the inside.
    panels = 10
    hgt = (MAST_Y1 - MAST_Y0) / panels
    line(cv, VIEW, (MAST_X0 + 0.8, MAST_Y0, mz), (MAST_X0 + 0.8, MAST_Y1, mz), lt, "ladder", bias=-0.5)
    for x, z, lay, sty in ((MAST_X0, MAST_Z0, hv, "heavy"), (MAST_X1, MAST_Z0, hv, "heavy"),
                           (MAST_X1, MAST_Z1, lt, "light"), (MAST_X0, MAST_Z1, lt, "light")):
        line(cv, VIEW, (x, MAST_Y0, z), (x, MAST_Y1, z), lay, sty)
    for p in range(panels + 1):
        y = MAST_Y0 + p * hgt
        line(cv, VIEW, (MAST_X0, y, MAST_Z0), (MAST_X1, y, MAST_Z0), hv, "heavy")
        line(cv, VIEW, (MAST_X1, y, MAST_Z0), (MAST_X1, y, MAST_Z1), lt, "light")
        if p < panels:
            y2 = y + hgt
            if p % 2 == 0:
                line(cv, VIEW, (MAST_X0, y, MAST_Z0), (MAST_X1, y2, MAST_Z0), hv, "heavy")
                line(cv, VIEW, (MAST_X1, y2, MAST_Z0), (MAST_X1, y, MAST_Z1), lt, "light")
            else:
                line(cv, VIEW, (MAST_X1, y, MAST_Z0), (MAST_X0, y2, MAST_Z0), hv, "heavy")
                line(cv, VIEW, (MAST_X1, y, MAST_Z0), (MAST_X1, y2, MAST_Z1), lt, "light")
        if p in (3, 6, 9):                               # rest platforms with a handrail round them
            solid(cv, VIEW, [Box((MAST_X0 - 0.7, y - 0.22, MAST_Z0 - 0.7), (MAST_X1 + 0.7, y, MAST_Z1 + 0.7))], "cab", bias=0.2)
            line(cv, VIEW, (MAST_X0 - 0.7, y + 1.1, MAST_Z0 - 0.7), (MAST_X1 + 0.7, y + 1.1, MAST_Z0 - 0.7), lt, "rail", bias=0.2)
            for x in (MAST_X0 - 0.7, MAST_X1 + 0.7):
                line(cv, VIEW, (x, y, MAST_Z0 - 0.7), (x, y + 1.1, MAST_Z0 - 0.7), lt, "light", bias=0.2)

    # slewing ring and the turntable on it
    solid(cv, VIEW, [Cyl(mx, mz, 2.1, MAST_Y1, MAST_Y1 + 0.55)], "conc", bias=0.05)
    solid(cv, VIEW, [Box((MAST_X0 - 0.5, MAST_Y1 + 0.55, -0.3), (MAST_X1 + 0.5, DECK, MAST_Z1 + 0.3))], "cab", bias=0.05)

    # jib: a lattice girder. Front face braced in blue; the far face, its chords and its
    # bracing (the other way) show through in grey, so the lattice reads in depth.
    x0 = MAST_X1 + 0.5
    n = 32
    step = (JIB_END - x0) / n
    line(cv, VIEW, (x0, DECK, JIB_Z), (JIB_END, DECK, JIB_Z), lt, "light")
    line(cv, VIEW, (x0, JIB_TOP, JIB_Z), (JIB_END, JIB_TOP, JIB_Z), lt, "light")
    line(cv, VIEW, (x0, DECK, 0.0), (JIB_END, DECK, 0.0), hv, "heavy")
    line(cv, VIEW, (x0, JIB_TOP, 0.0), (JIB_END, JIB_TOP, 0.0), hv, "heavy")
    rail = JIB_TOP + 1.9                                 # walkway handrail along the top of the jib
    line(cv, VIEW, (x0, rail, 0.0), (JIB_END - 1.0, rail, 0.0), lt, "rail")
    for i in range(n):
        xa, xb = x0 + i * step, x0 + (i + 1) * step
        if i % 2 == 0:
            line(cv, VIEW, (xa, DECK, JIB_Z), (xb, JIB_TOP, JIB_Z), lt, "light")
            line(cv, VIEW, (xa, JIB_TOP, 0.0), (xb, DECK, 0.0), hv, "heavy")
            line(cv, VIEW, (xa, JIB_TOP, 0.0), (xa, JIB_TOP, JIB_Z), lt, "light")
            line(cv, VIEW, (xa, JIB_TOP, 0.0), (xa, rail, 0.0), lt, "light")
        else:
            line(cv, VIEW, (xa, JIB_TOP, JIB_Z), (xb, DECK, JIB_Z), lt, "light")
            line(cv, VIEW, (xa, DECK, 0.0), (xb, JIB_TOP, 0.0), hv, "heavy")
    line(cv, VIEW, (JIB_END, DECK, 0.0), (JIB_END, JIB_TOP, 0.0), hv, "heavy")
    line(cv, VIEW, (JIB_END, JIB_TOP, 0.0), (JIB_END, JIB_TOP, JIB_Z), lt, "light")

    # counter-jib: a braced girder with its walkway rail, the hoist winch on top and
    # stacked concrete counterweight blocks hung at the tail
    cx0, cx1 = -0.6, MAST_X0 - 0.5
    line(cv, VIEW, (cx0, DECK, 0.0), (cx1, DECK, 0.0), hv, "heavy")
    line(cv, VIEW, (cx0, DECK, JIB_Z), (cx1, DECK, JIB_Z), lt, "light")
    gx0, gn = 4.6, 4
    gs = (cx1 - gx0) / gn
    line(cv, VIEW, (gx0, DECK - 1.1, 0.0), (cx1, DECK - 1.1, 0.0), hv, "heavy")
    for i in range(gn):
        xa, xb = gx0 + i * gs, gx0 + (i + 1) * gs
        ya, yb = (DECK, DECK - 1.1) if i % 2 == 0 else (DECK - 1.1, DECK)
        line(cv, VIEW, (xa, ya, 0.0), (xb, yb, 0.0), hv, "heavy")
    line(cv, VIEW, (cx0, DECK + 1.3, 0.0), (cx1, DECK + 1.3, 0.0), lt, "rail", bias=0.1)
    for x in (cx0, 1.6, 3.8, 6.0, 8.2):
        line(cv, VIEW, (x, DECK, 0.0), (x, DECK + 1.3, 0.0), lt, "light", bias=0.1)
    solid(cv, VIEW, [Pipe(4.9, 6.9, DECK + 0.62, 1.3, 0.6, 0.0)], "cab", bias=0.05)          # winch drum
    solid(cv, VIEW, [Box((7.1, DECK, 0.8), (8.3, DECK + 1.15, 1.9))], "cab", bias=0.05)         # its motor
    blocks = 5
    bh = 4.2 / blocks
    for col, (bx0, bx1) in enumerate(((-0.4, 1.75), (1.9, 4.05))):
        for k in range(blocks):
            yb = DECK - 0.1 - (k + 1) * bh
            solid(cv, VIEW, [Box((bx0, yb + 0.05, 0.3), (bx1, yb + bh, JIB_Z + 0.4))], "conc",
                  lift=0.07 if (k + col) % 2 else -0.05, bias=0.05)

    # operator's cab, tucked under the jib root, glazed on the front and the side
    cab = Box((MAST_X1 + 0.7, DECK - 3.5, -0.8), (MAST_X1 + 4.1, DECK - 0.15, 1.6))
    solid(cv, VIEW, [cab], "cab")
    (ax, ay, az), (bx, by, bz) = cab.lo, cab.hi
    paint_face(cv, cab, "front", window(ax + 0.35, bx - 0.35, ay + 1.3, by - 0.45), "glass")
    paint_face(cv, cab, "right", window(az + 0.4, bz - 0.3, ay + 1.3, by - 0.45), "glass")

    # tower head: an A-frame with a cross tie and two braces; the tie bars run from its apex
    legs = [((MAST_X0, DECK, 0.0), hv, "heavy"), ((MAST_X1, DECK, 0.0), hv, "heavy"),
            ((MAST_X1, DECK, MAST_Z1), lt, "light"), ((MAST_X0, DECK, MAST_Z1), lt, "light")]
    for foot, lay, sty in legs:
        line(cv, VIEW, foot, APEX, lay, sty)

    def on_leg(k, t):
        f = legs[k][0]
        return tuple(f[i] + (APEX[i] - f[i]) * t for i in range(3))

    line(cv, VIEW, on_leg(0, 0.45), on_leg(1, 0.45), hv, "heavy")
    line(cv, VIEW, legs[0][0], on_leg(1, 0.45), hv, "heavy")
    line(cv, VIEW, legs[1][0], on_leg(0, 0.45), hv, "heavy")
    # tie bars in pairs (near and far), with pins at mid length and where they meet the jib
    for xe, ye in ((44.0, JIB_TOP), (74.0, JIB_TOP), (cx0 + 0.2, DECK + 1.3)):
        line(cv, VIEW, APEX, (xe, ye, JIB_Z - 0.2), lt, "light", bias=-0.4)
        line(cv, VIEW, APEX, (xe, ye, 0.2), "rope", "rope", bias=-0.5)
        for t in (0.5, 1.0):
            q = tuple(APEX[i] + ((xe, ye, 0.2)[i] - APEX[i]) * t for i in range(3))
            c, r = VIEW.px(*q)
            cv.put(int(c / CW), int(r / CH), "o", "rope", q[2], 0.6)


def building(cv):
    hv, lt = "steel", "steel2"
    cols = [BLD_X0 + BAY * j for j in range(8)]
    zf, zb = 0.0, MAST_Z1
    under = SLAB_TOP - 0.7
    mid = under / 2
    splice = mid + 0.55 * (under - mid)
    for j, x in enumerate(cols):
        line(cv, VIEW, (x, 0.0, zf), (x, under, zf), hv, "heavy")
        line(cv, VIEW, (x, 0.0, zb), (x, under, zb), lt, "light")
        line(cv, VIEW, (x, mid, zf), (x, mid, zb), lt, "light")
        line(cv, VIEW, (x - 0.55, 0.12, zf), (x + 0.55, 0.12, zf), hv, "heavy", bias=0.1)       # base plate
    line(cv, VIEW, (BLD_X0, mid, zf), (BLD_X1, mid, zf), hv, "heavy")
    line(cv, VIEW, (BLD_X0, mid, zb), (BLD_X1, mid, zb), lt, "light")
    line(cv, VIEW, (BLD_X0, under, zb), (BLD_X1, under, zb), lt, "light")
    # cross bracing in the end bays
    for x0, x1 in ((cols[0], cols[1]), (cols[6], cols[7])):
        line(cv, VIEW, (x0, 0.0, zf), (x1, mid, zf), hv, "heavy")
        line(cv, VIEW, (x1, 0.0, zf), (x0, mid, zf), hv, "heavy")
        line(cv, VIEW, (x0, mid, zf), (x1, under, zf), hv, "heavy")
        line(cv, VIEW, (x1, mid, zf), (x0, under, zf), hv, "heavy")
    # knee braces under the deck in the open bays
    kn = 1.3
    for j in range(1, 7):
        x = cols[j]
        if j > 1:
            line(cv, VIEW, (x, under - kn, zf), (x - kn, under, zf), hv, "heavy")
        if j < 6:
            line(cv, VIEW, (x, under - kn, zf), (x + kn, under, zf), hv, "heavy")
    # bolted connections either side of each column on the beams, and a splice plate on each column
    for x in cols:
        for y in (mid, under - 0.2):
            px, py = VIEW.px(x, y, zf)
            c, r = int(px / CW), int(py / CH)
            for dc in (-1, 1):
                cv.put(c + dc, r, "o", hv, zf, 0.3)
        px, py = VIEW.px(x, splice, zf)
        cv.put(int(px / CW), int(py / CH), "#", hv, zf, 0.3)
    # the deck the letters are set on
    solid(cv, VIEW, [Box((BLD_X0 - 0.5, under, -0.3), (BLD_X1 + 0.5, SLAB_TOP, MAST_Z1 + 0.3))], "conc", bias=0.05)


def pipe_end(cv, cx, cy, z, r, ri, rb=None):
    """The open end of a pipe pointing away from you, as line art at depth z: the bore blank,
    the wall '#', and (if rb) the bell's rim as an outline round it: ( ) at the sides,
    - and _ along the top and bottom, / and \\ between."""
    hx, hy = CW / VIEW.k / 2, CH / VIEW.k / 2           # half a cell in world units
    big = rb or r
    pts = [VIEW.px(cx + sx * big, cy + sy * big, z) for sx in (-1, 1) for sy in (-1, 1)]
    for rr in range(int(min(p[1] for p in pts) / CH) - 1, int(max(p[1] for p in pts) / CH) + 2):
        for c in range(int(min(p[0] for p in pts) / CW) - 1, int(max(p[0] for p in pts) / CW) + 2):
            u, v = VIEW.uv((c + 0.5) * CW, (rr + 0.5) * CH)
            x, y = u - A * z - cx, v - B * z - cy
            dc = math.hypot(x, y)
            if dc < ri:
                cv.put(c, rr, " ", "pipe", z, 0.3)
            elif dc <= r:
                cv.put(c, rr, "#", "pipe", z, 0.3)
            elif rb:
                ds = [math.hypot(x + sx * hx, y + sy * hy) for sx in (-1, 1) for sy in (-1, 1)]
                if min(ds) <= rb <= max(ds):
                    sn, cs = y / dc, x / dc
                    if abs(sn) > 0.87:
                        ch = "-" if sn > 0 else "_"
                    elif abs(cs) > 0.8:
                        ch = ")" if cs > 0 else "("
                    else:
                        ch = "\\" if sn * cs > 0 else "/"
                    cv.put(c, rr, ch, "pipe", z, 0.3)


def _h(c, r, k=0):
    """A fixed pseudo-random number in 0..999 for a cell, so the gravel is the same on every build."""
    return ((c * 73856093) ^ (r * 19349663) ^ (k * 83492791)) % 1000


def ground_stuff(cv):
    # a site fence far behind everything: posts, a top rail and a faint mesh
    fz, fh, fx0, fx1 = 9.0, 2.6, -3.0, 104.0
    line(cv, VIEW, (fx0, fh, fz), (fx1, fh, fz), "fence", "rail")
    x = fx0
    while x <= fx1:
        line(cv, VIEW, (x, 0.0, fz), (x, fh + 0.3, fz), "fence", "rope")
        x += 5.0
    for r in range(cv.rows):
        for c in range(cv.cols):
            if (c + 2 * r) % 6:
                continue
            u, v = VIEW.uv((c + 0.5) * CW, (r + 0.5) * CH)
            if 0.3 < v - B * fz < fh - 0.35 and fx0 < u - A * fz < fx1:
                cv.put(c, r, "x", "fence", fz)

    # pallet the letters are delivered on: deck boards on three runners
    py = PALLET_TOP
    solid(cv, VIEW, [Box((PALLET_X - 3.6, py - 0.2, -0.1), (PALLET_X + 3.6, py, MAST_Z1 + 0.1))] +
          [Box((PALLET_X + a - 0.45, 0.0, -0.1), (PALLET_X + a + 0.45, py - 0.2, MAST_Z1 + 0.1)) for a in (-3.15, 0.0, 3.15)],
          "wood")
    # a stack of sewer pipe on timber dunnage, ends towards you: one more pipe.
    # The bells alternate ends, the way a stack is laid, so the near left one shows its socket.
    r, ln, x0, d = 1.75, 2.6, 98.4, 0.45
    rb, bl, ri = 1.15 * r, 0.6, 0.58 * r
    solid(cv, VIEW, [Box((x0 - r - 0.4, 0.0, zz), (x0 + 3 * r + 0.5, d, zz + 0.45)) for zz in (0.15, 1.9)], "wood")
    cy = d + r
    stack = [(x0, cy, 0.0, ln, True), (x0 + 2 * r + 0.1, cy, 0.0, ln, False), (x0 + r + 0.05, cy + 1.75 * r, 0.4, ln + 0.4, True)]
    pipes = [p for px, py_, z0, z1, near in stack for p in bell_pipe(px, py_, z0, z1, r, ri, rb, bl, near=near)]
    solid(cv, VIEW, pipes, "pipe", side_layer="pipe2")
    # the ray-cast ends are too small (about 5 rows across) for the bell to read, so the near
    # ends are drawn over them as line art: a blank bore, a solid wall and the bell's rim
    for px, py_, z0, _, near in stack:
        pipe_end(cv, px, py_, z0, r, ri, rb if near else None)

    # ground: a gravel line with stones scattered below it, thinning out towards you
    gx, gy = VIEW.px(0, 0, 0)
    r0 = int(gy / CH) + 1
    for c in range(cv.cols):
        h = _h(c, r0)
        cv.put(c, r0, "_" if h < 560 else "." if h < 760 else "," if h < 900 else "'", "ground", 99)
        for k, dens in ((1, 300), (2, 170), (3, 80), (4, 40)):
            h = _h(c, r0 + k, 7)
            if h < dens:
                cv.put(c, r0 + k, ".,'`o:"[h % 6] if k < 3 else ".,"[h % 2], "ground", 99)


def build():
    cv = Canvas(COLS, ROWS)
    crane(cv)
    building(cv)
    ground_stuff(cv)
    return cv


if __name__ == "__main__":
    cv = build()
    print("\n".join(cv.text()))
    print(f"slots {[round(s, 1) for s in SLOTS]}  slab {SLAB_TOP:.2f}  carry {CARRY_BASE:.2f}  frame {BLD_X0:.1f}..{BLD_X1:.1f}")
