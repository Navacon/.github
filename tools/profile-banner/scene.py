"""The building site: a hammerhead tower crane, a steel frame, a pallet and a pipe stack.

All sizes are in world units (1 unit = K px). Ground is y = 0, z grows away from you.
"""
from crane3d import CW, CH, A, B, Box, Canvas, EndPipe, View, line, solid

W, H = 900, 340
K = 8.4                       # px per world unit: one unit is 2 columns wide
VIEW = View(x0=34, y0=H - 22, k=K)
COLS, ROWS = int(W / CW) + 1, int(H / CH) + 1

# crane
MAST_X0, MAST_X1, MAST_Z0, MAST_Z1 = 12.5, 15.5, 0.0, 3.0
MAST_Y0, MAST_Y1 = 0.8, 25.6
DECK = 27.0                   # underside of the jib and counter-jib
JIB_TOP = 29.4
JIB_END = 86.0
APEX = (14.0, 34.6, 1.5)
AXIS_Z = 1.5                  # the hook, the trolley and the letters hang on this line

# site
SLAB_TOP = 6.0
BLD_X0, BLD_X1 = 35.0, 83.0
BAY = (BLD_X1 - BLD_X0) / 7
SLOTS = [BLD_X0 + BAY * (i + 0.5) for i in range(7)]
PALLET_X, PALLET_TOP = 24.0, 0.6
CARRY_BASE = 14.4             # bottom of a letter while it travels (clears the placed row)


def crane(cv):
    hv, lt = "crane", "crane2"

    # footing
    solid(cv, VIEW, [Box((MAST_X0 - 1.4, 0.0, -0.7), (MAST_X1 + 1.4, MAST_Y0, MAST_Z1 + 0.7))], "conc")

    # mast: a square lattice tower. Front and right faces get their bracing;
    # the far chords show through behind them.
    panels = 8
    hgt = (MAST_Y1 - MAST_Y0) / panels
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

    # slewing ring and turntable
    solid(cv, VIEW, [Box((MAST_X0 - 0.4, MAST_Y1, -0.2), (MAST_X1 + 0.4, DECK, MAST_Z1 + 0.2))], "cab", bias=0.05)

    # jib: a flat truss. Front face braced, back chords behind it.
    x0 = MAST_X1 + 0.4
    n = 28
    step = (JIB_END - x0) / n
    line(cv, VIEW, (x0, DECK, 0.0), (JIB_END, DECK, 0.0), hv, "heavy")
    line(cv, VIEW, (x0, JIB_TOP, 0.0), (JIB_END, JIB_TOP, 0.0), hv, "heavy")
    line(cv, VIEW, (x0, JIB_TOP, MAST_Z1), (JIB_END, JIB_TOP, MAST_Z1), lt, "rope")
    for i in range(n):
        xa, xb = x0 + i * step, x0 + (i + 1) * step
        if i % 2 == 0:
            line(cv, VIEW, (xa, JIB_TOP, 0.0), (xb, DECK, 0.0), hv, "heavy")
        else:
            line(cv, VIEW, (xa, DECK, 0.0), (xb, JIB_TOP, 0.0), hv, "heavy")
        if i % 4 == 0:
            line(cv, VIEW, (xa, JIB_TOP, 0.0), (xa, JIB_TOP, MAST_Z1), lt, "light")
    line(cv, VIEW, (JIB_END, DECK, 0.0), (JIB_END, JIB_TOP, 0.0), hv, "heavy")
    line(cv, VIEW, (JIB_END, JIB_TOP, 0.0), (JIB_END, JIB_TOP, MAST_Z1), lt, "light")

    # counter-jib with its walkway rail and counterweights
    cx0, cx1 = 2.6, MAST_X0 - 0.4
    line(cv, VIEW, (cx0, DECK, 0.0), (cx1, DECK, 0.0), hv, "heavy")
    line(cv, VIEW, (cx0, DECK + 1.3, 0.0), (cx1, DECK + 1.3, 0.0), lt, "rope")
    for x in (cx0, 5.0, 7.4, 9.8, cx1):
        line(cv, VIEW, (x, DECK, 0.0), (x, DECK + 1.3, 0.0), lt, "light")
    solid(cv, VIEW, [Box((2.9, DECK - 3.8, 0.3), (4.9, DECK - 0.1, MAST_Z1 - 0.3)),
                     Box((5.1, DECK - 3.8, 0.3), (7.1, DECK - 0.1, MAST_Z1 - 0.3))], "conc", bias=0.05)

    # operator's cab, tucked under the jib root
    solid(cv, VIEW, [Box((MAST_X1 + 0.6, DECK - 2.8, -0.5), (MAST_X1 + 3.2, DECK - 0.15, 1.6))], "cab")

    # tower head and its pendant ropes
    line(cv, VIEW, (MAST_X0, DECK, 0.0), APEX, hv, "heavy")
    line(cv, VIEW, (MAST_X1, DECK, 0.0), APEX, hv, "heavy")
    line(cv, VIEW, (MAST_X1, DECK, MAST_Z1), APEX, lt, "light")
    line(cv, VIEW, APEX, (46.0, JIB_TOP, AXIS_Z), "rope", "rope", bias=-0.5)
    line(cv, VIEW, APEX, (72.0, JIB_TOP, AXIS_Z), "rope", "rope", bias=-0.5)
    line(cv, VIEW, APEX, (cx0 + 0.2, DECK + 1.3, AXIS_Z), "rope", "rope", bias=-0.5)


def building(cv):
    hv, lt = "steel", "steel2"
    cols = [BLD_X0 + BAY * j for j in range(8)]
    zf, zb = 0.0, MAST_Z1
    mid = SLAB_TOP / 2 - 0.3
    under = SLAB_TOP - 0.7
    for j, x in enumerate(cols):
        line(cv, VIEW, (x, 0.0, zf), (x, under, zf), hv, "heavy")
        line(cv, VIEW, (x, 0.0, zb), (x, under, zb), lt, "light")
        line(cv, VIEW, (x, mid, zf), (x, mid, zb), lt, "light")
    for y in (mid,):
        line(cv, VIEW, (BLD_X0, y, zf), (BLD_X1, y, zf), hv, "heavy")
        line(cv, VIEW, (BLD_X0, y, zb), (BLD_X1, y, zb), lt, "light")
    # cross bracing in the end bays
    for x0, x1 in ((cols[0], cols[1]), (cols[6], cols[7])):
        line(cv, VIEW, (x0, 0.0, zf), (x1, mid, zf), hv, "heavy")
        line(cv, VIEW, (x1, 0.0, zf), (x0, mid, zf), hv, "heavy")
        line(cv, VIEW, (x0, mid, zf), (x1, under, zf), hv, "heavy")
        line(cv, VIEW, (x1, mid, zf), (x0, under, zf), hv, "heavy")
    # the deck the letters are set on
    solid(cv, VIEW, [Box((BLD_X0 - 0.5, under, -0.3), (BLD_X1 + 0.5, SLAB_TOP, MAST_Z1 + 0.3))], "conc", bias=0.05)


def ground_stuff(cv):
    # pallet the letters are delivered on
    solid(cv, VIEW, [Box((PALLET_X - 3.0, 0.0, -0.1), (PALLET_X + 3.0, PALLET_TOP, MAST_Z1 + 0.1))], "wood")
    # a stack of sewer pipe, ends towards you: one more pipe
    r, ln, x0 = 1.9, 3.0, 88.4
    pipes = [EndPipe(x0, r + 0.05, 0.0, ln, r, 0.6 * r), EndPipe(x0 + 2 * r + 0.1, r + 0.05, 0.0, ln, r, 0.6 * r),
             EndPipe(x0 + r + 0.05, r + 0.05 + 1.75 * r, 0.4, ln + 0.4, r, 0.6 * r)]
    solid(cv, VIEW, pipes, "pipe")
    # ground: a band of gravel under everything
    gx, gy = VIEW.px(0, 0, 0)
    r0 = int(gy / CH) + 1
    for c in range(cv.cols):
        cv.put(c, r0, "_.,'._.,"[c % 8] if (c * 7) % 11 else ".", "ground", 99)
        if (c * 13) % 7 == 0:
            cv.put(c, r0 + 1, ".", "ground", 99)


def build():
    cv = Canvas(COLS, ROWS)
    crane(cv)
    building(cv)
    ground_stuff(cv)
    return cv


if __name__ == "__main__":
    cv = build()
    print("\n".join(cv.text()))
