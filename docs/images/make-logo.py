"""Draws the PINECONE word mark: the pmndrs mark as the P, then letters on the same grid as pine and ping
(squares of 240 with gaps of 40, letter spacing of 120; each 3-column letter frees its top-left block and joins
one 2x2 corner chevron as a single path).

    python3 docs/images/make-logo.py       writes logo.svg, logo-dark.svg and logo-light.svg next to itself"""
from pathlib import Path

U, S, G, SEP = 280, 240, 40, 120  # grid step, square, inner gap, letter gap
MARK = [(1, 2), (1, 1), (0, 1)]   # the three loose squares of the pmndrs mark; its joined corner is drawn as a path

# Each letter: (width in columns, loose squares as (col, row), optional chevron (col, row, corner))
# corner: "tr" (top-right), "bl" (bottom-left) inside a 2x2 (520x520) cell box.
LETTERS = {
    "I": (2, [(1, 0)], (0, 1, "tr")),
    "N": (3, [(0, 1), (0, 2), (2, 2)], (1, 0, "tr")),
    "E": (3, [(1, 0), (2, 0), (1, 1), (2, 2)], (0, 1, "bl")),
    "C": (3, [(1, 0), (2, 0), (2, 2)], (0, 1, "bl")),
    "O": (3, [(0, 1), (0, 2), (1, 2), (2, 2)], (1, 0, "tr")),
}


def chevron_path(x, y, kind):
    if kind == "tr":
        return f"M{x + U} {y}H{x}V{y + S}H{x + U}V{y + 2 * U - G}H{x + 2 * U - G}V{y}H{x + U}Z"
    if kind == "bl":
        return f"M{x} {y}H{x + S}V{y + U}H{x + 2 * U - G}V{y + 2 * U - G}H{x}V{y}Z"
    raise ValueError(f"unknown chevron kind: {kind}")


def shapes(word, x0, y0, fill):
    out = [f'<rect x="{x0 + c * U}" y="{y0 + r * U}" width="{S}" height="{S}" fill="{fill}" fill-opacity="0.33"/>' for c, r in MARK]
    out.append(f'<path fill-rule="evenodd" clip-rule="evenodd" d="{chevron_path(x0 + U, y0, "tr")}" fill="{fill}"/>')
    x = x0 + 3 * U - G + SEP
    for ch in word[1:]:
        cols, squares, chev = LETTERS[ch]
        out += [f'<rect x="{x + c * U}" y="{y0 + r * U}" width="{S}" height="{S}" fill="{fill}" fill-opacity="0.33"/>' for c, r in squares]
        if chev:
            cx, cy, kind = chev
            out.append(f'<path fill-rule="evenodd" clip-rule="evenodd" d="{chevron_path(x + cx * U, y0 + cy * U, kind)}" fill="{fill}"/>')
        x += cols * U - G + SEP
    return out, x - SEP - x0


def svg(word, fill, margin=0, background=None):
    body, w = shapes(word, margin, margin, fill)
    width, height = w + 2 * margin, 3 * U - G + 2 * margin
    head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" fill="none" role="img" aria-label="{word}">'
    back = [f'<rect x="0" y="0" width="{width}" height="{height}" fill="{background}"/>'] if background else []
    return "\n".join([head, *back, *body, "</svg>"]) + "\n"


here = Path(__file__).parent
(here / "logo.svg").write_text(svg("PINECONE", "white", margin=480, background="black"))
(here / "logo-dark.svg").write_text(svg("PINECONE", "white"))
(here / "logo-light.svg").write_text(svg("PINECONE", "black"))
