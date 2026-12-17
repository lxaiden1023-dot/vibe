"""Galmuri9 pixel font for free text (player names, Korean help text).

The game's own 5x7 font (font.py) only has upper-case Latin letters, so anything a
player types goes through this font, which also covers Hangul. If the font file
is missing, pygame's default font is used so the game still runs.
"""
import os
import pygame

FONT_PATH = os.path.join(os.path.dirname(__file__), "assets", "fonts", "Galmuri9.ttf")
SIZE = 10          # Galmuri9 is pixel-exact at 10 px
_fonts = {}
_cache = {}


def get(size=SIZE):
    f = _fonts.get(size)
    if f is None:
        if not pygame.font.get_init():
            pygame.font.init()
        try:
            f = pygame.font.Font(FONT_PATH, size)
        except (OSError, FileNotFoundError):
            f = pygame.font.Font(None, size + 4)
        _fonts[size] = f
    return f


def render(text, color, shadow=None, size=SIZE):
    """Crisp (non-antialiased) text, optionally with a 1 px outline colour."""
    key = (text, tuple(color), tuple(shadow) if shadow else None, size)
    surf = _cache.get(key)
    if surf is not None:
        return surf
    f = get(size)
    base = f.render(text, False, color)
    if shadow is None:
        surf = base
    else:
        sh = f.render(text, False, shadow)
        surf = pygame.Surface((base.get_width() + 2, base.get_height() + 2), pygame.SRCALPHA)
        for dx, dy in ((0, 1), (1, 0), (2, 1), (1, 2), (2, 2)):
            surf.blit(sh, (dx, dy))
        surf.blit(base, (1, 1))
    if len(_cache) > 400:
        _cache.clear()
    _cache[key] = surf
    return surf


def width(text, size=SIZE):
    return get(size).size(text)[0]


def draw(surf, text, x, y, color, shadow=None, align="left", size=SIZE):
    """Draw text; y is the top of the 5x7-font line it replaces (baseline-matched)."""
    img = render(text, color, shadow, size)
    if align == "center":
        x -= img.get_width() // 2
    elif align == "right":
        x -= img.get_width()
    surf.blit(img, (x - (1 if shadow else 0), y - 2 - (1 if shadow else 0)))
    return img.get_width()


def draw_clipped(surf, text, x, y, w, color, shadow=None, t=0.0, align="left"):
    """Draw text inside a w-pixel column; text that doesn't fit scrolls back and forth."""
    img = render(text, color, shadow)
    tw = img.get_width()
    top = y - 2 - (1 if shadow else 0)
    if tw <= w:
        if align == "right":
            x += w - tw
        surf.blit(img, (x, top))
        return
    over = tw - w
    period = 1.2 + over / 18.0        # pause, scroll at 18 px/s, pause, back
    ph = (t % (2 * period)) / period
    k = ph if ph < 1 else 2 - ph
    k = min(1.0, max(0.0, (k - 0.15) / 0.7))
    off = int(over * k)
    surf.blit(img, (x, top), pygame.Rect(off, 0, w, img.get_height()))

