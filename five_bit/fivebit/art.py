"""All character / item sprites.

Sprites are authored as character maps (see settings.PAL) or drawn with
pixel-level primitives, then cached.  The hero is the white skull knight
from the title art; the exact same frames are used in every stage.
"""
import math
import pygame

from .settings import PAL, OUTLINE, WHITE, LGREY, GREY, CREAM, GOLD, RED, DRED, \
    PURPLE, DPURPLE, DEEP, MPURPLE, LAVENDER, LILAC, ORANGE, YELLOW, BLACK

_flip_cache = {}


def build(rows, pal=PAL, alpha=255):
    w = max(len(r) for r in rows)
    surf = pygame.Surface((w, len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            col = pal.get(ch)
            if col is not None:
                surf.set_at((x, y), (*col, alpha))
    return surf


def stamp(dst, rows, ox, oy, pal=PAL):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            col = pal.get(ch)
            if col is not None:
                dst.set_at((ox + x, oy + y), col)


def flipped(surf):
    key = id(surf)
    f = _flip_cache.get(key)
    if f is None:
        f = pygame.transform.flip(surf, True, False)
        _flip_cache[key] = (f, surf)  # keep a ref so id() stays unique
        return f
    return f[0]


def tinted(surf, color):
    """Solid silhouette of a sprite (used for hit flashes)."""
    mask = pygame.mask.from_surface(surf)
    out = mask.to_surface(setcolor=(*color, 255), unsetcolor=(0, 0, 0, 0))
    return out


# ---------------------------------------------------------------------------
# Hero: the skull knight
# ---------------------------------------------------------------------------
HEAD = [
    "..KKKKKKK..",
    ".KWWWWWWWK.",
    "KWWWWWWWWWK",
    "KWWWKKWKKWK",
    "KWWWKKWKKWK",
    "KwWWWWWWWWK",
    ".KwWgWgWgK.",
    "..KKKKKKK..",
]
BODY = [
    "..KwWwK..",
    ".KWWgWWK.",
    "KwWgWgWwK",
    ".KWWgWWK.",
    ".KgKKKgK.",
]
LEGS = {
    "idle": [".KWK.KWK.", ".KWK.KWK.", ".KWWKKWWK", ".KKKK.KKKK"],
    "run1": ["KWK...KWK.", "KWK....KWK", "KWWK...KWWK", "KKKK...KKKK"],
    "run2": ["..KWKWK..", "..KWKWK..", "..KWWWWK.", "..KKKKKK."],
    "run3": [".KWK..KWK", "KWK...KWK", "KWWK..KWWK", "KKKK..KKKK"],
    "jump": [".KWK.KWK.", ".KWWKKWWK", ".KKKK.KKKK", "........."],
    "fall": [".KWK..KWK", ".KWK..KWK", ".KWK..KWK", ".KKK..KKK"],
    "climb1": [".KWK.KWK.", ".KWK.KWK.", ".KKK.KWK.", ".....KKK."],
    "climb2": [".KWK.KWK.", ".KWK.KWK.", ".KWK.KKK.", ".KKK....."],
}
KNIGHT_W, KNIGHT_H = 18, 18

_knight_cache = {}


def knight_frame(legs="idle", bob=0, blink=False):
    """Returns (surface, hand_xy) for a right-facing knight frame.

    The surface is KNIGHT_W x KNIGHT_H with feet on the bottom row and the
    body centred on x=9.
    """
    key = (legs, bob, blink)
    if key in _knight_cache:
        return _knight_cache[key]
    s = pygame.Surface((KNIGHT_W, KNIGHT_H), pygame.SRCALPHA)
    hx, top = 4, 1 + bob
    head = HEAD
    if blink:
        head = HEAD[:3] + ["KWWWWWWWWWK", "KWWWKKWKKWK"] + HEAD[5:]
    stamp(s, LEGS[legs], 4, 14 - 0)
    stamp(s, BODY, 5, 9 + bob)
    stamp(s, head, hx, top)
    hand = (13, 11 + bob)
    _knight_cache[key] = (s, hand)
    return _knight_cache[key]


# back view (boss duel): the same knight seen from behind
HEAD_BACK = [
    "..KKKKKKK..",
    ".KWWWWWWWK.",
    "KWWWWWWWWWK",
    "KWWWWWWWWWK",
    "KwWWWWWWWwK",
    "KwwWWWWWwwK",
    ".KwwwwwwwK.",
    "..KKKKKKK..",
]
BODY_BACK = [
    "..KwWwK..",
    ".KWWWWWK.",
    "KwWWgWWwK",
    ".KWWgWWK.",
    ".KgKKKgK.",
]
LEGS_BACK = {
    "idle": [".KWK.KWK.", ".KWK.KWK.", ".KWK.KWK.", ".KKK.KKK."],
    "walk1": [".KWK.KWK.", ".KWK.KWK.", ".KWK.KKK.", ".KKK....."],
    "walk2": [".KWK.KWK.", ".KWK.KWK.", ".KKK.KWK.", ".....KKK."],
    "jump": [".KWK.KWK.", "KWWK.KWWK", "KKKK.KKKK", "........."],
    "duck": ["KWWK.KWWK", "KKKK.KKKK"],
}


def knight_back_frame(pose="idle", blink=False):
    """Back view of the skull knight, 13x18; returns (surface, right_hand_xy)."""
    key = ("back", pose)
    if key in _knight_cache:
        return _knight_cache[key]
    s = pygame.Surface((13, 18), pygame.SRCALPHA)
    if pose == "duck":
        stamp(s, LEGS_BACK["duck"], 2, 16)
        stamp(s, BODY_BACK[:4], 2, 12)
        stamp(s, HEAD_BACK, 1, 5)
        hand = (11, 14)
    else:
        stamp(s, LEGS_BACK[pose], 2, 14)
        stamp(s, BODY_BACK, 2, 9)
        stamp(s, HEAD_BACK, 1, 1)
        hand = (11, 11)
    _knight_cache[key] = (s, hand)
    return _knight_cache[key]


SLIDE_MAP = [
    "....................",
    "..KKKKKKK...........",
    ".KWWWWWWWK..........",
    "KWWWWWWWWWK.........",
    "KWWWKKWKKWK.........",
    "KWWWKKWKKWK.........",
    "KwWWWWWWWWKKKK......",
    ".KwWgWgWgKwWWWKKKKK.",
    "..KKKKKKKWgWgWWWWWWK",
    "......KwWWWWWKKKWWWK",
    "......KKKKKKK..KKKKK",
]


def knight_slide():
    key = ("slide",)
    if key not in _knight_cache:
        s = build(SLIDE_MAP)
        _knight_cache[key] = (s, (12, 7))
    return _knight_cache[key]


def draw_pixel_line(surf, color, x0, y0, x1, y1):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= x0 < surf.get_width() and 0 <= y0 < surf.get_height():
            surf.set_at((x0, y0), color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def draw_sword(surf, hx, hy, angle_deg, facing=1, length=11, glow=False):
    """Draw the knight's sword from the hand (in surface coordinates).

    angle 0 = pointing forward, -90 = straight up.
    """
    a = math.radians(angle_deg)
    dx, dy = math.cos(a) * facing, math.sin(a)
    # pommel / grip
    draw_pixel_line(surf, GOLD, hx - dx * 3, hy - dy * 3, hx, hy)
    # guard (perpendicular)
    px, py = -dy, dx
    draw_pixel_line(surf, GOLD, hx + px * 2.4, hy + py * 2.4, hx - px * 2.4, hy - py * 2.4)
    # blade: bright edge + shaded edge
    ex, ey = hx + dx * length, hy + dy * length
    draw_pixel_line(surf, LGREY, hx + dx + px * 0.8, hy + dy + py * 0.8, ex + px * 0.8, ey + py * 0.8)
    draw_pixel_line(surf, CREAM if glow else WHITE, hx + dx, hy + dy, ex, ey)
    tip = (int(round(ex + dx)), int(round(ey + dy)))
    if 0 <= tip[0] < surf.get_width() and 0 <= tip[1] < surf.get_height():
        surf.set_at(tip, WHITE)


def draw_slash(surf, cx, cy, facing, a0, a1, r_out, r_in, color=CREAM, edge=WHITE):
    """A crescent-shaped sword trail between two angles (degrees)."""
    if abs(a1 - a0) < 1:
        return
    steps = max(4, int(abs(a1 - a0) / 10))
    outer, inner = [], []
    for i in range(steps + 1):
        t = i / steps
        a = math.radians(a0 + (a1 - a0) * t)
        # taper the inner radius at both ends so it looks like a crescent
        taper = math.sin(t * math.pi)
        ri = r_out - (r_out - r_in) * taper
        outer.append((cx + math.cos(a) * r_out * facing, cy + math.sin(a) * r_out))
        inner.append((cx + math.cos(a) * ri * facing, cy + math.sin(a) * ri))
    pts = outer + inner[::-1]
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.lines(surf, edge, False, outer, 1)


# ---------------------------------------------------------------------------
# Enemies
# ---------------------------------------------------------------------------
GHOUL_TOP = [
    "....KKKKK.....",
    "...KPPPPPK....",
    "..KPLPPPPPK...",
    "..KPPPKoPKoK..",
    "..KPPPPPPPPK..",
    "...KpPPPpPK...",
    "..KKKKKKKKKK..",
    ".KpPPLPLPPpK..",
    "KpPPPLPLPPPpK.",
    "KPKPPPPPPPKPK.",
    "KPKpPPPPPpKPK.",
    ".K.KpPPPpK.K..",
    "...KKKKKKK....",
]
GHOUL_LEGS = [
    ["...KpK.KpK....", "...KPK.KPK....", "..KPPK.KPPK...", "..KKKK.KKKK..."],
    ["..KpK...KpK...", ".KPK.....KPK..", "KPPK.....KPPK.", "KKKK.....KKKK."],
]
SLIME = [
    [
        "................",
        "......KKKK......",
        "....KKLLLLKK....",
        "...KLlLLLLLLK...",
        "..KLlLLLLLLLLK..",
        "..KLLLKWLLKWLK..",
        ".KLLLLKKLLKKLLK.",
        ".KLLLLLLLLLLLLK.",
        ".KMLLLLLLLLLLMK.",
        "KMMMLLLLLLLLMMMK",
        "KPMMMMMMMMMMMMPK",
        ".KKKKKKKKKKKKKK.",
    ],
    [
        "................",
        "................",
        "................",
        ".....KKKKKK.....",
        "...KKLLLLLLKK...",
        "..KLlLLLLLLLLK..",
        ".KLlLLKWLLKWLLK.",
        "KLLLLLKKLLKKLLLK",
        "KMLLLLLLLLLLLLMK",
        "KMMMLLLLLLLLMMMK",
        "KPMMMMMMMMMMMMPK",
        "KKKKKKKKKKKKKKKK",
    ],
]
BAT = [
    [
        "KK..........KK",
        "KPK........KPK",
        "KPPK.K..K.KPPK",
        "KPPPKPKKPKPPPK",
        ".KPPPPPPPPPPK.",
        "..KKPoPPoPKK..",
        "....KPPPPK....",
        ".....KWWK.....",
        "......KK......",
    ],
    [
        "..............",
        "....K....K....",
        "....KPKKPK....",
        "..KKPoPPoPKK..",
        ".KPPPPPPPPPPK.",
        "KPPPKPPPPKPPPK",
        "KPPK.KWWK.KPPK",
        "KPK...KK...KPK",
        "KK..........KK",
    ],
]
CULTIST = [
    ".....KKKK.....",
    "....KpPPpK....",
    "...KpPPPPpK...",
    "...KpKKKKKK...",
    "...KpKKoKoK...",
    "...KpKKKKKK...",
    "....KpPPpK....",
    "...KpPLLPpK...",
    "..KpPPLLPPpKK.",
    "..KpPPLLPPKCCK",
    "..KpPPLLPPpKK.",
    ".KpPPPLLPPPpK.",
    ".KpPPPLLPPPpK.",
    "KpPPPPLLPPPPpK",
    "KpPPPPLLPPPPpK",
    "KKKKKKKKKKKKKK",
]
GHOST = [
    [
        "....KKKKK.....",
        "...KllllllK...",
        "..KlWWWWWWlK..",
        ".KlWWWWWWWWlK.",
        ".KlWKKWWKKWlK.",
        ".KlWKKWWKKWlK.",
        ".KlWWWWWWWWlK.",
        ".KlWWWKKWWWlK.",
        ".KlWWWKKWWWlK.",
        ".KlWWWWWWWWlK.",
        ".KllWWWWWWllK.",
        ".KlllWWWWlllK.",
        ".KlKlllllKlK..",
        ".KK.KlKlK.KK..",
        "....KK.KK.....",
    ],
    [
        "....KKKKK.....",
        "...KllllllK...",
        "..KlWWWWWWlK..",
        ".KlWWWWWWWWlK.",
        ".KlWKKWWKKWlK.",
        ".KlWKKWWKKWlK.",
        ".KlWWWWWWWWlK.",
        ".KlWWWKKWWWlK.",
        ".KlWWWKKWWWlK.",
        ".KlWWWWWWWWlK.",
        ".KllWWWWWWllK.",
        ".KlllWWWWlllK.",
        "..KlKlllllKlK.",
        "..KK.KlKlK.KK.",
        ".....KK.KK....",
    ],
]

_cache = {}


def sprite(name):
    """Named sprite lookup with caching.  Returns a Surface or list of them."""
    if name in _cache:
        return _cache[name]
    if name == "ghoul":
        val = [build(GHOUL_TOP + legs) for legs in GHOUL_LEGS]
    elif name == "slime":
        val = [build(f) for f in SLIME]
    elif name == "bat":
        val = [build(f) for f in BAT]
    elif name == "cultist":
        val = [build(CULTIST)]
    elif name == "ghost":
        val = [build(f, alpha=215) for f in GHOST]
    elif name in ICONS:
        val = build(ICONS[name])
    else:
        raise KeyError(name)
    _cache[name] = val
    return val


# ---------------------------------------------------------------------------
# Icons and props
# ---------------------------------------------------------------------------
ICONS = {
    "heart": [
        ".KK.KK.",
        "KRRKRrK",
        "KRWRRRK",
        "KRRRRRK",
        ".KRRRK.",
        "..KRK..",
        "...K...",
    ],
    "heart_empty": [
        ".KK.KK.",
        "KppKppK",
        "KpppppK",
        "KpppppK",
        ".KpppK.",
        "..KpK..",
        "...K...",
    ],
    "key": [
        ".KKK.......",
        "KYoYK......",
        "KoKoKKKKKKK",
        "KYoYKYYYYYK",
        ".KKK.KYKYK.",
        "......K.K..",
    ],
    "gkey": [
        ".KKKK........",
        "KCWWCK.......",
        "KWKKWKKKKKKKK",
        "KWKKWKCCCCCCK",
        "KCWWCKKCKCKCK",
        ".KKKK..K.K.K.",
    ],
    "soul": [
        "..KK..",
        ".KlLK.",
        "KlWWLK",
        "KLWWLK",
        ".KLLK.",
        "..KK..",
    ],
    "skull": [
        ".KKKKK.",
        "KWWWWWK",
        "KWKWKWK",
        "KWWWWWK",
        ".KWgWK.",
        "..KKK..",
    ],
    "chest": [
        ".KKKKKKKKKKKK.",
        "KBBBBBBBBBBBBK",
        "KBbbbbbbbbbbBK",
        "KKKKKKYYKKKKKK",
        "KBBBBKYoKBBBBK",
        "KBbbbbKKbbbbBK",
        "KBbbbbbbbbbbBK",
        "KBBBBBBBBBBBBK",
        "KKKKKKKKKKKKKK",
    ],
    "chest_open": [
        ".KKKKKKKKKKKK.",
        "KbbbbbbbbbbbbK",
        "KKKKKKKKKKKKKK",
        "KXXXXXXXXXXXXK",
        "KBBBBKYYKBBBBK",
        "KBbbbbKKbbbbBK",
        "KBbbbbbbbbbbBK",
        "KBBBBBBBBBBBBK",
        "KKKKKKKKKKKKKK",
    ],
    "lever_off": [
        "..KK......",
        ".KCCK.....",
        ".KCCK.....",
        "..KgK.....",
        "...KgK....",
        "....KgK...",
        "..KKKKKKK.",
        ".KpPPPPPpK",
        ".KKKKKKKKK",
    ],
    "lever_on": [
        "......KK..",
        ".....KooK.",
        ".....KooK.",
        ".....KgK..",
        "....KgK...",
        "...KgK....",
        "..KKKKKKK.",
        ".KpPPPPPpK",
        ".KKKKKKKKK",
    ],
    "sign": [
        "KKKKKKKKKKKK",
        "KBBBBBBBBBBK",
        "KBCCCCCCCCBK",
        "KBBBBBBBBBBK",
        "KBCCCCCCBBBK",
        "KBBBBBBBBBBK",
        "KKKKKKKKKKKK",
        ".....KbK....",
        ".....KbK....",
        ".....KbK....",
    ],
    "flag_down": [
        "KK......",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgKKK...",
        "KgKpPK..",
        "KgKpPPK.",
        "KgKKKKK.",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KKKKK...",
    ],
    "flag_up": [
        "KKKKKKKK",
        "KgKCCCCK",
        "KgKCoCCCK",
        "KgKCCCCCK",
        "KgKCCCK.",
        "KgKKKK..",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KgK.....",
        "KKKKK...",
    ],
}


def door_surface(kind, opened=False, w=16, h=32):
    """Prison doors.  kind: 'cell' (bars + padlock) or 'exit' (great door)."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    if kind == "exit":
        s.fill(OUTLINE)
        pygame.draw.rect(s, (70, 52, 60), (1, 1, w - 2, h - 1))
        for y in range(4, h, 6):
            pygame.draw.line(s, (52, 38, 46), (1, y), (w - 2, y))
        pygame.draw.rect(s, GREY, (1, 6, w - 2, 2))
        pygame.draw.rect(s, GREY, (1, h - 9, w - 2, 2))
        if opened:
            s.fill((0, 0, 0, 0))
            pygame.draw.rect(s, OUTLINE, (0, 0, w, h))
            pygame.draw.rect(s, (36, 30, 26), (1, 1, w - 2, h - 1))
            pygame.draw.rect(s, (255, 228, 160), (4, 4, w - 8, h - 4))
            pygame.draw.rect(s, (255, 246, 214), (6, 8, w - 12, h - 8))
        else:
            pygame.draw.rect(s, GOLD, (w // 2 - 3, h // 2 - 3, 6, 7))
            pygame.draw.rect(s, OUTLINE, (w // 2 - 1, h // 2 - 1, 2, 3))
    else:
        if opened:
            pygame.draw.rect(s, (60, 56, 72), (0, 0, 3, h))
            return s
        pygame.draw.rect(s, (60, 56, 72), (0, 0, w, 3))
        pygame.draw.rect(s, (60, 56, 72), (0, h - 3, w, 3))
        for x in range(1, w, 4):
            pygame.draw.rect(s, OUTLINE, (x - 1, 0, 3, h))
            pygame.draw.rect(s, GREY, (x, 0, 1, h))
        pygame.draw.rect(s, OUTLINE, (w // 2 - 4, h // 2 - 3, 8, 8))
        pygame.draw.rect(s, (182, 120, 70), (w // 2 - 3, h // 2 - 2, 6, 6))
        s.set_at((w // 2 - 1, h // 2), OUTLINE)
        s.set_at((w // 2 - 1, h // 2 + 1), OUTLINE)
    return s


def gate_surface(h_tiles=3):
    h = h_tiles * 16
    s = pygame.Surface((16, h), pygame.SRCALPHA)
    for x in (2, 7, 12):
        pygame.draw.rect(s, OUTLINE, (x - 1, 0, 4, h))
        pygame.draw.rect(s, GREY, (x, 0, 2, h))
        pygame.draw.rect(s, LGREY, (x, 0, 1, h))
    for y in range(6, h, 14):
        pygame.draw.rect(s, OUTLINE, (0, y - 1, 16, 4))
        pygame.draw.rect(s, GREY, (0, y, 16, 2))
    for x in (2, 7, 12):
        pygame.draw.polygon(s, LGREY, [(x - 1, h - 1), (x + 2, h - 1), (x + 0.5, h + 3)])
    return s


def torch_frames():
    if "torch" in _cache:
        return _cache["torch"]
    frames = []
    for i in range(4):
        s = pygame.Surface((8, 16), pygame.SRCALPHA)
        pygame.draw.rect(s, OUTLINE, (2, 8, 4, 8))
        pygame.draw.rect(s, (96, 70, 64), (3, 8, 2, 7))
        fh = [6, 7, 5, 7][i]
        sway = [0, 1, 0, -1][i]
        pygame.draw.polygon(s, ORANGE, [(1, 8), (7, 8), (4 + sway, 8 - fh)])
        pygame.draw.polygon(s, YELLOW, [(2, 8), (6, 8), (4 + sway, 9 - fh + 2)])
        pygame.draw.rect(s, CREAM, (3, 6, 2, 2))
        frames.append(s)
    _cache["torch"] = frames
    return frames


def candle_frames():
    if "candle" in _cache:
        return _cache["candle"]
    frames = []
    for i in range(3):
        s = pygame.Surface((5, 10), pygame.SRCALPHA)
        pygame.draw.rect(s, CREAM, (1, 4, 3, 6))
        pygame.draw.rect(s, LILAC, (3, 4, 1, 6))
        h = [3, 4, 3][i]
        pygame.draw.rect(s, ORANGE, (1 + (i == 2), 4 - h, 2, h))
        s.set_at((2, 4 - h + 1), YELLOW)
        frames.append(s)
    _cache["candle"] = frames
    return frames


def portal_frame(t, r=14):
    s = pygame.Surface((r * 2 + 4, r * 2 + 8), pygame.SRCALPHA)
    cx, cy = r + 2, r + 4
    for i in range(5, 0, -1):
        rr = int(r * i / 5 + math.sin(t * 4 + i) * 1.2)
        col = [DEEP, PURPLE, MPURPLE, LAVENDER, CREAM][5 - i]
        pygame.draw.ellipse(s, col, (cx - rr * 0.7, cy - rr, rr * 1.4, rr * 2))
    for k in range(6):
        a = t * 3 + k * math.pi / 3
        x = cx + math.cos(a) * r * 0.55
        y = cy + math.sin(a) * r * 0.9
        s.set_at((int(x), int(y)), WHITE)
    return s


# ---------------------------------------------------------------------------
# The Demon King (drawn with pixel primitives, 56x60)
# ---------------------------------------------------------------------------
BOSS_W, BOSS_H = 56, 68


def demon_king_frame(pose="idle", t=0.0, eye=None):
    """pose: idle | cast | crouch | tired | slam | roar"""
    key = ("boss", pose, int(t * 6) % 4, eye)
    if key in _cache:
        return _cache[key]
    s = pygame.Surface((BOSS_W, BOSS_H), pygame.SRCALPHA)
    k = int(t * 6) % 4
    sway = [0, 1, 0, -1][k]
    eye = eye or RED
    cx = BOSS_W // 2
    dy = 8  # top margin so the horns are never clipped
    if pose == "crouch":
        dy += 6
    elif pose == "tired":
        dy += 10
    elif pose == "slam":
        dy -= 2

    # cape (behind)
    cape = [(cx - 10, 22 + dy), (cx + 10, 22 + dy), (cx + 22 + sway, BOSS_H - 1), (cx - 22 + sway, BOSS_H - 1)]
    pygame.draw.polygon(s, OUTLINE, [(x, y) for x, y in cape])
    inner = [(cx - 9, 23 + dy), (cx + 9, 23 + dy), (cx + 20 + sway, BOSS_H - 2), (cx - 20 + sway, BOSS_H - 2)]
    pygame.draw.polygon(s, DRED, inner)
    pygame.draw.polygon(s, (82, 16, 38), [(cx - 9, 23 + dy), (cx - 2, 23 + dy), (cx - 8 + sway, BOSS_H - 2), (cx - 20 + sway, BOSS_H - 2)])
    for i in range(-18, 20, 6):  # ragged hem
        s.set_at((cx + i + sway, BOSS_H - 1), (0, 0, 0, 0))
        s.set_at((cx + i + sway + 1, BOSS_H - 1), (0, 0, 0, 0))

    # legs / robe
    ly = 36 + dy // 2 + 4
    pygame.draw.rect(s, OUTLINE, (cx - 9, ly, 18, BOSS_H - ly))
    pygame.draw.rect(s, DEEP, (cx - 8, ly, 16, BOSS_H - ly - 1))
    pygame.draw.rect(s, PURPLE, (cx - 1, ly, 2, BOSS_H - ly - 1))
    pygame.draw.rect(s, OUTLINE, (cx - 10, BOSS_H - 4, 9, 4))
    pygame.draw.rect(s, OUTLINE, (cx + 1, BOSS_H - 4, 9, 4))
    pygame.draw.rect(s, GREY, (cx - 9, BOSS_H - 3, 7, 1))
    pygame.draw.rect(s, GREY, (cx + 2, BOSS_H - 3, 7, 1))

    # torso armour
    tor = pygame.Rect(cx - 11, 21 + dy, 22, 21)
    pygame.draw.rect(s, OUTLINE, tor.inflate(2, 2))
    pygame.draw.rect(s, DPURPLE, tor)
    pygame.draw.rect(s, PURPLE, (tor.x + 2, tor.y + 2, tor.w - 4, 7))
    pygame.draw.rect(s, MPURPLE, (tor.x + 3, tor.y + 3, tor.w - 6, 2))
    pygame.draw.polygon(s, RED, [(cx, tor.y + 11), (cx + 3, tor.y + 14), (cx, tor.y + 17), (cx - 3, tor.y + 14)])
    s.set_at((cx, tor.y + 13), (255, 180, 180))
    pygame.draw.rect(s, GOLD, (tor.x, tor.bottom - 4, tor.w, 2))

    # pauldrons with spikes
    for side in (-1, 1):
        px = cx + side * 13
        pygame.draw.ellipse(s, OUTLINE, (px - 7, 18 + dy, 14, 11))
        pygame.draw.ellipse(s, PURPLE, (px - 6, 19 + dy, 12, 9))
        pygame.draw.ellipse(s, MPURPLE, (px - 4, 20 + dy, 7, 3))
        pygame.draw.polygon(s, OUTLINE, [(px - 2, 20 + dy), (px + 2, 20 + dy), (px + side * 4, 12 + dy)])
        pygame.draw.polygon(s, LGREY, [(px - 1, 19 + dy), (px + 1, 19 + dy), (px + side * 3, 14 + dy)])

    # arms
    def arm(side, raised):
        sx = cx + side * 15
        if raised:
            pts = [(sx, 26 + dy), (sx + side * 6, 12 + dy), (sx + side * 8, 4 + dy)]
        elif pose == "crouch":
            pts = [(sx, 26 + dy), (sx + side * 7, 32 + dy), (sx + side * 12, 30 + dy)]
        elif pose == "slam":
            pts = [(sx, 26 + dy), (sx + side * 5, 10 + dy), (sx + side * 2, 2 + dy)]
        else:
            pts = [(sx, 26 + dy), (sx + side * 3, 34 + dy), (sx + side * 2, 40 + dy)]
        pygame.draw.lines(s, OUTLINE, False, pts, 5)
        pygame.draw.lines(s, DPURPLE, False, pts, 3)
        hx, hy = pts[-1]
        pygame.draw.circle(s, OUTLINE, (hx, hy), 3)
        pygame.draw.circle(s, LGREY, (hx, hy), 2)
        return hx, hy

    arm(-1, pose == "roar")
    hand = arm(1, pose in ("cast", "roar"))

    # head
    hy = 6 + dy
    pygame.draw.rect(s, OUTLINE, (cx - 7, hy - 1, 14, 15))
    pygame.draw.rect(s, BLACK, (cx - 6, hy, 12, 13))
    pygame.draw.rect(s, DEEP, (cx - 6, hy, 12, 3))
    # eyes
    ey = hy + 6
    if pose == "tired":
        pygame.draw.line(s, eye, (cx - 5, ey + 1), (cx - 2, ey + 1))
        pygame.draw.line(s, eye, (cx + 2, ey + 1), (cx + 5, ey + 1))
    else:
        pygame.draw.rect(s, eye, (cx - 5, ey, 3, 2))
        pygame.draw.rect(s, eye, (cx + 2, ey, 3, 2))
        s.set_at((cx - 4, ey), (255, 220, 200))
        s.set_at((cx + 3, ey), (255, 220, 200))
    if pose == "roar":
        pygame.draw.rect(s, RED, (cx - 3, ey + 4, 6, 3))
    else:
        pygame.draw.line(s, (60, 40, 70), (cx - 2, ey + 5), (cx + 2, ey + 5))
    # horns
    for side in (-1, 1):
        base = (cx + side * 6, hy + 1)
        pts = [base, (cx + side * 13, hy - 2), (cx + side * 16, hy - 10), (cx + side * 12, hy - 4), (cx + side * 5, hy + 3)]
        pygame.draw.polygon(s, OUTLINE, pts)
        pts2 = [(cx + side * 7, hy + 1), (cx + side * 13, hy - 3), (cx + side * 15, hy - 8), (cx + side * 12, hy - 5), (cx + side * 6, hy + 2)]
        pygame.draw.polygon(s, CREAM, pts2)
    # crown
    pygame.draw.rect(s, OUTLINE, (cx - 7, hy - 4, 14, 5))
    pygame.draw.rect(s, GOLD, (cx - 6, hy - 3, 12, 3))
    for i in (-5, -1, 3):
        pygame.draw.polygon(s, OUTLINE, [(cx + i - 1, hy - 3), (cx + i + 3, hy - 3), (cx + i + 1, hy - 8)])
        pygame.draw.polygon(s, GOLD, [(cx + i, hy - 3), (cx + i + 2, hy - 3), (cx + i + 1, hy - 6)])
    s.set_at((cx, hy - 2), RED)

    # magic in the raised hand
    if pose == "cast":
        r = 4 + (k % 2)
        pygame.draw.circle(s, MPURPLE, hand, r + 1)
        pygame.draw.circle(s, LAVENDER, hand, r)
        pygame.draw.circle(s, CREAM, hand, r - 2)
    _cache[key] = s
    return s
