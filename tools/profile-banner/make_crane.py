"""Build the animated crane banner for the Navacon org profile, in dark and light.

Usage:  python tools/make_crane.py [out_dir]          (default: ../assets)
        python tools/make_crane.py --peek 9.0 21.5   (print the scene as text at those seconds)

A tower crane picks the letters N A V A C O N off a pallet one at a time, swings
each across (the letter turns a little on the rope, rendered in 3D), and sets it
down on the deck of a steel frame. When the word is done it holds, fades, and
starts over. All motion is CSS inside the SVG, so GitHub plays it in an <img>.
"""
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).parent))
from crane3d import CW, CH, letter_sprite  # noqa: E402
import scene  # noqa: E402
from scene import VIEW, W, H, K, AXIS_Z, SLOTS, SLAB_TOP, PALLET_X, PALLET_TOP, CARRY_BASE, DECK, APEX, JIB_END, JIB_TOP  # noqa: E402

MONO = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
WORD = "NAVACON"

# ---------------------------------------------------------------- timing (seconds)
SWING = 2.4                 # one full sway of a hanging letter
SLOT = 3 * SWING            # one letter, from fetching it to setting it down
HOLD = 2 * SWING            # the finished word, then the reset
T = round(len(WORD) * SLOT + HOLD, 3)  # 55.2 s, a whole number of sways so everything loops cleanly
START = round(-7 * SWING, 3)        # open the page part-way through (N and A already placed)
SWAY_DEG, SWAY_FRAMES = 24, 12
EASE = "cubic-bezier(.45,0,.55,1)"
WORKER_X = 31.4

THEMES = {
    "dark": dict(crane="#f2cc60", crane2="#9e6a03", cab="#e3b341", rope="#6e7681", conc="#8b949e",
                 steel="#9198a1", steel2="#484f58", wood="#b08968", pipe="#3fb950", ground="#3d444d",
                 letter="#e6edf3", hook="#c9d1d9", cable="#8b949e", beacon="#ff7b72"),
    "light": dict(crane="#9a6700", crane2="#d4a72c", cab="#7d4e00", rope="#afb8c1", conc="#6e7781",
                  steel="#59636e", steel2="#c8d1da", wood="#8a6a3b", pipe="#1a7f37", ground="#d1d9e0",
                  letter="#1f2328", hook="#59636e", cable="#8c959f", beacon="#cf222e"),
}
STATIC_ORDER = ["ground", "steel2", "crane2", "rope", "conc", "wood", "pipe", "steel", "cab", "crane"]


# ---------------------------------------------------------------- letter sprites

GRID_C, GRID_R, CI, RB = 22, 13, 10, 11      # render grid; axis foot at the corner of cell (CI, RB)


def sway(j):
    return SWAY_DEG * math.sin(2 * math.pi * j / SWAY_FRAMES)


def all_sprites():
    """{glyph: [frame0 .. frameN-1]} cropped to one shared box, plus the crop offsets."""
    raw = {g: [letter_sprite(g, sway(j), K, GRID_C, GRID_R, CI, RB) for j in range(SWAY_FRAMES)] for g in sorted(set(WORD))}
    cells = [(r, c) for fr in raw.values() for f in fr for r, row in enumerate(f) for c, ch in enumerate(row) if ch != " "]
    r0, r1 = min(r for r, _ in cells), max(r for r, _ in cells)
    c0, c1 = min(c for _, c in cells), max(c for _, c in cells)
    pad = 3                                                 # room above for the slings
    out = {}
    for g, fr in raw.items():
        out[g] = [[" " * (c1 - c0 + 1)] * pad + [row[c0:c1 + 1] for row in f[r0:r1 + 1]] for f in fr]
    ci, rb = CI - c0, RB - r0 + pad                         # axis foot in the cropped grid
    top = pad                                               # highest letter row
    return out, ci, rb, top


SPR, CI2, RB2, TOP = all_sprites()
SPR_W, SPR_H = len(SPR["N"][0][0]), len(SPR["N"][0])
SLING = (TOP - 1, CI2 - 2, "/   \\")                        # row, first col, text (only while carrying)
HOOK = [(TOP - 3, CI2 - 1, "[=]"), (TOP - 2, CI2, "J")]     # hook block and hook, relative to the letter grid


def snap_pos(x, y):
    """px translate of a sprite whose axis foot is at world (x, y, AXIS_Z), snapped to whole cells."""
    px, py = VIEW.px(x, y, AXIS_Z)
    return round((px - CI2 * CW) / CW) * CW, round((py - RB2 * CH) / CH) * CH


PALLET = snap_pos(PALLET_X, PALLET_TOP)
SLOT_POS = [snap_pos(x, SLAB_TOP) for x in SLOTS]
HIGH_Y = snap_pos(PALLET_X, CARRY_BASE)[1]
DECK_ROW = int(VIEW.px(0, DECK, 0)[1] // CH)
TROLLEY_ROW = DECK_ROW + 1


def hook_path():
    """Waypoints (t, x, y) for the hook (in the letter's px frame)."""
    px, py = PALLET
    pts = [(0.0, px, HIGH_Y)]
    prev = (px, HIGH_Y)
    for i in range(len(WORD)):
        b = i * SLOT
        sx, sy = SLOT_POS[i]
        pts += [(b + 0.0, *prev), (b + 0.6, prev[0], HIGH_Y), (b + 1.6, px, HIGH_Y), (b + 2.3, px, py),
                (b + 2.4, px, py), (b + 3.4, px, HIGH_Y), (b + 6.2, sx, HIGH_Y), (b + 7.2, sx, sy)]
        prev = (sx, sy)
    e = len(WORD) * SLOT
    pts += [(e + 0.6, prev[0], HIGH_Y), (e + 2.2, px, HIGH_Y), (T, px, HIGH_Y)]
    out = []
    for p in pts:                       # drop exact repeats of time
        if out and abs(out[-1][0] - p[0]) < 1e-9:
            out[-1] = p
        else:
            out.append(p)
    return out


PATH = hook_path()


def hook_at(t):
    for (t0, x0, y0), (t1, x1, y1) in zip(PATH, PATH[1:]):
        if t0 <= t <= t1:
            f = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            f = f * f * (3 - 2 * f)
            return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
    return PATH[-1][1:]


def carry(i):
    return i * SLOT + 2.4, i * SLOT + 7.2


def letter_path(i):
    a, b = carry(i)
    pts = [(0.0, *PALLET), (a, *PALLET)]
    pts += [p for p in PATH if a < p[0] <= b]
    pts += [(T, *SLOT_POS[i])]
    return pts


FADE_OUT = (len(WORD) * SLOT + 3.2, len(WORD) * SLOT + 4.0)


def letter_state(i, t):
    """(visible, carried, x, y, opacity) of letter i at time t."""
    base = i * SLOT
    a, b = carry(i)
    if t < base:
        op = 0.0
    elif t < base + 0.5:
        op = (t - base) / 0.5
    elif t < FADE_OUT[0]:
        op = 1.0
    elif t < FADE_OUT[1]:
        op = 1 - (t - FADE_OUT[0]) / (FADE_OUT[1] - FADE_OUT[0])
    else:
        op = 0.0
    if t < a:
        x, y = PALLET
    elif t < b:
        x, y = hook_at(t)
    else:
        x, y = SLOT_POS[i]
    return op > 0.5, a <= t < b, x, y, op


# ---------------------------------------------------------------- static scene and what the letters hide

def cells_of(sprite, x, y):
    c0, r0 = int(round(x / CW)), int(round(y / CH))
    return {(r0 + r, c0 + c) for r, row in enumerate(sprite) for c, ch in enumerate(row) if ch != " "}


def static_parts():
    cv = scene.build()
    under_slot = [cells_of(SPR[g][0], *SLOT_POS[i]) for i, g in enumerate(WORD)]
    under_pallet = set().union(*[cells_of(SPR[g][0], *PALLET) for g in WORD])
    hidden = set().union(*under_slot) | under_pallet
    return cv, under_slot, under_pallet, hidden


# ---------------------------------------------------------------- SVG writing

def runs(cells):
    """cells: {(r, c): ch} -> [(r, c, text)] runs of neighbouring characters."""
    out = []
    for r in sorted({r for r, _ in cells}):
        cs = sorted(c for rr, c in cells if rr == r)
        start = prev = cs[0]
        buf = cells[(r, start)]
        for c in cs[1:]:
            if c == prev + 1:
                buf += cells[(r, c)]
            else:
                out.append((r, start, buf))
                start, buf = c, cells[(r, c)]
            prev = c
        out.append((r, start, buf))
    return out


def text_runs(cells, dx=0.0, dy=0.0):
    """One <text> per run, pinned to its column, stretched to exact cell width (fonts differ a little)."""
    parts = []
    for r, c, s in runs(cells):
        s = s.rstrip()
        if not s.strip():
            continue
        x, y = dx + c * CW, dy + (r + 1) * CH - 1.4
        tl = f' textLength="{len(s) * CW:.1f}"' if len(s) > 2 else ""
        parts.append(f'<text x="{x:.1f}" y="{y:.1f}"{tl}>{escape(s)}</text>')
    return "".join(parts)


def grid_cells(rows, r_off=0, c_off=0):
    return {(r + r_off, c + c_off): ch for r, row in enumerate(rows) for c, ch in enumerate(row) if ch != " "}


def pct(t):
    return f"{100 * t / T:.3f}%"


def keyframes(name, pts, fmt):
    body = " ".join(f"{pct(t)} {{ {fmt(*v)} }}" for t, *v in pts)
    return f"@keyframes {name} {{ {body} }}"


def tr(x, y):
    return f"transform: translate({x:.1f}px, {y:.1f}px);"


def op(v):
    return f"opacity: {v};"


def build_svg(theme):
    pal = THEMES[theme]
    cv, under_slot, under_pallet, hidden = static_parts()
    css = [f"text {{ font-family: {MONO}; font-size: 7px; white-space: pre; }}"]
    for k, v in pal.items():
        css.append(f".{k} {{ fill: {v}; }}")
    anim = f"{T}s {EASE} {START}s infinite"
    step = f"{T}s step-end {START}s infinite"
    lin = f"{T}s linear {START}s infinite"
    els = []

    # static layers, minus the cells a placed letter (or the waiting one) will cover
    for layer in STATIC_ORDER:
        cells = {(r, c): cv.ch[r][c] for r in range(cv.rows) for c in range(cv.cols)
                 if cv.layer[r][c] == layer and (r, c) not in hidden and cv.ch[r][c] != " "}
        if cells:
            els.append(f'<g class="{layer}">{text_runs(cells)}</g>')

    def cover_group(cls, cellset):
        parts = []
        for layer in STATIC_ORDER:
            cells = {(r, c): cv.ch[r][c] for (r, c) in cellset if 0 <= r < cv.rows and 0 <= c < cv.cols
                     and cv.layer[r][c] == layer and cv.ch[r][c] != " "}
            if cells:
                parts.append(f'<g class="{layer}">{text_runs(cells)}</g>')
        return f'<g class="{cls}">{"".join(parts)}</g>'

    # the deck under each slot: shown until that letter lands, back as the word fades
    for i, cellset in enumerate(under_slot):
        land = carry(i)[1]
        css.append(keyframes(f"u{i}", [(0, 1), (land - 0.01, 1), (land, 0), (FADE_OUT[0], 0), (FADE_OUT[1], 1), (T, 1)], op))
        css.append(f".u{i} {{ opacity: 0; animation: u{i} {lin}; }}")
        els.append(cover_group(f"u{i}", cellset))
    # the pallet top: hidden while a letter sits on it
    pts = [(0, 1)]
    for i in range(len(WORD)):
        b = i * SLOT
        pts += [(b, 1), (b + 0.5, 0), (b + 2.75, 0), (b + 2.76, 1)]
    pts += [(T, 1)]
    css.append(keyframes("up", pts, op))
    css.append(f".up {{ animation: up {lin}; }}")
    els.append(cover_group("up", under_pallet - set().union(*under_slot)))

    # beacons on the tower head and the jib tip
    for k, (x, y, z) in enumerate(((APEX[0], APEX[1] + 0.9, APEX[2]), (JIB_END, JIB_TOP + 0.9, 0.0))):
        px, py = VIEW.px(x, y, z)
        els.append(f'<text class="beacon bk" x="{px - CW / 2:.1f}" y="{py + 2:.1f}" style="animation-delay:{-0.8 * k:.1f}s">*</text>')
    css.append("@keyframes bk { 0%, 55% { opacity: 1; } 60%, 100% { opacity: .12; } } .bk { animation: bk 1.6s step-end infinite; }")

    # letter art, defined once per glyph: the resting pose, and the swaying set with its slings
    defs = []
    css.append(f"@keyframes fk {{ 0% {{ opacity: 1; }} {100 / SWAY_FRAMES:.3f}% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}")
    css.append(f".fr {{ opacity: 0; animation: fk {SWING}s step-end infinite; }}")
    for j in range(SWAY_FRAMES):
        css.append(f".fr{j} {{ animation-delay: {j * SWING / SWAY_FRAMES - SWING + START:.3f}s; }}")
    sling_r, sling_c, sling_s = SLING
    sling = f'<g class="hook">{text_runs({(sling_r, sling_c + k): ch for k, ch in enumerate(sling_s) if ch != " "})}</g>'
    for g in sorted(set(WORD)):
        defs.append(f'<g id="r{g}" class="letter">{text_runs(grid_cells(SPR[g][0]))}</g>')
        frames = "".join(f'<g class="fr fr{j}">{text_runs(grid_cells(f))}</g>' for j, f in enumerate(SPR[g]))
        defs.append(f'<g id="s{g}"><g class="letter">{frames}</g>{sling}</g>')

    # the hook and its rope, clipped so the rope starts under the trolley
    cable = {(r, CI2): "|" for r in range(TOP - 3 - 60, TOP - 3)}
    hook_cells = {(r, c + k): ch for r, c, s in HOOK for k, ch in enumerate(s)}
    css.append(keyframes("hk", [(t, x, y) for t, x, y in PATH], tr))
    hx, hy = PALLET[0], HIGH_Y
    css.append(f".hk {{ transform: translate({hx:.1f}px, {hy:.1f}px); animation: hk {anim}; }}")
    clip_y = (TROLLEY_ROW + 1) * CH - 1
    defs.append(f'<clipPath id="belowtrolley"><rect x="0" y="{clip_y:.1f}" width="{W}" height="{H}"/></clipPath>')
    els.append(f'<g clip-path="url(#belowtrolley)"><g class="hk"><g class="cable">{text_runs(cable)}</g>'
               f'<g class="hook">{text_runs(hook_cells)}</g></g></g>')
    # trolley rides under the jib
    css.append(keyframes("tk", [(t, x, 0.0) for t, x, y in PATH], tr))
    css.append(f".tk {{ transform: translate({hx:.1f}px, 0px); animation: tk {anim}; }}")
    troll = {(TROLLEY_ROW, CI2 - 2 + k): ch for k, ch in enumerate("[o-o]")}
    els.append(f'<g class="tk crane">{text_runs(troll)}</g>')

    # a signaller with a hard hat next to the pallet; arms up when the word is finished
    wx, wy = VIEW.px(WORKER_X, 0.0, 0.4)
    wc, wr = int(round(wx / CW)), int(wy // CH)
    hat = {(wr - 4, wc - 1 + k): ch for k, ch in enumerate("_n_")}
    body = {(wr - 3, wc): "o", (wr - 1, wc - 1): "/", (wr - 1, wc + 1): "\\"}
    down = {(wr - 2, wc - 1): "/", (wr - 2, wc): "|", (wr - 2, wc + 1): "\\"}
    up = {(wr - 3, wc - 1): "\\", (wr - 3, wc + 1): "/", (wr - 2, wc): "|"}
    done = len(WORD) * SLOT
    css.append(keyframes("wd", [(0, 1), (done, 0), (FADE_OUT[0], 1), (T, 1)], op))
    css.append(keyframes("wu", [(0, 0), (done, 1), (FADE_OUT[0], 0), (T, 0)], op))
    css.append(f".wd {{ animation: wd {step}; }} .wu {{ opacity: 0; animation: wu {step}; }}")
    els.append(f'<g class="crane">{text_runs(hat)}</g><g class="hook">{text_runs(body)}'
               f'<g class="wd">{text_runs(down)}</g><g class="wu">{text_runs(up)}</g></g>')

    # the letters
    for i, g in enumerate(WORD):
        a, b = carry(i)
        base = i * SLOT
        css.append(keyframes(f"m{i}", letter_path(i), tr))
        css.append(keyframes(f"o{i}", [(0, 0), (base, 0), (base + 0.5, 1), (FADE_OUT[0], 1), (FADE_OUT[1], 0), (T, 0)], op))
        css.append(keyframes(f"r{i}", [(0, 1), (a, 0), (b, 1), (T, 1)], op))
        css.append(keyframes(f"s{i}", [(0, 0), (a, 1), (b, 0), (T, 0)], op))
        sx, sy = SLOT_POS[i]
        css.append(f".m{i} {{ transform: translate({sx:.1f}px, {sy:.1f}px); animation: m{i} {anim}; }}"
                   f".o{i} {{ animation: o{i} {lin}; }}"
                   f".r{i} {{ animation: r{i} {step}; }}"
                   f".s{i} {{ opacity: 0; animation: s{i} {step}; }}")
        els.append(f'<g class="m{i}"><g class="o{i}"><use class="r{i}" href="#r{g}" xlink:href="#r{g}"/>'
                   f'<use class="s{i}" href="#s{g}" xlink:href="#s{g}"/></g></g>')

    # still picture for people who ask for less motion: the finished word, crane at rest
    css.append("@media (prefers-reduced-motion: reduce) { * { animation: none !important; } .up { opacity: 1; } }")

    label = ("A 3D ASCII tower crane on a building site. It lifts the letters N, A, V, A, C, O, N off a pallet "
             "one at a time and sets them in a row on top of a steel frame, then the row resets and it starts again.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" '
            f'width="{W}" height="{H}" role="img" aria-label="{label}">\n<title>{label}</title>\n'
            f'<style>\n' + "\n".join(css) + "\n</style>\n<defs>" + "".join(defs) + "</defs>\n" + "\n".join(els) + "\n</svg>\n")


# ---------------------------------------------------------------- text preview of any moment

def peek(t):
    cv, under_slot, under_pallet, hidden = static_parts()
    grid = [row[:] for row in cv.ch]
    show_hide = set()
    for i in range(len(WORD)):
        if carry(i)[1] <= t < FADE_OUT[0]:
            show_hide |= under_slot[i]
    for i in range(len(WORD)):
        if i * SLOT + 0.25 <= t < i * SLOT + 2.75:
            show_hide |= under_pallet
    for r, c in show_hide:
        if 0 <= r < cv.rows and 0 <= c < cv.cols:
            grid[r][c] = " "

    def stamp(cells, x, y):
        c0, r0 = int(round(x / CW)), int(round(y / CH))
        for (r, c), ch in cells.items():
            rr, cc = r0 + r, c0 + c
            if 0 <= rr < cv.rows and 0 <= cc < cv.cols:
                grid[rr][cc] = ch

    hx, hy = hook_at(t)
    clip_row = TROLLEY_ROW + 1
    c0, r0 = int(round(hx / CW)), int(round(hy / CH))
    for r in range(TOP - 3 - 60, TOP - 3):
        if r0 + r >= clip_row:
            grid[r0 + r][c0 + CI2] = "|"
    stamp({(r, c + k): ch for r, c, s in HOOK for k, ch in enumerate(s)}, hx, hy)
    for k, ch in enumerate("[o-o]"):
        grid[TROLLEY_ROW][c0 + CI2 - 2 + k] = ch
    for i, g in enumerate(WORD):
        vis, carried, x, y, _ = letter_state(i, t)
        if not vis:
            continue
        if carried:
            j = int(((t % SWING) / SWING) * SWAY_FRAMES) % SWAY_FRAMES
            stamp(grid_cells(SPR[g][j]), x, y)
            sr, sc, ss = SLING
            stamp({(sr, sc + k): ch for k, ch in enumerate(ss) if ch != " "}, x, y)
        else:
            stamp(grid_cells(SPR[g][0]), x, y)
    return "\n".join("".join(row).rstrip() for row in grid)


def main():
    args = sys.argv[1:]
    if args and args[0] == "--peek":
        for a in args[1:]:
            print(f"---- t = {a}s")
            print(peek(float(a)))
        return
    if args and args[0] == "--frames":
        for g in sorted(set(WORD)):
            for j in (0, 2, 3, 9):
                print(f"---- {g} sway {sway(j):+.0f} deg")
                print("\n".join(SPR[g][j]))
        return
    global START
    if args and args[0] == "--at":            # test build that opens at a given second of the loop
        START = -float(args[1])
        args = args[2:]
    out = Path(args[0]) if args else Path(__file__).parent.parent / "assets"
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        p = out / f"crane-{theme}.svg"
        p.write_text(build_svg(theme), encoding="utf-8")
        print(f"wrote {p.name}: {p.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
