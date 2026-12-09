"""Build the animated crane banner for the Navacon org profile, in dark and light.

Usage:  python tools/make_crane.py [out_dir]          (default: ../assets)
        python tools/make_crane.py --peek 9.0 55.0    (print the scene as text at those seconds)
        python tools/make_crane.py --at 55 out_dir    (a test build that opens at that second)

A tower crane in Navacon blue picks the wordmark letters N A V A C O N off a pallet
one at a time, swings each across (the letter turns a little on the rope, rendered
in 3D), and sets it down on the deck of a steel frame. When the word is done, the
blue and green chevron mark slides together beside it, so the finished frame is the
Navacon logo. It holds, fades, and starts over. The letters and the mark are cut
from the real logo (tools/logo_mask.txt). All motion is CSS inside the SVG, so
GitHub plays it in an <img>.
"""
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).parent))
from crane3d import CW, CH, FONT, letter_sprite, placed_cells  # noqa: E402
import logo  # noqa: E402
import scene  # noqa: E402
from scene import VIEW, W, H, K, AXIS_Z, SLOTS, SLAB_TOP, PALLET_X, PALLET_TOP, CARRY_BASE, DECK, APEX, JIB_END, JIB_TOP, WORKER_X  # noqa: E402

MONO = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
WORD = "NAVACON"

# ---------------------------------------------------------------- timing (seconds)
SWING = 2.4                 # one full sway of a hanging letter
SLOT = 3 * SWING            # one letter, from fetching it to setting it down
HOLD = 4 * SWING            # the mark comes together, the whole logo holds, then the reset
T = round(len(WORD) * SLOT + HOLD, 3)  # 60.0 s, a whole number of sways so everything loops cleanly
START = round(-7 * SWING, 3)        # open the page part-way through (N and A already placed)
SWAY_DEG, SWAY_FRAMES = 24, 12
EASE = "cubic-bezier(.45,0,.55,1)"
FACE = "#"                  # the character every front face is drawn with
DONE = len(WORD) * SLOT     # 50.4 s: the last letter lands
FADE_OUT = (DONE + 8.0, DONE + 8.8)
MARK_T0, MARK_GAP, MARK_DUR = DONE + 0.8, 0.5, 1.8      # when each chevron piece starts settling in, and for how long
MARK_SLIDE = 1.8            # how far above its place (world units) each piece starts

# Colours. Brand values sampled from the logo PNGs: blue #005DAC, green #22B24C,
# wordmark #FAF9F1 (on dark) and #052240 (on light); grey #555E6B from src/lib/colors.js.
# The crane, letters and trolley clear 4.5:1 against GitHub's #0d1117 and #ffffff.
# The mark keeps the logo colours but is nudged where needed to clear 3:1 (WCAG non-text):
# light green #20a948 (logo #22b24c is 2.78:1 on white), dark blue sides #1262ae.
THEMES = {
    "dark": dict(crane="#3d8fd9", crane2="#7d8590", cab="#9198a1", rope="#6e7681", conc="#8b949e",
                 steel="#9198a1", steel2="#484f58", wood="#b08968", pipe="#22b24c", pipe2="#178a3a", ground="#3d444d",
                 letter="#faf9f1", letter2="#8b949e", mb="#1f78cc", mb2="#1262ae", mg="#22b24c", mg2="#178a3a",
                 sling="#22b24c", vest="#22b24c", hook="#c9d1d9", cable="#8b949e", beacon="#ff7b72",
                 glass="#58a6ff", fence="#2a3038"),
    "light": dict(crane="#005dac", crane2="#6e7781", cab="#555e6b", rope="#afb8c1", conc="#6e7781",
                  steel="#59636e", steel2="#c8d1da", wood="#8a6a3b", pipe="#20a948", pipe2="#13863a", ground="#d1d9e0",
                  letter="#052240", letter2="#555e6b", mb="#005dac", mb2="#003f75", mg="#20a948", mg2="#13863a",
                  sling="#13863a", vest="#13863a", hook="#59636e", cable="#8c959f", beacon="#cf222e",
                  glass="#4f8fd1", fence="#e1e6eb"),
}
STATIC_ORDER = ["fence", "ground", "steel2", "crane2", "rope", "conc", "wood", "pipe2", "pipe", "steel", "cab", "glass", "crane"]


# ---------------------------------------------------------------- letter sprites

# render grid (about 143 x 130 px); the letter's axis foot sits at the corner of cell (CI, RB)
GRID_C, GRID_R, CI, RB = int(143 / CW) + 1, int(130 / CH) + 1, round(63 / CW), round(100 / CH)
FIRST = {g: WORD.index(g) for g in WORD}     # which logo letter each glyph is cut from


def sway(j):
    return SWAY_DEG * math.sin(2 * math.pi * j / SWAY_FRAMES)


def all_sprites():
    """{glyph: [frame0 .. frameN-1]} cropped to one shared box, plus the crop offsets.

    Each frame is {(r, c): (char, face, depth)}."""
    raw = {}
    for g, i in FIRST.items():
        prism = logo.letter_prism(i)
        raw[g] = [letter_sprite(prism, sway(j), K, GRID_C, GRID_R, CI, RB, front=FACE) for j in range(SWAY_FRAMES)]
    cells = [rc for fr in raw.values() for f in fr for rc in f]
    r0, c0 = min(r for r, _ in cells), min(c for _, c in cells)
    c1 = max(c for _, c in cells)
    pad = 7                                                 # room above for the hook block and slings
    out = {g: [{(r - r0 + pad, c - c0): v for (r, c), v in f.items()} for f in fr] for g, fr in raw.items()}
    return out, CI - c0, RB - r0 + pad, pad, c1 - c0 + 1


SPR, CI2, RB2, TOP, SPR_W = all_sprites()


def sling(g):
    """The two sling legs for glyph g (only while carrying): they spread from just under the hook
    down to the top of that glyph, so a round letter like C hangs from them as a square N does."""
    top = min(r for f in SPR[g] for r, _ in f)
    out = {}
    for k, r in enumerate(range(TOP - 1, top)):
        out[(r, CI2 - 3 - k)], out[(r, CI2 + 3 + k)] = "/", "\\"
    return out


SLINGS = {g: sling(g) for g in set(WORD)}
# the hook block: two sheaves the rope falls wrap, the block's cheek plates, the shank and hook
BLOCK = [(TOP - 6, CI2 - 2, "(o-o)"), (TOP - 5, CI2 - 2, "|###|"), (TOP - 4, CI2 - 1, r"\_/")]
HOOK = [(TOP - 3, CI2, "|"), (TOP - 2, CI2, "J")]          # relative to the letter grid
FALLS = (CI2 - 1, CI2 + 1)                                  # the two rope falls, down to the sheaves


def cells_of(rows, dr=0, dc=0):
    """[(row, col, text)] -> {(r, c): ch}, spaces left out."""
    return {(r + dr, c + k + dc): ch for r, c, s in rows for k, ch in enumerate(s) if ch != " "}


def snap_pos(x, y):
    """px translate of a sprite whose axis foot is at world (x, y, AXIS_Z), snapped to whole cells."""
    px, py = VIEW.px(x, y, AXIS_Z)
    return round((px - CI2 * CW) / CW) * CW, round((py - RB2 * CH) / CH) * CH


ROWS_UP = int(H / CH) + 2                                   # rope long enough to reach the trolley from anywhere
PALLET = snap_pos(PALLET_X, PALLET_TOP)
SLOT_POS = [snap_pos(x, SLAB_TOP) for x in SLOTS]
HIGH_Y = snap_pos(PALLET_X, CARRY_BASE)[1]
DECK_ROW = int(VIEW.px(0, DECK, 0)[1] // CH)
TROLLEY_ROW = DECK_ROW + 1
# the trolley: wheels running on the jib's bottom chord, its frame, and the two sheaves the falls drop from
TROLLEY = [(DECK_ROW, CI2 - 2, "o   o"), (TROLLEY_ROW, CI2 - 2, "[o#o]")]


def at(cells, x, y):
    """Sprite cells moved to a px translate: {(r, c): value} in canvas cells."""
    c0, r0 = int(round(x / CW)), int(round(y / CH))
    return {(r0 + r, c0 + c): v for (r, c), v in cells.items()}


def rest_sprites():
    """The resting pose of each placed letter. Where two neighbours' cells land on the same
    character cell (a slanted stroke next to the extruded side of the letter before it),
    the nearer face keeps it, so no cell is ever drawn twice."""
    placed = [at(SPR[g][0], *SLOT_POS[i]) for i, g in enumerate(WORD)]
    owner = {}
    for i, cells in enumerate(placed):
        for rc, (_, _, z) in cells.items():
            if rc not in owner or z < placed[owner[rc]][rc][2]:
                owner[rc] = i
    out = []
    for i, g in enumerate(WORD):
        keep = {rc for rc in placed[i] if owner[rc] == i}
        c0, r0 = int(round(SLOT_POS[i][0] / CW)), int(round(SLOT_POS[i][1] / CH))
        out.append({(r, c): v for (r, c), v in SPR[g][0].items() if (r0 + r, c0 + c) in keep})
    return out


REST = rest_sprites()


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
    pts += [(DONE + 0.6, prev[0], HIGH_Y), (DONE + 2.6, px, HIGH_Y), (T, px, HIGH_Y)]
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


def fade(t, t_in):
    """Opacity of something that fades in over 0.5 s from t_in and out with the word."""
    if t < t_in:
        return 0.0
    if t < t_in + 0.5:
        return (t - t_in) / 0.5
    if t < FADE_OUT[0]:
        return 1.0
    if t < FADE_OUT[1]:
        return 1 - (t - FADE_OUT[0]) / (FADE_OUT[1] - FADE_OUT[0])
    return 0.0


def letter_state(i, t):
    """(visible, carried, x, y, opacity) of letter i at time t."""
    a, b = carry(i)
    op = fade(t, i * SLOT)
    if t < a:
        x, y = PALLET
    elif t < b:
        x, y = hook_at(t)
    else:
        x, y = SLOT_POS[i]
    return op > 0.5, a <= t < b, x, y, op


# ---------------------------------------------------------------- the chevron mark

def mark_parts():
    """[(colour, cells)] for the five pieces at their final place, nearer piece winning shared cells,
    plus each piece's slide-in offset in px."""
    pieces = scene.mark_pieces()
    raw = [(k, placed_cells(VIEW, p, lift=0.04, front=FACE)) for k, p in pieces]
    owner = {}
    for n, (_, cells) in enumerate(raw):
        for rc, (_, _, z) in cells.items():
            if rc not in owner or z < raw[owner[rc]][1][rc][2]:
                owner[rc] = n
    parts = [(k, {rc: v for rc, v in cells.items() if owner[rc] == n}) for n, (k, cells) in enumerate(raw)]
    # each piece fades in a little above and outside its place and is set down into it,
    # so the five close on the diamond like parts being set (a short move, so no piece
    # passes through the letters on its way)
    boxes = [logo.bbox(c) for c in logo.BLUE + logo.GREEN]
    cx = (min(b[0] for b in boxes) + max(b[2] for b in boxes)) / 2 * logo.SCALE
    half = (max(b[2] for b in boxes) - min(b[0] for b in boxes)) / 2 * logo.SCALE
    offs = []
    for k, j in logo.MARK_ORDER:
        px, _ = logo.piece_centre(k, j)
        offs.append((MARK_SLIDE * K * 0.5 * (px - cx) / half, -MARK_SLIDE * K))
    return parts, offs


MARK, MARK_OFF = mark_parts()


def mark_window(n):
    t0 = MARK_T0 + n * MARK_GAP
    return t0, t0 + MARK_DUR


def mark_state(n, t):
    """(dx, dy, opacity) of chevron piece n at time t."""
    t0, t1 = mark_window(n)
    ox, oy = MARK_OFF[n]
    if t < t0 or t >= FADE_OUT[1]:
        return ox, oy, 0.0
    if t < t1:
        f = (t - t0) / (t1 - t0)
        e = f * f * (3 - 2 * f)
        return ox * (1 - e), oy * (1 - e), min(1.0, f / 0.6)
    return 0.0, 0.0, fade(t, 0)


# ---------------------------------------------------------------- static scene and what the letters hide

def static_parts():
    cv = scene.build()
    under_slot = [set(at(REST[i], *SLOT_POS[i])) for i in range(len(WORD))]
    under_pallet = set().union(*[set(at(SPR[g][0], *PALLET)) for g in WORD])
    under_mark = [set(cells) for _, cells in MARK]
    hidden = set().union(*under_slot) | under_pallet | set().union(*under_mark)
    return cv, under_slot, under_pallet, under_mark, hidden


# ---------------------------------------------------------------- SVG writing

GAP = 1                     # join only touching cells into one <text> run


def runs(cells):
    """cells: {(r, c): ch} -> [(r, c, text)] runs of touching characters on a row.
    Do not bridge gaps with spaces to get fewer, longer runs: each run carries textLength,
    and padded runs measured slower per frame in headless Chrome (about 110 ms vs 80 ms a
    frame at 7 px, 2026-12-09), not faster, and the file grows."""
    out = []
    for r in sorted({r for r, _ in cells}):
        cs = sorted(c for rr, c in cells if rr == r)
        start = prev = cs[0]
        buf = cells[(r, start)]
        for c in cs[1:]:
            if c - prev <= GAP:
                buf += " " * (c - prev - 1) + cells[(r, c)]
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
        x, y = dx + c * CW, dy + (r + 0.8) * CH
        tl = f' textLength="{len(s) * CW:.1f}"' if len(s) > 2 else ""
        parts.append(f'<text x="{x:.1f}" y="{y:.1f}"{tl}>{escape(s)}</text>')
    return "".join(parts)


def faced(cells, front, side):
    """Front-face characters in one colour class, side faces in another."""
    f = {rc: v[0] for rc, v in cells.items() if v[1] == "f"}
    s = {rc: v[0] for rc, v in cells.items() if v[1] != "f"}
    return (f'<g class="{side}">{text_runs(s)}</g>' if s else "") + (f'<g class="{front}">{text_runs(f)}</g>' if f else "")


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
    cv, under_slot, under_pallet, under_mark, hidden = static_parts()
    css = [f"text {{ font-family: {MONO}; font-size: {FONT:g}px; white-space: pre; }}"]
    for k, v in pal.items():
        css.append(f".{k} {{ fill: {v}; }}")
    anim = f"{T}s {EASE} {START}s infinite"
    step = f"{T}s step-end {START}s infinite"
    lin = f"{T}s linear {START}s infinite"
    els = []

    # static layers, minus the cells a placed letter, the waiting letter or the mark will cover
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
        return f'<g class="{cls}">{"".join(parts)}</g>' if parts else ""

    # the deck under each slot: shown until that letter lands, back as the word fades
    for i, cellset in enumerate(under_slot):
        land = carry(i)[1]
        g = cover_group(f"u{i}", cellset)
        if g:
            css.append(keyframes(f"u{i}", [(0, 1), (land - 0.01, 1), (land, 0), (FADE_OUT[0], 0), (FADE_OUT[1], 1), (T, 1)], op))
            css.append(f".u{i} {{ opacity: 0; animation: u{i} {lin}; }}")
            els.append(g)
    # the frame behind each chevron piece: shown until the piece is home, back as the logo fades
    taken = set().union(*under_slot)
    for n, cellset in enumerate(under_mark):
        home = mark_window(n)[1]
        g = cover_group(f"v{n}", cellset - taken)
        if g:
            css.append(keyframes(f"v{n}", [(0, 1), (home - 0.15, 1), (home, 0), (FADE_OUT[0], 0), (FADE_OUT[1], 1), (T, 1)], op))
            css.append(f".v{n} {{ opacity: 0; animation: v{n} {lin}; }}")
            els.append(g)
        taken |= cellset
    # the pallet top: hidden while a letter sits on it
    pts = [(0, 1)]
    for i in range(len(WORD)):
        b = i * SLOT
        pts += [(b, 1), (b + 0.5, 0), (b + 2.75, 0), (b + 2.76, 1)]
    pts += [(T, 1)]
    css.append(keyframes("up", pts, op))
    css.append(f".up {{ animation: up {lin}; }}")
    els.append(cover_group("up", under_pallet - taken))

    # beacons on the tower head and the jib tip
    for k, (x, y, z) in enumerate(((APEX[0], APEX[1] + 0.9, APEX[2]), (JIB_END, JIB_TOP + 0.9, 0.0))):
        px, py = VIEW.px(x, y, z)
        els.append(f'<text class="beacon bk" x="{px - CW / 2:.1f}" y="{py + 2:.1f}" style="animation-delay:{-0.8 * k:.1f}s">*</text>')
    css.append("@keyframes bk { 0%, 55% { opacity: 1; } 60%, 100% { opacity: .12; } } .bk { animation: bk 1.6s step-end infinite; }")

    # letter art, defined once: each slot's resting pose, and each glyph's swaying set with its slings
    defs = []
    css.append(f"@keyframes fk {{ 0% {{ opacity: 1; }} {100 / SWAY_FRAMES:.3f}% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}")
    css.append(f".fr {{ opacity: 0; animation: fk {SWING}s step-end infinite; }}")
    for j in range(SWAY_FRAMES):
        css.append(f".fr{j} {{ animation-delay: {j * SWING / SWAY_FRAMES - SWING + START:.3f}s; }}")
    for i in range(len(WORD)):
        defs.append(f'<g id="r{i}">{faced(REST[i], "letter", "letter2")}</g>')
    for g in sorted(set(WORD)):
        frames = "".join(f'<g class="fr fr{j}">{faced(f, "letter", "letter2")}</g>' for j, f in enumerate(SPR[g]))
        defs.append(f'<g id="s{g}">{frames}<g class="sling">{text_runs(SLINGS[g])}</g></g>')

    # the hook and its rope, clipped so the rope starts under the trolley
    cable = {(r, c): "|" for r in range(TOP - 7 - ROWS_UP, TOP - 6) for c in FALLS}
    css.append(keyframes("hk", [(t, x, y) for t, x, y in PATH], tr))
    hx, hy = PALLET[0], HIGH_Y
    css.append(f".hk {{ transform: translate({hx:.1f}px, {hy:.1f}px); animation: hk {anim}; }}")
    clip_y = (TROLLEY_ROW + 1) * CH - 1
    defs.append(f'<clipPath id="belowtrolley"><rect x="0" y="{clip_y:.1f}" width="{W}" height="{H}"/></clipPath>')
    els.append(f'<g clip-path="url(#belowtrolley)"><g class="hk"><g class="cable">{text_runs(cable)}</g>'
               f'<g class="crane">{text_runs(cells_of(BLOCK))}</g><g class="hook">{text_runs(cells_of(HOOK))}</g></g></g>')
    # trolley rides under the jib
    css.append(keyframes("tk", [(t, x, 0.0) for t, x, y in PATH], tr))
    css.append(f".tk {{ transform: translate({hx:.1f}px, 0px); animation: tk {anim}; }}")
    els.append(f'<g class="tk crane">{text_runs(cells_of(TROLLEY))}</g>')

    # a signaller in a green hard hat and vest beside the pallet; arms up when the logo is done
    wx, wy = VIEW.px(WORKER_X, 0.0, 0.4)
    wc, wr = int(round(wx / CW)), int(wy // CH)
    hat = {(wr - 4, wc - 1 + k): ch for k, ch in enumerate("_n_")}
    head = {(wr - 3, wc): "o", (wr - 1, wc - 1): "/", (wr - 1, wc + 1): "\\"}
    down = {(wr - 2, wc - 1): "/", (wr - 2, wc + 1): "\\"}
    up = {(wr - 3, wc - 1): "\\", (wr - 3, wc + 1): "/"}
    vest = {(wr - 2, wc): "|"}
    done = mark_window(len(MARK) - 1)[1]
    css.append(keyframes("wd", [(0, 1), (done, 0), (FADE_OUT[0], 1), (T, 1)], op))
    css.append(keyframes("wu", [(0, 0), (done, 1), (FADE_OUT[0], 0), (T, 0)], op))
    css.append(f".wd {{ animation: wd {step}; }} .wu {{ opacity: 0; animation: wu {step}; }}")
    els.append(f'<g class="vest">{text_runs(hat)}{text_runs(vest)}</g><g class="hook">{text_runs(head)}'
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
        # on the pallet and in the air a letter uses its glyph's shared art; once set down, its own resting pose
        els.append(f'<g class="m{i}"><g class="o{i}"><use class="r{i}" href="#r{i}" xlink:href="#r{i}"/>'
                   f'<use class="s{i}" href="#s{g}" xlink:href="#s{g}"/></g></g>')

    # the chevron mark: five pieces are set in one after another and lock together
    for n, (k, cells) in enumerate(MARK):
        t0, t1 = mark_window(n)
        ox, oy = MARK_OFF[n]
        mid = t0 + 0.6 * (t1 - t0)
        css.append(keyframes(f"k{n}", [(0, ox, oy), (t0, ox, oy), (t1, 0, 0), (FADE_OUT[1], 0, 0),
                                       (FADE_OUT[1] + 0.01, ox, oy), (T, ox, oy)], tr))
        css.append(keyframes(f"q{n}", [(0, 0), (t0, 0), (mid, 1), (FADE_OUT[0], 1), (FADE_OUT[1], 0), (T, 0)], op))
        css.append(f".k{n} {{ animation: k{n} {anim}; }} .q{n} {{ animation: q{n} {lin}; }}")
        els.append(f'<g class="k{n}"><g class="q{n}">{faced(cells, "m" + k, "m" + k + "2")}</g></g>')

    # still picture for people who ask for less motion: the finished logo, crane at rest
    css.append("@media (prefers-reduced-motion: reduce) { * { animation: none !important; } .up { opacity: 1; } }")

    label = ("A 3D ASCII tower crane in Navacon blue on a building site. It lifts the letters N, A, V, A, C, O, N "
             "off a pallet one at a time and sets them on top of a steel frame; then the blue and green chevron mark "
             "slides together beside them, making the Navacon logo, and the scene starts again.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" '
            f'width="{W}" height="{H}" role="img" aria-label="{label}">\n<title>{label}</title>\n'
            f'<style>\n' + "\n".join(css) + "\n</style>\n<defs>" + "".join(defs) + "</defs>\n" + "\n".join(els) + "\n</svg>\n")


# ---------------------------------------------------------------- text preview of any moment

def peek(t, faces=False):
    """The scene at time t as text. faces=True marks side faces in lower-case-ish symbols:
    letters' sides as ',', the mark's blue as 'b' and green as 'g' (front) / 'B' 'G' (side)."""
    cv, under_slot, under_pallet, under_mark, hidden = static_parts()
    grid = [row[:] for row in cv.ch]
    show_hide = set()
    for i in range(len(WORD)):
        if carry(i)[1] <= t < FADE_OUT[0]:
            show_hide |= under_slot[i]
    for i in range(len(WORD)):
        if i * SLOT + 0.25 <= t < i * SLOT + 2.75:
            show_hide |= under_pallet
    for n in range(len(MARK)):
        if mark_window(n)[1] <= t < FADE_OUT[0]:
            show_hide |= under_mark[n]
    for r, c in show_hide:
        if 0 <= r < cv.rows and 0 <= c < cv.cols:
            grid[r][c] = " "

    def stamp(cells, x, y):
        for (rr, cc), v in at(cells, x, y).items():
            if 0 <= rr < cv.rows and 0 <= cc < cv.cols:
                ch = v if isinstance(v, str) else v[0]
                if faces and not isinstance(v, str) and v[1] != "f":
                    ch = ","
                grid[rr][cc] = ch

    hx, hy = hook_at(t)
    clip_row = TROLLEY_ROW + 1
    c0, r0 = int(round(hx / CW)), int(round(hy / CH))
    for r in range(TOP - 7 - ROWS_UP, TOP - 6):
        if r0 + r >= clip_row:
            for c in FALLS:
                grid[r0 + r][c0 + c] = "|"
    stamp(cells_of(BLOCK + HOOK), hx, hy)
    for (r, c), ch in cells_of(TROLLEY, dc=c0).items():
        grid[r][c] = ch
    for i, g in enumerate(WORD):
        vis, carried, x, y, _ = letter_state(i, t)
        if not vis:
            continue
        if carried:
            j = int(((t % SWING) / SWING) * SWAY_FRAMES) % SWAY_FRAMES
            stamp(SPR[g][j], x, y)
            stamp(SLINGS[g], x, y)
        elif y == SLOT_POS[i][1] and x == SLOT_POS[i][0]:
            stamp(REST[i], x, y)
        else:
            stamp(SPR[g][0], x, y)
    for n, (k, cells) in enumerate(MARK):
        dx, dy, o = mark_state(n, t)
        if o > 0.5:
            if faces:
                cells = {rc: ((k if v[1] == "f" else k.upper()), "f", v[2]) for rc, v in cells.items()}
            stamp(cells, dx, dy)
    return "\n".join("".join(row).rstrip() for row in grid)


def main():
    global START
    args = sys.argv[1:]
    if args and args[0] in ("--peek", "--faces"):
        for a in args[1:]:
            print(f"---- t = {a}s")
            print(peek(float(a), faces=args[0] == "--faces"))
        return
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
