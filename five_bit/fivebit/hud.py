"""HUD widgets and framed panels in the style of the title art."""
import pygame

from .settings import W, H, CREAM, WHITE, GOLD, OUTLINE
from . import font, art


def frame(surf, rect, fill=(10, 8, 18, 225), border=WHITE, notch=True):
    """Box with a 1px border and notched corners (like the 5-BIT logo frame)."""
    r = pygame.Rect(rect)
    box = pygame.Surface(r.size, pygame.SRCALPHA)
    box.fill(fill)
    surf.blit(box, r.topleft)
    pygame.draw.rect(surf, border, r, 1)
    if notch:
        for (x, y) in (r.topleft, (r.right - 1, r.top), (r.left, r.bottom - 1), (r.right - 1, r.bottom - 1)):
            dx = 1 if x == r.left else -1
            dy = 1 if y == r.top else -1
            surf.set_at((x, y), (0, 0, 0))
            surf.set_at((x + dx * 2, y + dy * 2), border)
            surf.set_at((x + dx * 3, y + dy * 2), border)
            surf.set_at((x + dx * 2, y + dy * 3), border)


def hearts(surf, hp, max_hp, x=8, y=8):
    full, empty = art.sprite("heart"), art.sprite("heart_empty")
    for i in range(max_hp):
        pos = (x + i * 9, y)
        if hp >= i + 1:
            surf.blit(full, pos)
        else:
            surf.blit(empty, pos)
            if hp >= i + 0.5:                      # half a heart left
                surf.blit(full, pos, (0, 0, full.get_width() // 2, full.get_height()))


def score(surf, value, x=W - 8, y=8):
    font.draw(surf, f"SCORE {value:06d}", x, y, CREAM, 1, OUTLINE, align="right")


def chain(surf, mult, frac, x=W - 8, y=18):
    col = (244, 224, 150) if mult < 5 else (255, 150, 110)
    font.draw(surf, f"CHAIN x{mult}", x, y, col, 1, OUTLINE, align="right")
    bar(surf, x - 44, y + 10, 44, 2, frac, col, border=OUTLINE)


def bar(surf, x, y, w, h, frac, col, back=(30, 22, 44), border=CREAM):
    pygame.draw.rect(surf, OUTLINE, (x - 1, y - 1, w + 2, h + 2))
    pygame.draw.rect(surf, back, (x, y, w, h))
    pygame.draw.rect(surf, col, (x, y, int(w * max(0.0, min(1.0, frac))), h))
    pygame.draw.rect(surf, border, (x - 1, y - 1, w + 2, h + 2), 1)


def objective(surf, text, x=8, y=27, color=GOLD):
    font.draw(surf, text, x, y, color, 1, OUTLINE)


def message_box(surf, lines, title=None, top=False, alpha=1.0):
    """A small see-through note, only as wide as its text, so the play area stays visible."""
    rows = ([(title, GOLD)] if title else []) + [(ln, WHITE) for ln in lines]
    w = max(font.text_width(t) for t, _ in rows) + 14
    h = 8 + len(rows) * 11
    r = pygame.Rect(W // 2 - w // 2, 34 if top else H - h - 6, w, h)
    box = pygame.Surface(r.size, pygame.SRCALPHA)
    box.fill((10, 8, 18, int(150 * alpha)))
    pygame.draw.rect(box, (200, 190, 230, int(110 * alpha)), box.get_rect(), 1)
    surf.blit(box, r.topleft)
    y = r.y + 5
    for text, col in rows:
        img = font.render(text, col, 1, OUTLINE)
        img.set_alpha(int(255 * alpha))
        surf.blit(img, (W // 2 - img.get_width() // 2, y))
        y += 11


def big_banner(surf, text, sub=None, y=100, color=CREAM, t=1.0):
    s = font.render(text, color, 3, (92, 72, 136), 1)
    surf.blit(s, (W // 2 - s.get_width() // 2, y))
    if sub:
        font.draw(surf, sub, W // 2, y + 30, WHITE, 1, OUTLINE, align="center")


def prompt(surf, x, y, key="E", t=0.0):
    bob = 1 if int(t * 3) % 2 else 0
    w = 11
    pygame.draw.rect(surf, OUTLINE, (x - w // 2 - 1, y - 1 + bob, w + 2, 11))
    pygame.draw.rect(surf, CREAM, (x - w // 2, y + bob, w, 9))
    font.draw(surf, key, x - 2, y + 1 + bob, OUTLINE, 1)
