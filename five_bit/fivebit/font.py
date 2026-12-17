"""A hand-made 5x7 pixel font so every bit of text matches the retro art."""
import pygame

_G = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
    ",": [".....", ".....", ".....", ".....", ".....", "..#..", ".#..."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    ":": [".....", "..#..", ".....", ".....", ".....", "..#..", "....."],
    "-": [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "'": ["..#..", "..#..", ".....", ".....", ".....", ".....", "....."],
    '"': [".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "[": [".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."],
    "]": [".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "=": [".....", ".....", "#####", ".....", "#####", ".....", "....."],
    "%": ["##..#", "##..#", "...#.", "..#..", ".#...", "#..##", "#..##"],
    ">": [".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."],
    "<": ["...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."],
    "*": [".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."],
    "#": [".#.#.", "#####", ".#.#.", ".#.#.", ".#.#.", "#####", ".#.#."],
    "x": [".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    "^": ["..#..", ".#.#.", "#...#", ".....", ".....", ".....", "....."],
}

GLYPH_W, GLYPH_H, SPACING = 5, 7, 1
_cache = {}


def _glyph(ch):
    if ch in _G:
        return _G[ch]
    up = ch.upper()
    return _G.get(up, _G["?"])


def is_wide(text):
    """Text with characters the 5x7 font lacks (e.g. Hangul) is drawn with Galmuri."""
    return any(ord(ch) > 126 for ch in text)


def _render_wide(text, color, scale, shadow, shadow_off):
    """Galmuri9 rendering aligned to this font's grid: the top of the glyphs sits at y."""
    from . import textfont  # local import: textfont loads the TTF lazily
    f = textfont.get()
    base = f.render(text, False, color)
    # Galmuri9 leaves one empty row above the glyphs; crop it so tops line up
    base = base.subsurface(pygame.Rect(0, 1, base.get_width(), base.get_height() - 1)).copy()
    off = shadow_off if shadow else 0
    surf = pygame.Surface((base.get_width() + off, base.get_height() + off), pygame.SRCALPHA)
    if shadow:
        sh = f.render(text, False, shadow)
        surf.blit(sh, (off, off - 1))
    surf.blit(base, (0, 0))
    if scale != 1:
        surf = pygame.transform.scale(surf, (surf.get_width() * scale, surf.get_height() * scale))
    return surf


def text_width(text, scale=1):
    if not text:
        return 0
    if is_wide(text):
        from . import textfont
        return textfont.width(text) * scale
    return (len(text) * (GLYPH_W + SPACING) - SPACING) * scale


def render(text, color, scale=1, shadow=None, shadow_off=1):
    """Return a surface with the text drawn (optionally with a drop shadow)."""
    key = (text, color, scale, shadow, shadow_off)
    surf = _cache.get(key)
    if surf is not None:
        return surf
    if is_wide(text):
        surf = _render_wide(text, color, scale, shadow, shadow_off)
        if len(_cache) > 600:
            _cache.clear()
        _cache[key] = surf
        return surf
    extra = shadow_off * scale if shadow else 0
    w = max(1, text_width(text, scale))
    surf = pygame.Surface((w + extra, GLYPH_H * scale + extra), pygame.SRCALPHA)
    layers = []
    if shadow:
        layers.append((shadow, extra))
    layers.append((color, 0))
    for col, off in layers:
        x = 0
        for ch in text:
            rows = _glyph(ch)
            for ry, row in enumerate(rows):
                for rx, c in enumerate(row):
                    if c == "#":
                        surf.fill(col, (x + rx * scale + off, ry * scale + off, scale, scale))
            x += (GLYPH_W + SPACING) * scale
    if len(_cache) > 600:
        _cache.clear()
    _cache[key] = surf
    return surf


def draw(surface, text, x, y, color, scale=1, shadow=None, align="left", shadow_off=1):
    s = render(text, color, scale, shadow, shadow_off)
    if align == "center":
        x -= s.get_width() // 2
    elif align == "right":
        x -= s.get_width()
    surface.blit(s, (int(x), int(y)))
    return s.get_width()


def wrap(text, max_chars):
    """Word-wrap to a width of max_chars 5x7 characters (measured in pixels, so
    Korean text, whose glyphs are wider, wraps correctly too)."""
    limit = max_chars * (GLYPH_W + SPACING) - SPACING
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = f"{cur} {w}" if cur else w
        if cur and text_width(cand) > limit:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def render_logo(text, scale, color, shadow):
    """Chunky bold title lettering with a soft purple under-shadow."""
    bold = scale // 2
    w = text_width(text, scale) + bold + scale
    h = GLYPH_H * scale + scale
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for col, ox, oy in ((shadow, -scale // 3, scale // 2 + 1), (color, 0, 0)):
        x = scale // 2
        for ch in text:
            for ry, row in enumerate(_glyph(ch)):
                for rx, c in enumerate(row):
                    if c == "#":
                        surf.fill(col, (x + rx * scale + ox, ry * scale + oy, scale + bold, scale))
            x += (GLYPH_W + SPACING) * scale
    return surf
