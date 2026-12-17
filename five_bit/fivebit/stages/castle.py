"""STAGE 1 - Abandoned Castle: side-scrolling sword combat.

Goal: defeat every monster haunting the hall.
"""
import pygame

from ..settings import W, H, TILE, WHITE, GOLD, RED, OUTLINE, YELLOW
from ..core import TileMap, SOLID, ONEWAY, SPIKE, Camera
from ..player import Player
from ..enemies import ENEMY_TYPES
from ..gfx import Background, render_tilemap, vignette
from .. import art, hud, font
from .base import Stage
from .mapgen import Grid

LEGEND = {"#": SOLID, "-": ONEWAY, "^": SPIKE}


def build_map():
    g = Grid(116, 17)
    g.rect(0, 0, 115, 0)            # ceiling
    g.rect(0, 14, 115, 16)          # floor
    g.rect(0, 0, 0, 16)
    g.rect(115, 0, 115, 16)
    # broken ceiling arches
    for x in range(6, 112, 14):
        g.rect(x, 1, x + 3, 1)
    # section 2: floating ledges
    g.hline(18, 22, 11)
    g.hline(25, 29, 8)
    g.rect(31, 11, 34, 13)
    # spike pit with a ledge over it
    g.clear(38, 14, 45, 15)
    g.hline(38, 45, 15, "^")
    g.hline(40, 43, 11)
    # raised block where a cultist waits
    g.rect(47, 11, 53, 13)
    # big hall: hanging pillar + ledges
    g.rect(64, 1, 65, 8)
    g.hline(57, 61, 11)
    g.hline(68, 72, 11)
    g.hline(61, 68, 8)
    # stairs up to a terrace
    g.rect(78, 13, 79, 13)
    g.rect(80, 12, 81, 13)
    g.rect(82, 11, 83, 13)
    g.rect(84, 10, 92, 13)
    # final hall with balcony
    g.hline(100, 106, 11)
    g.hline(108, 112, 8)
    # spawns
    spawns = [
        ("P", 3, 13),
        ("s", 13, 13), ("g", 24, 13), ("b", 27, 1), ("g", 35, 13),
        ("c", 50, 10), ("s", 58, 13), ("g", 67, 13), ("b", 71, 2), ("s", 70, 10),
        ("c", 89, 9), ("g", 98, 13), ("g", 107, 13), ("c", 103, 10), ("b", 96, 2),
        ("s", 110, 7),
    ]
    for ch, x, y in spawns:
        g.put(x, y, ch)
    # candles (decor)
    for x in (5, 16, 36, 56, 75, 94, 113):
        g.put(x, 13, "k")
    return g.rows()


class CastleStage(Stage):
    number = 1
    name = "ABANDONED CASTLE"
    goal = "DEFEAT ALL MONSTERS IN THE CASTLE"
    music = "castle"
    tip = "SPACE ATTACK - PRESS 3 TIMES FOR A COMBO.  S TO SLIDE."

    def __init__(self, session, audio, options):
        super().__init__(session, audio, options)
        self.tmap = TileMap(build_map(), LEGEND)
        self.static = render_tilemap(self.tmap, "castle", 3)
        self.bg = Background("castle")
        self.vig = vignette(120)
        self.candles = []
        for ch, x, y in self.tmap.markers:
            if ch == "P":
                self.player = Player(x * TILE + 3, (y + 1) * TILE - 16, audio)
            elif ch in ENEMY_TYPES:
                self.enemies.append(ENEMY_TYPES[ch](x, y))
            elif ch == "k":
                self.candles.append((x * TILE + 6, (y + 1) * TILE - 10))
        self.total = sum(1 for e in self.enemies if e.counted)
        self.camera = Camera(self.tmap.pw, self.tmap.ph)
        self.camera.snap(self.player.body.cx, self.player.body.cy)
        self.safe = (self.player.body.x, self.player.body.y)
        self.safe_t = 0.0
        self.clear_t = None
        self.first_kill = False

    @property
    def remaining(self):
        return sum(1 for e in self.enemies if e.counted and e.alive)

    def on_enemy_killed(self, enemy):
        super().on_enemy_killed(enemy)
        left = self.remaining
        if not self.first_kill:
            self.first_kill = True
            self.show_message(["NICE! PRESS SPACE REPEATEDLY FOR A 3-HIT COMBO.",
                               "THE 3RD HIT DEALS DOUBLE DAMAGE."], "TIP", 4.0)
        if left == 0:
            self.show_banner("ALL CLEAR!", "THE CASTLE IS SILENT AGAIN", 2.4)
            self.clear_t = 2.2
        elif left <= 3:
            self.fx.text(self.player.body.cx, self.player.body.y - 18, f"{left} LEFT!", GOLD, 1.2)

    def step(self, dt, inp):
        p = self.player
        self.bg.update(dt)
        p.update(dt, inp, self.tmap, self.solids)
        if p.landed:
            self.fx.dust(p.body.cx, p.body.bottom)
            self.audio.play("land")
        # spikes
        feet = pygame.Rect(p.body.rect.x + 2, p.body.rect.bottom - 6, p.body.w - 4, 6)
        if self.tmap.touching(feet, (SPIKE,)) and not p.dead:
            if p.hurt(1, p.body.cx - p.facing):
                self.on_player_hurt()
            p.body.vy = -300
        # remember a safe spot for pit recovery
        self.safe_t += dt
        if p.body.on_ground and self.safe_t > 0.4 and not self.tmap.touching(feet.move(0, 4), (SPIKE,)):
            self.safe = (p.body.x, p.body.y)
            self.safe_t = 0.0
        if p.body.y > self.tmap.ph + 40:
            p.body.x, p.body.y = self.safe
            p.body.vx = p.body.vy = 0
            if p.hurt(1):
                self.on_player_hurt()
        self.update_objects(dt)
        self.resolve_combat()
        self.camera.follow(p.body.cx, p.body.cy, dt, p.facing * 30)
        if self.clear_t is not None:
            self.clear_t -= dt
            if self.clear_t <= 0:
                self.complete()

    def draw_world(self, surf):
        cx, cy = self.camera.ix, self.camera.iy
        self.bg.draw(surf, cx, cy)
        surf.blit(self.static, (-cx, -cy))
        frames = art.candle_frames()
        for i, (x, y) in enumerate(self.candles):
            f = frames[int(self.time * 6 + i) % 3]
            surf.blit(f, (x - cx, y - cy))
            if int(self.time * 6 + i) % 3 != 1:
                surf.set_at((x - cx + 2, y - cy - 5), YELLOW)
        self.draw_list(surf, self.pickups)
        self.draw_list(surf, self.enemies)
        self.player.draw(surf, cx, cy)
        self.draw_list(surf, self.projectiles)

    def draw_overlay(self, surf):
        surf.blit(self.vig, (0, 0))
        # arrows to off-screen enemies
        cx, cy = self.camera.ix, self.camera.iy
        for e in self.enemies:
            if not e.alive:
                continue
            ex, ey = e.body.cx - cx, e.body.cy - cy
            if 0 <= ex <= W and 0 <= ey <= H:
                continue
            ax = max(10, min(W - 10, ex))
            ay = max(34, min(H - 10, ey))
            d = 1 if ex > W / 2 else -1
            if int(self.time * 3) % 2 == 0:
                pygame.draw.polygon(surf, RED, [(ax, ay), (ax - 5 * d, ay - 4), (ax - 5 * d, ay + 4)])

    def draw_hud_extra(self, surf):
        hud.objective(surf, "GOAL: DEFEAT ALL MONSTERS")
        left = self.remaining
        s = art.sprite("skull")
        surf.blit(s, (8, 39))
        font.draw(surf, f"x {left:02d} / {self.total:02d}", 18, 39, WHITE if left else GOLD, 1, OUTLINE)
