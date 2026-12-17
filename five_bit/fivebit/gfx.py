"""Tile rendering and parallax backgrounds for every location."""
import math
import random
import pygame

from .settings import (W, H, TILE, NIGHT, DEEP, LILAC, CREAM, WHITE, GOLD, GREY, LGREY,
                       OUTLINE, ORANGE, YELLOW)
from .core import SOLID, ONEWAY, SPIKE, LADDER

# ---------------------------------------------------------------------------
# Tile themes
# ---------------------------------------------------------------------------
THEMES = {
    "castle": dict(base=(44, 32, 70), face=(66, 50, 102), light=(92, 72, 136), mortar=(24, 17, 38),
                   top=(226, 206, 220), top2=(146, 126, 196), moss=None),
    "prison": dict(base=(48, 44, 62), face=(70, 64, 88), light=(98, 92, 118), mortar=(22, 18, 32),
                   top=(150, 144, 170), top2=(98, 92, 118), moss=(54, 88, 78)),
    "lava": dict(base=(44, 26, 38), face=(66, 38, 52), light=(96, 56, 66), mortar=(20, 10, 18),
                 top=(200, 120, 90), top2=(120, 60, 60), moss=None, crack=(232, 110, 44)),
    "boss": dict(base=(30, 22, 42), face=(46, 34, 62), light=(70, 54, 92), mortar=(12, 8, 20),
                 top=(242, 214, 138), top2=(122, 26, 50), moss=None),
}


def _brick_tile(th, rnd, cx, cy):
    s = pygame.Surface((TILE, TILE))
    s.fill(th["mortar"])
    off = 0 if cy % 2 == 0 else 4
    for row in range(2):
        y = row * 8
        shift = off if row == 0 else (off + 4) % 8
        for bx in range(-8, TILE, 8):
            x = bx + shift
            r = pygame.Rect(x + 1, y + 1, 7, 6).clip(s.get_rect())
            if r.w <= 0:
                continue
            col = th["face"] if rnd.random() > 0.25 else th["base"]
            s.fill(col, r)
            s.fill(th["light"], (r.x, r.y, r.w, 1))
    if th.get("crack") and rnd.random() < 0.18:
        x, y = rnd.randint(3, 12), rnd.randint(3, 12)
        for _ in range(5):
            s.set_at((x, y), th["crack"])
            x += rnd.choice((-1, 0, 1))
            y += 1
            if not (0 <= x < TILE and 0 <= y < TILE):
                break
    if th.get("moss") and rnd.random() < 0.15:
        for _ in range(6):
            s.set_at((rnd.randint(0, 15), rnd.randint(0, 15)), th["moss"])
    return s


def render_tilemap(tmap, theme_name, seed=7):
    """Pre-render all static tiles of a TileMap onto one surface."""
    th = THEMES[theme_name]
    rnd = random.Random(seed)
    surf = pygame.Surface((tmap.pw, tmap.ph), pygame.SRCALPHA)
    for cy in range(tmap.h):
        for cx in range(tmap.w):
            k = tmap.grid[cy][cx]
            x, y = cx * TILE, cy * TILE
            if k == SOLID:
                surf.blit(_brick_tile(th, rnd, cx, cy), (x, y))
                above = tmap.kind(cx, cy - 1) if cy > 0 else EMPTY_ABOVE
                if above != SOLID:
                    surf.fill(th["top"], (x, y, TILE, 1))
                    surf.fill(th["top2"], (x, y + 1, TILE, 2))
                    if theme_name == "castle":
                        for i in range(0, TILE, 4):
                            surf.set_at((x + i + (cx % 2) * 2, y + 1), th["top"])
                    if th.get("moss") and rnd.random() < 0.5:
                        for i in range(rnd.randint(2, 6)):
                            mx = x + rnd.randint(0, 15)
                            surf.fill(th["moss"], (mx, y, 1, rnd.randint(2, 4)))
                if tmap.kind(cx, cy + 1) not in (SOLID,) and cy + 1 < tmap.h:
                    surf.fill(th["mortar"], (x, y + TILE - 1, TILE, 1))
                if tmap.kind(cx - 1, cy) != SOLID and cx > 0:
                    surf.fill(th["light"], (x, y, 1, TILE))
                if tmap.kind(cx + 1, cy) != SOLID and cx + 1 < tmap.w:
                    surf.fill(th["mortar"], (x + TILE - 1, y, 1, TILE))
            elif k == ONEWAY:
                surf.fill(OUTLINE, (x, y, TILE, 6))
                surf.fill(th["face"] if theme_name != "prison" else (92, 66, 62), (x, y + 1, TILE, 4))
                surf.fill(th["top"], (x, y, TILE, 1))
                for i in range(0, TILE, 8):
                    surf.fill(OUTLINE, (x + i + 3, y + 1, 1, 4))
                surf.fill(OUTLINE, (x + 3, y + 6, 2, 3))
                surf.fill(OUTLINE, (x + 11, y + 6, 2, 3))
            elif k == SPIKE:
                base = y + TILE
                for i in range(4):
                    sx = x + i * 4
                    pygame.draw.polygon(surf, OUTLINE, [(sx - 1, base), (sx + 4, base), (sx + 1.5, base - 9)])
                    pygame.draw.polygon(surf, LGREY, [(sx, base - 1), (sx + 3, base - 1), (sx + 1.5, base - 8)])
                    surf.set_at((sx + 1, base - 7), WHITE)
                surf.fill((60, 30, 40), (x, base - 2, TILE, 2))
            elif k == LADDER:
                surf.fill(OUTLINE, (x + 2, y, 3, TILE))
                surf.fill(OUTLINE, (x + 11, y, 3, TILE))
                surf.fill((120, 86, 70), (x + 3, y, 1, TILE))
                surf.fill((120, 86, 70), (x + 12, y, 1, TILE))
                for ry in (3, 11):
                    surf.fill(OUTLINE, (x + 3, y + ry - 1, 10, 3))
                    surf.fill((150, 110, 84), (x + 4, y + ry, 8, 1))
    return surf


EMPTY_ABOVE = -1


def lava_frame(t, w, top=True):
    """An animated lava strip `w` pixels wide and one tile tall."""
    s = pygame.Surface((w, TILE), pygame.SRCALPHA)
    s.fill((150, 30, 30))
    for x in range(w):
        wave = int(2 + math.sin(x * 0.35 + t * 3) * 1.5 + math.sin(x * 0.13 - t * 2) * 1.2) if top else 0
        if top:
            s.fill((0, 0, 0, 0), (x, 0, 1, wave))
            s.fill(YELLOW, (x, wave, 1, 1))
            s.fill(ORANGE, (x, wave + 1, 1, 3))
        k = (x + int(t * 20)) % 23
        if k < 3:
            s.fill((210, 70, 40), (x, 8 + (k % 2) * 3, 1, 2))
    return s


# ---------------------------------------------------------------------------
# Background pieces
# ---------------------------------------------------------------------------
def starfield(w, h, n, seed, colors=(CREAM, LILAC, GREY)):
    rnd = random.Random(seed)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    stars = []
    for _ in range(n):
        x, y = rnd.randrange(w), rnd.randrange(h)
        c = rnd.choice(colors)
        big = rnd.random() < 0.12
        s.fill(c, (x, y, 2 if big else 1, 2 if big else 1))
        stars.append((x, y, c, rnd.random() * 6))
    return s, stars


def pixel_cloud(w, seed, col=(70, 56, 104), shade=(50, 40, 78)):
    """Puffy stepped cloud like the ones in the title art."""
    rnd = random.Random(seed)
    h = w // 2
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    r1 = int(h * 0.48)
    r2 = int(h * rnd.uniform(0.28, 0.36))
    r3 = int(h * rnd.uniform(0.32, 0.4))
    base = h - 3
    pygame.draw.circle(s, col, (int(w * 0.48), base - r1 + 4), r1)
    pygame.draw.circle(s, col, (int(w * 0.24), base - r2 + 3), r2)
    pygame.draw.circle(s, col, (int(w * 0.74), base - r3 + 3), r3)
    s.fill(col, (int(w * 0.1), base - 5, int(w * 0.82), 6))
    s.fill((0, 0, 0, 0), (0, base + 1, w, h))
    s.fill(shade, (int(w * 0.1), base - 1, int(w * 0.82), 2))
    return s


def mountains(w, h, seed, col, peaks=6, jag=True, base_y=None, light=None):
    rnd = random.Random(seed)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pts = [(0, h)]
    step = w / peaks
    for i in range(peaks + 1):
        x = i * step
        pts.append((x - step * 0.5, h - rnd.randint(h // 3, h - 4)))
        pts.append((x, h - rnd.randint(4, h // 3)))
    pts.append((w, h))
    # quantise to 2px steps to get the stair-step pixel look
    pts = [(int(px) // 2 * 2, int(py) // 2 * 2) for px, py in pts]
    pygame.draw.polygon(s, col, pts)
    if light:
        for i in range(1, len(pts) - 2, 2):
            px, py = pts[i]
            pygame.draw.polygon(s, light, [(px, py), (px + 6, py + 12), (px + 2, py + 14)])
    return s


def castle_tower(scale=1, col=(52, 40, 84), dark=(30, 22, 52), light=(74, 58, 112)):
    """The little castle tower from the title art (with flag)."""
    w, h = 64, 96
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    # lower keep
    s.fill(col, (4, 52, 56, 44))
    for x in range(4, 60, 8):
        s.fill(col, (x, 46, 5, 6))
    # upper tower
    s.fill(col, (14, 22, 36, 30))
    for x in range(14, 50, 7):
        s.fill(col, (x, 16, 4, 6))
    # bricks
    rnd = random.Random(3)
    for y in range(24, 96, 4):
        for x in range(6 if y > 52 else 16, 58 if y > 52 else 48, 8):
            if rnd.random() < 0.5:
                s.fill(dark, (x + (y // 4 % 2) * 4, y, 5, 1))
    # windows & door
    for x in (22, 30, 38):
        s.fill(OUTLINE, (x, 30, 4, 8))
    s.fill(OUTLINE, (24, 74, 16, 22))
    pygame.draw.circle(s, OUTLINE, (32, 74), 8)
    s.fill(light, (4, 52, 56, 1))
    # flag pole
    s.fill(GREY, (31, 0, 1, 16))
    pygame.draw.polygon(s, (90, 76, 130), [(32, 1), (42, 3), (38, 5), (44, 8), (32, 8)])
    return s


def brick_floor(w, h, seed=5):
    """Brick ground strip as seen in the title art."""
    rnd = random.Random(seed)
    s = pygame.Surface((w, h))
    s.fill((22, 16, 36))
    for y in range(3, h, 5):
        off = (y // 5 % 2) * 5
        for x in range(-10, w, 10):
            c = rnd.choice([(70, 52, 108), (60, 44, 96), (80, 62, 120)])
            s.fill(c, (x + off + 1, y + 1, 8, 3))
    s.fill((232, 214, 222), (0, 0, w, 1))
    s.fill((150, 130, 186), (0, 1, w, 2))
    return s


class Background:
    """Parallax background composed of layers per theme."""

    def __init__(self, theme, world_w=W):
        self.theme = theme
        self.t = 0.0
        self.layers = []  # (surface, factor_x, y, factor_y)
        self.stars = []
        self.sky_top, self.sky_bot = NIGHT, DEEP
        rnd = random.Random(hash(theme) & 0xffff)
        getattr(self, "_build_" + theme)(rnd)
        self.sky = self._gradient(self.sky_top, self.sky_bot)

    def _gradient(self, top, bot):
        s = pygame.Surface((W, H))
        for y in range(H):
            k = y / H
            band = int(k * 8) / 8  # banded gradient (retro dithering feel)
            c = [int(top[i] + (bot[i] - top[i]) * band) for i in range(3)]
            s.fill(c, (0, y, W, 1))
        return s

    # -- theme builders ------------------------------------------------------
    def _build_title(self, rnd):
        self.sky_top, self.sky_bot = (6, 5, 10), (16, 12, 26)
        self.starsurf, self.stars = starfield(W, H - 60, 45, 11)

    def _build_castle(self, rnd):
        self.sky_top, self.sky_bot = (8, 6, 14), (22, 16, 36)
        self.starsurf, self.stars = starfield(W * 2, 150, 70, 21)
        far = pygame.Surface((W * 2, H), pygame.SRCALPHA)
        # distant mountains through the great windows
        m = mountains(W * 2, 70, 4, (28, 20, 44), 10)
        far.blit(m, (0, 140))
        self.layers.append((far, 0.15, 0, 0.0))
        # castle interior wall with arched windows
        wall = pygame.Surface((320, H + 40), pygame.SRCALPHA)
        wall.fill((22, 16, 34))
        rnd2 = random.Random(9)
        for y in range(0, H + 40, 8):
            for x in range(0, 320, 16):
                if rnd2.random() < 0.55:
                    wall.fill((28, 21, 44), (x + (y // 8 % 2) * 8 + 1, y + 1, 14, 6))
        for wx in (40, 200):
            win = pygame.Rect(wx, 40, 56, 110)
            wall.fill((0, 0, 0, 0), win)
            pygame.draw.ellipse(wall, (0, 0, 0, 0), (wx, 12, 56, 60))
            pygame.draw.rect(wall, (52, 40, 76), (wx - 3, 150, 62, 5))
            pygame.draw.line(wall, (40, 30, 60), (wx + 28, 14), (wx + 28, 150), 2)
            pygame.draw.line(wall, (40, 30, 60), (wx, 90), (wx + 56, 90), 2)
        # pillars
        for px in (0, 150, 290):
            wall.fill((34, 26, 52), (px, 0, 22, H + 40))
            wall.fill((44, 34, 66), (px + 2, 0, 3, H + 40))
            wall.fill((18, 13, 28), (px + 19, 0, 3, H + 40))
        # banners
        for bx in (124, 266):
            pygame.draw.polygon(wall, (74, 22, 50), [(bx, 30), (bx + 18, 30), (bx + 18, 86), (bx + 9, 78), (bx, 86)])
            pygame.draw.rect(wall, GOLD, (bx, 30, 18, 2))
            pygame.draw.rect(wall, (160, 120, 80), (bx + 6, 46, 6, 6))
        self.layers.append((wall, 0.45, -20, 0.3))

    def _build_forest(self, rnd):
        self.sky_top, self.sky_bot = (10, 8, 20), (40, 30, 62)
        self.starsurf, self.stars = starfield(W, 120, 40, 31)
        self.moon = True
        for i, (col, f, base, tall) in enumerate([((30, 24, 50), 0.15, 150, 100),
                                                  ((22, 18, 38), 0.35, 170, 130),
                                                  ((14, 11, 26), 0.6, 190, 170)]):
            lay = pygame.Surface((W * 2, H), pygame.SRCALPHA)
            r2 = random.Random(40 + i)
            x = 0
            while x < W * 2:
                tw = r2.randint(22, 34) + i * 6
                th = r2.randint(tall - 40, tall)
                cxp = x + tw // 2
                top = base + 50 - th
                lay.fill(col, (cxp - 2 - i, top + th - 20, 4 + i * 2, H))
                tiers = 4
                for k in range(tiers):
                    ty = top + k * th // (tiers + 1)
                    half = int(tw / 2 * (0.45 + 0.55 * (k + 1) / tiers))
                    pygame.draw.polygon(lay, col, [(cxp, ty), (cxp + half, ty + th // 3), (cxp - half, ty + th // 3)])
                x += tw - r2.randint(0, 8) + r2.randint(0, 14)
                # keep the layer seamless when tiled
                if x > W * 2 - tw:
                    break
            lay.fill(col, (0, base + 40, W * 2, H))
            self.layers.append((lay, f, 0, 0.0))

    def _build_prison(self, rnd):
        self.sky_top, self.sky_bot = (8, 7, 12), (16, 14, 22)
        self.starsurf, self.stars = None, []
        wall = pygame.Surface((256, 256), pygame.SRCALPHA)
        wall.fill((20, 18, 28))
        r2 = random.Random(5)
        for y in range(0, 256, 8):
            for x in range(0, 256, 16):
                c = r2.choice([(26, 23, 36), (30, 27, 40), (23, 21, 32)])
                wall.fill(c, (x + (y // 8 % 2) * 8 + 1, y + 1, 14, 6))
        # chains & cell bars in the distance
        for cxp in (30, 140, 210):
            for y in range(0, 90, 4):
                wall.fill((50, 46, 62), (cxp, y, 2, 3))
        for bx in range(70, 120, 7):
            wall.fill((36, 33, 48), (bx, 120, 2, 80))
        wall.fill((36, 33, 48), (66, 118, 58, 3))
        self.layers.append((wall, 0.5, 0, 0.5))

    def _build_lava(self, rnd):
        self.sky_top, self.sky_bot = (12, 6, 12), (70, 22, 26)
        self.starsurf, self.stars = None, []
        for i, (col, f) in enumerate([((34, 14, 22), 0.2), ((24, 10, 18), 0.45)]):
            lay = pygame.Surface((W * 2, H), pygame.SRCALPHA)
            r2 = random.Random(70 + i)
            # stalactites
            x = 0
            while x < W * 2:
                w2 = r2.randint(10, 30)
                h2 = r2.randint(20, 90 + i * 30)
                pygame.draw.polygon(lay, col, [(x, 0), (x + w2, 0), (x + w2 // 2, h2)])
                x += w2 + r2.randint(0, 20)
            lay.fill(col, (0, 0, W * 2, 12))
            m = mountains(W * 2, 120 + i * 30, 80 + i, col, 8 + i * 2)
            lay.blit(m, (0, H - 120 - i * 30))
            self.layers.append((lay, f, 0, 0.0))

    def _build_boss(self, rnd):
        self.sky_top, self.sky_bot = (10, 4, 12), (40, 10, 26)
        self.starsurf, self.stars = starfield(W, 140, 40, 51, (CREAM, (200, 120, 140), GREY))
        hall = pygame.Surface((W, H), pygame.SRCALPHA)
        hall.fill((16, 10, 24))
        # giant window with red moon
        win = pygame.Rect(170, 20, 140, 170)
        hall.fill((0, 0, 0, 0), win)
        pygame.draw.ellipse(hall, (0, 0, 0, 0), (170, -50, 140, 140))
        pygame.draw.rect(hall, (40, 26, 52), (166, 186, 148, 6))
        for x in (205, 240, 275):
            pygame.draw.line(hall, (34, 22, 44), (x, 0), (x, 188), 2)
        pygame.draw.line(hall, (34, 22, 44), (170, 110), (310, 110), 2)
        for px in (40, 100, 370, 430):
            hall.fill((28, 18, 38), (px, 0, 24, H))
            hall.fill((44, 30, 58), (px + 2, 0, 3, H))
            hall.fill((60, 14, 34), (px + 4, 30, 16, 60))
            pygame.draw.polygon(hall, (60, 14, 34), [(px + 4, 90), (px + 20, 90), (px + 12, 100)])
            hall.fill(GOLD, (px + 4, 30, 16, 2))
        self.hall = hall
        self.moon = True

    # -- drawing -------------------------------------------------------------
    def update(self, dt):
        self.t += dt

    def draw(self, surf, camx, camy):
        surf.blit(self.sky, (0, 0))
        if getattr(self, "starsurf", None) is not None:
            sx = -int(camx * 0.05) % self.starsurf.get_width()
            surf.blit(self.starsurf, (sx - self.starsurf.get_width(), 0))
            surf.blit(self.starsurf, (sx, 0))
            for (x, y, c, ph) in self.stars[::5]:
                if math.sin(self.t * 2 + ph) > 0.6:
                    xx = (x + sx) % self.starsurf.get_width()
                    surf.fill(WHITE, (xx - 1, y, 3, 1))
                    surf.fill(WHITE, (xx, y - 1, 1, 3))
        if self.theme == "forest":
            pygame.draw.circle(surf, (60, 48, 90), (360, 60), 30)
            pygame.draw.circle(surf, (230, 220, 200), (360, 60), 24)
            pygame.draw.circle(surf, (250, 244, 226), (356, 56), 20)
            pygame.draw.circle(surf, (214, 204, 190), (366, 66), 4)
            pygame.draw.circle(surf, (214, 204, 190), (350, 52), 3)
        if self.theme == "boss":
            pygame.draw.circle(surf, (90, 20, 40), (240, 70), 40)
            pygame.draw.circle(surf, (200, 50, 70), (240, 70), 33)
            pygame.draw.circle(surf, (236, 90, 100), (234, 64), 27)
            surf.blit(self.hall, (0, 0))
            return
        if self.theme == "castle":
            pygame.draw.circle(surf, (230, 220, 200), (330 - int(camx * 0.1) % 600, 54), 14)
            pygame.draw.circle(surf, (22, 16, 36), (325 - int(camx * 0.1) % 600, 50), 12)
        for lay, fx, oy, fy in self.layers:
            lw, lh = lay.get_size()
            x = -int(camx * fx) % lw
            y = oy - int(camy * fy)
            if lh < H + 40 and fy > 0 and lw <= 256:
                # tiling wall texture
                yy = y % lh - lh
                while yy < H:
                    xx = x - lw
                    while xx < W:
                        surf.blit(lay, (xx, yy))
                        xx += lw
                    yy += lh
                continue
            surf.blit(lay, (x - lw, y))
            surf.blit(lay, (x, y))
            if x + lw < W:
                surf.blit(lay, (x + lw, y))
        if self.theme == "lava":
            glow = pygame.Surface((W, 90), pygame.SRCALPHA)
            for i in range(90):
                a = int(90 * (i / 90) ** 2 * (0.85 + 0.15 * math.sin(self.t * 2)))
                glow.fill((255, 90, 40, a), (0, i, W, 1))
            surf.blit(glow, (0, H - 90))


def vignette(alpha=140):
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    for i in range(24):
        a = int(alpha * (1 - i / 24) ** 2)
        pygame.draw.rect(s, (6, 4, 12, a), (i, i, W - i * 2, H - i * 2), 1)
    return s


def light_texture(radius, edge_alpha=238):
    """Radial gradient used to cut holes into the prison darkness."""
    s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    s.fill((4, 3, 8, edge_alpha))
    for r in range(radius, 0, -2):
        k = r / radius
        a = int(edge_alpha * (k ** 2.4))
        # quantised bands keep the pixel-art look
        a = a // 24 * 24
        pygame.draw.circle(s, (4, 3, 8, a), (radius, radius), r)
    return s
