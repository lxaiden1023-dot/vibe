"""The Demon King for the boss duel, from a pixel-art sprite (assets/boss/demon_king.png).

The picture is one front-facing frame; the poses are made from it by squashing,
stretching and shaking it, with glowing eyes, spell orbs and a fire glow drawn on
top.  The canvas is padded so the king's body sits at its horizontal centre (CX),
which is the point the stage puts at the king's position.  The sprite looks to
its left; `flip` mirrors it around CX so it can face the knight.
"""
import math
import os

import pygame

from .settings import RED, CREAM

PATH = os.path.join(os.path.dirname(__file__), "assets", "boss", "demon_king.png")

BW, BH = 134, 124          # the picture
BODY_X = 46                # x of the body's centre line in the picture
PAD_TOP = 14               # room to stretch upwards
OFF_X = (BW - BODY_X) - BODY_X
W, H = 2 * (BW - BODY_X), BH + PAD_TOP
CX = W // 2
HEAD_Y = PAD_TOP + 42      # top of the skull

# spirit-fire blues (orbs, breath)
CY1 = (214, 250, 255)
CY2 = (128, 222, 250)
CY3 = (56, 164, 222)
CY4 = (26, 82, 134)

# landmarks in picture pixels
_EYES = ((41, 51), (45, 50))
_MOUTH = (40, 57)
_HANDS = ((9, 66), (91, 82))        # the golden skull weights on the chains

POSES = ("idle", "cast", "crouch", "slam", "tired", "roar", "breath")
# pose -> (x stretch, y stretch)
_SHAPE = {"idle": (1.0, 1.0), "cast": (1.0, 1.03), "crouch": (1.04, 0.9), "slam": (0.96, 1.08),
          "tired": (1.06, 0.84), "roar": (1.05, 1.05), "breath": (1.0, 0.98)}

_base = None
_cache = {}


def _picture():
    global _base
    if _base is None:
        img = pygame.image.load(PATH)
        _base = img.convert_alpha() if pygame.display.get_surface() else img
    return _base


def _bob(pose, k):
    if pose in ("tired", "slam"):
        return 0
    return round(1.5 + 1.5 * math.sin(k / 8 * math.tau))


def _jitter(pose, k):
    return (1 if k % 2 else -1) if pose == "roar" else 0


def _point(pose, px, py, k=0, flip=False):
    """Picture pixel -> canvas pixel for a pose."""
    sx, sy = _SHAPE[pose]
    x = CX + (px + OFF_X - CX) * sx + _jitter(pose, k)
    y = H - (BH - py) * sy - _bob(pose, k)
    if flip:
        x = 2 * CX - x
    return x, y


def frame(pose="idle", t=0.0, eye=RED, flip=False):
    """pose: idle | cast | crouch | slam | tired | roar | breath.  8 animation steps."""
    k = int(t * 8) % 8
    key = (pose, k, eye, flip)
    s = _cache.get(key)
    if s is None:
        s = _draw(pose, k, eye)
        if flip:
            s = pygame.transform.flip(s, True, False)
        _cache[key] = s
    return s


def hand_points(pose, flip=False):
    return tuple(_point(pose, x, y, flip=flip) for x, y in _HANDS)


def mouth_point(pose, flip=False):
    return _point(pose, *_MOUTH, flip=flip)


def eye_points(pose, t=0.0, flip=False):
    k = int(t * 8) % 8
    return tuple(_point(pose, x, y, k, flip) for x, y in _EYES)


def _draw(pose, k, eye):
    pic = _picture()
    sx, sy = _SHAPE[pose]
    w, h = round(BW * sx), round(BH * sy)
    img = pygame.transform.scale(pic, (w, h)) if (w, h) != (BW, BH) else pic.copy()
    if pose == "tired":
        img.fill((150, 150, 175), special_flags=pygame.BLEND_RGB_MULT)
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    x0, _ = _point(pose, 0, 0, k)
    s.blit(img, (round(x0), H - h - _bob(pose, k)))
    # burning eyes
    for i, (ex, ey) in enumerate(_EYES):
        x, y = (round(v) for v in _point(pose, ex, ey, k))
        if pose == "tired":
            s.fill(eye, (x - 1, y + 1, 2, 1))
        else:
            s.fill(eye, (x - 1, y - 1, 2 if i == 0 else 1, 2))
            s.set_at((x - 1, y - 1), (255, 236, 220) if eye == RED else CREAM)
    if pose == "cast":
        for hx, hy in _HANDS:
            x, y = (round(v) for v in _point(pose, hx, hy, k))
            r = 4 + (k % 2)
            pygame.draw.circle(s, CY4, (x, y - 6), r + 1)
            pygame.draw.circle(s, CY2, (x, y - 6), r)
            pygame.draw.circle(s, CY1, (x, y - 6), max(1, r - 2))
    if pose == "breath":
        x, y = (round(v) for v in _point(pose, *_MOUTH, k))
        pygame.draw.circle(s, CY3, (x, y), 4)
        pygame.draw.circle(s, CY1, (x, y), 2)
    return s
