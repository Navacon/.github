"""The Navacon logo as shapes the 3D renderer can extrude.

tools/logo_mask.txt is the logo (dark-text version) as a 1260 x 567 colour mask.
This module splits it into the seven wordmark letters (w) and the five pieces of
the chevron mark (three blue, two green), each a set of mask pixels, and gives
each piece's outline in logo units: 1 unit = the wordmark's cap height / CAP.
"""
from pathlib import Path

MASK_FILE = Path(__file__).with_name("logo_mask.txt")


def load_mask():
    rows = []
    for line in MASK_FILE.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        row = []
        for run in line.split():
            row.extend(run[0] * int(run[1:]))
        rows.append("".join(row))
    return rows


MASK = load_mask()
MH, MW = len(MASK), len(MASK[0])


def components(kind):
    """4-connected pieces of one colour, as sets of (x, y) mask pixels, left to right."""
    seen, out = set(), []
    for y in range(MH):
        for x in range(MW):
            if MASK[y][x] != kind or (x, y) in seen:
                continue
            stack, comp = [(x, y)], set()
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                comp.add((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < MW and 0 <= ny < MH and (nx, ny) not in seen and MASK[ny][nx] == kind:
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            if len(comp) > 30:                      # drop stray edge pixels
                out.append(comp)
    return sorted(out, key=lambda c: min(x for x, _ in c))


def bbox(pix):
    xs = [x for x, _ in pix]
    ys = [y for _, y in pix]
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


LETTERS = components("w")
BLUE = components("b")
GREEN = components("g")
_N = bbox(LETTERS[0])                          # the flat-topped N sets cap height and baseline
CAP_TOP, BASE = _N[1], _N[3]                   # (C and O overshoot both by a few pixels, as type does)
CAP_PX = BASE - CAP_TOP

CAP = 7.5                                      # cap height in world units (1 unit = 2 columns)
SCALE = CAP / CAP_PX                           # world units per mask pixel
LETTER_DEPTH = 1.4                             # how thick the block letters are
MARK_ORDER = [("b", 0), ("g", 1), ("g", 0), ("b", 2), ("b", 1)]   # big blue, green top, green bottom, blue bar, blue tip


def letter_prism(i):
    """Wordmark letter i as a slab centred on z = 0, local origin at the bottom centre of its box."""
    x0, _, x1, _ = bbox(LETTERS[i])
    from crane3d import MaskPrism
    return MaskPrism(LETTERS[i], SCALE, (x0 + x1) / 2, BASE, -LETTER_DEPTH / 2, LETTER_DEPTH / 2)


def letter_x(i):
    """Centre of letter i's box, in units from the logo's left edge."""
    x0, _, x1, _ = bbox(LETTERS[i])
    return (x0 + x1) / 2 * SCALE


def mark_prisms(z0, z1):
    """The five chevron pieces as (colour, prism); local origin = the logo's bottom-left corner."""
    from crane3d import MaskPrism
    return [(k, MaskPrism((BLUE if k == "b" else GREEN)[j], SCALE, 0, MH, z0, z1)) for k, j in MARK_ORDER]


def piece_centre(k, j):
    x0, y0, x1, y1 = bbox((BLUE if k == "b" else GREEN)[j])
    return (x0 + x1) / 2 * SCALE, (MH - (y0 + y1) / 2) * SCALE


if __name__ == "__main__":
    print(f"mask {MW}x{MH}; cap {CAP_TOP}..{BASE} = {CAP_PX}px")
    for name, comps in (("letter", LETTERS), ("blue", BLUE), ("green", GREEN)):
        for c in comps:
            print(name, bbox(c), len(c))
