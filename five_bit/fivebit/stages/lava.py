"""STAGE 4 - Lava Cavern: precision platforming over molten rock.

Moving and vertical platforms, crumbling bridges, leaping fireballs and
collapsing stalactites.  Lava sends the knight back to the last flag.
"""
import math
import random
import pygame

from ..settings import (W, H, TILE, CREAM, WHITE, GOLD, RED, ORANGE, YELLOW, OUTLINE, GREY,
                        LGREY)
from ..core import TileMap, SOLID, ONEWAY, LAVA, Camera, Platform
from ..player import Player
from ..gfx import Background, render_tilemap, vignette
from .. import art, hud, font
from .base import Stage
from .mapgen import Grid

LEGEND = {"#": SOLID, "-": ONEWAY, "~": LAVA}

# (x, row, range_tiles, speed, phase)
H_MOVERS = [(18, 12, 5, 1.1, 0.0), (87, 9, 5, 1.3, 0.0), (98, 8, 6, 1.2, math.pi), (130, 9, 4, 1.6, 0.5)]
# (x, top_row, bottom_row, speed, phase)
V_MOVERS = [(52, 7, 11, 1.2, 0.0), (56, 4, 9, 1.2, math.pi)]
FIRES = [21, 36, 40, 72, 76, 90, 101, 123, 133]
ROCKS = [115, 120, 126, 132, 141]
CHECKPOINTS = [(28, 10), (62, 4), (82, 6), (109, 8)]
CRUMBLES = [(66, 79, 6), (113, 117, 9)]


def build_map():
    g = Grid(152, 17)
    g.rect(0, 0, 151, 0)
    g.rect(0, 15, 151, 16, "~")
    g.rect(0, 0, 0, 16)
    g.rect(151, 0, 151, 16)

    def island(x0, x1, top):
        g.rect(x0, top, x1, 16)

    island(1, 9, 12)
    island(14, 17, 11)
    island(26, 31, 11)
    island(34, 35, 10)
    island(38, 39, 12)
    island(42, 43, 9)
    island(46, 50, 10)
    island(60, 65, 5)
    island(80, 85, 7)
    island(95, 96, 8)
    island(107, 112, 9)
    island(118, 121, 8)
    island(125, 128, 9)
    island(138, 150, 9)
    # cave ceiling in the collapse zone
    g.rect(113, 0, 150, 1)
    g.put(3, 11, "P")
    g.put(146, 8, "Z")
    return g.rows()


class Crumble:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.state = "solid"
        self.t = 0.0
        self.dy = 0.0

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y + int(self.dy), TILE, TILE)


class Fireball:
    def __init__(self, x, period, phase, power):
        self.x = x
        self.period, self.t, self.power = period, phase, power
        self.y = 250.0
        self.vy = 0.0
        self.active = False

    @property
    def rect(self):
        return pygame.Rect(int(self.x) - 4, int(self.y) - 4, 8, 8)


class Rock:
    def __init__(self, x):
        self.x = x * TILE + 4
        self.y = 30.0
        self.vy = 0.0
        self.state = "hang"  # hang -> shake -> fall -> gone
        self.t = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x) + 1, int(self.y), 7, 14)


class LavaStage(Stage):
    number = 4
    name = "LAVA CAVERN"
    goal = "CROSS THE LAVA AND REACH THE PORTAL"
    music = "lava"
    tip = "TIME YOUR JUMPS. CRUMBLING BRIDGES WON'T WAIT FOR YOU!"

    def __init__(self, session, audio, options):
        super().__init__(session, audio, options)
        self.tmap = TileMap(build_map(), LEGEND)
        # crumble blocks are dynamic solids
        self.crumbles = []
        for x0, x1, row in CRUMBLES:
            for x in range(x0, x1 + 1):
                self.crumbles.append(Crumble(x * TILE, row * TILE))
        self.static = render_tilemap(self.tmap, "lava", 21)
        self.bg = Background("lava")
        self.vig = vignette(110)
        for ch, x, y in self.tmap.markers:
            if ch == "P":
                self.player = Player(x * TILE + 3, (y + 1) * TILE - 16, audio)
            elif ch == "Z":
                self.portal = (x * TILE + 8, (y + 1) * TILE - 18)
        self.h_movers = []
        for (x, row, rng, sp, ph) in H_MOVERS:
            pl = Platform(x * TILE, row * TILE, 48, 8)
            pl.base = (x * TILE, row * TILE)
            pl.spec = ("h", rng * TILE, sp, ph)
            self.h_movers.append(pl)
        for (x, top, bot, sp, ph) in V_MOVERS:
            pl = Platform(x * TILE, top * TILE, 48, 8)
            pl.base = (x * TILE, top * TILE)
            pl.spec = ("v", (bot - top) * TILE, sp, ph)
            self.h_movers.append(pl)
        self.platforms = self.h_movers
        rnd = random.Random(4)
        self.fires = [Fireball(x * TILE + 8, rnd.uniform(2.2, 3.0), rnd.uniform(0, 2.0),
                               430 if x in (72, 76) else rnd.uniform(330, 380)) for x in FIRES]
        self.rocks = [Rock(x) for x in ROCKS]
        self.checkpoints = [[x * TILE, (y + 1) * TILE - 16, False] for x, y in CHECKPOINTS]
        self.spawn = (self.player.body.x, self.player.body.y)
        self.camera = Camera(self.tmap.pw, self.tmap.ph)
        self.camera.snap(self.player.body.cx, self.player.body.cy)
        self.lava_frames = self._lava_frames()
        self.embers = []
        self.respawn_t = 0.0
        self.won_t = None
        self.deaths = 0
        self.update_platforms(0.0)

    def _lava_frames(self):
        frames = []
        for f in range(8):
            t = f / 8 * math.tau
            s = pygame.Surface((64, TILE), pygame.SRCALPHA)
            s.fill((170, 34, 30))
            for x in range(64):
                wave = int(3 + math.sin(x / 64 * math.tau * 2 + t) * 1.5 + math.sin(x / 64 * math.tau * 3 - t) * 1.0)
                s.fill((0, 0, 0, 0), (x, 0, 1, wave))
                s.fill(YELLOW, (x, wave, 1, 1))
                s.fill(ORANGE, (x, wave + 1, 1, 3))
                s.fill((210, 70, 40), (x, wave + 4, 1, 2))
                if (x * 7 + f * 3) % 29 == 0:
                    s.fill(ORANGE, (x, 10, 2, 1))
            frames.append(s)
        return frames

    # -- updates -------------------------------------------------------------
    def update_platforms(self, dt):
        for pl in self.h_movers:
            kind, rng, sp, ph = pl.spec
            k = math.sin(self.time * sp + ph) * 0.5 + 0.5
            nx, ny = pl.base
            if kind == "h":
                nx = pl.base[0] + rng * k
            else:
                ny = pl.base[1] + rng * k
            pl.dx, pl.dy = nx - pl.x, ny - pl.y
            pl.prev_y = pl.y
            pl.x, pl.y = nx, ny

    def update_crumbles(self, dt):
        p = self.player.body
        for c in self.crumbles:
            if c.state == "solid":
                if p.on_ground and abs(p.bottom - c.y) < 1.5 and p.x + p.w > c.x + 1 and p.x < c.x + TILE - 1:
                    c.state, c.t = "shake", 0.0
            elif c.state == "shake":
                c.t += dt
                if c.t > 0.42:
                    c.state, c.t = "fall", 0.0
                    self.fx.spray(c.x + 8, c.y + 8, [(96, 56, 66), (66, 38, 52)], 4, (-20, 20), (-40, 0), 0.4, 300)
            elif c.state == "fall":
                c.t += dt
                c.dy += 160 * dt + c.t * 8
                if c.t > 1.2:
                    c.state, c.t, c.dy = "gone", 0.0, 0.0
            elif c.state == "gone":
                c.t += dt
                if c.t > 3.0 and not pygame.Rect(c.x, c.y - 4, TILE, TILE + 4).colliderect(p.rect):
                    c.state = "solid"
                    self.fx.burst(c.x + 8, c.y + 8, [ORANGE, YELLOW], 6, 40, 0.3)
        self.solids = [c.rect for c in self.crumbles if c.state in ("solid", "shake")]

    def kill_in_lava(self):
        p = self.player
        b = p.body
        self.audio.play("sizzle")
        self.fx.spray(b.cx, b.bottom, [ORANGE, YELLOW, RED, (80, 70, 70)], 20, (-80, 80), (-260, -80), 0.8, 500)
        self.shake(5)
        self.deaths += 1
        if p.invuln <= 0:
            p.invuln = 0
            p.hurt(1)
        if p.hp > 0:
            p.dead = False
        b.x, b.y = self.spawn
        b.vx = b.vy = 0
        b.ground_plat = None
        p.invuln = 1.3
        p.hurt_t = 0
        self.respawn_t = 0.35
        self.camera.snap(b.cx, b.cy)

    def step(self, dt, inp):
        p = self.player
        b = p.body
        self.bg.update(dt)
        self.update_platforms(dt)
        self.update_crumbles(dt)
        p.update(dt, inp, self.tmap, self.solids, self.platforms)
        if p.landed:
            self.fx.dust(b.cx, b.bottom, (110, 70, 70))
            self.audio.play("land")
        if self.tmap.touching(b.rect, (LAVA,)) or b.y > self.tmap.ph:
            self.kill_in_lava()
            if p.hp <= 0:
                p.dead = True

        # checkpoints
        for cp in self.checkpoints:
            if not cp[2] and pygame.Rect(cp[0] - 4, cp[1] - 16, 16, 34).colliderect(b.rect):
                cp[2] = True
                self.spawn = (cp[0], cp[1])
                self.audio.play("checkpoint")
                self.fx.burst(cp[0] + 4, cp[1] - 6, [CREAM, GOLD, WHITE], 16, 80, 0.6)
                self.fx.text(cp[0] + 4, cp[1] - 24, "CHECKPOINT", GOLD, 1.2)
                self.add_score(100)

        # fireballs leaping out of the lava
        hb = p.hurtbox
        for f in self.fires:
            f.t += dt
            if not f.active:
                if f.t > f.period:
                    f.t = 0.0
                    f.active = True
                    f.y = 244.0
                    f.vy = -f.power
                    self.fx.spray(f.x, 240, [ORANGE, YELLOW], 6, (-40, 40), (-120, -40), 0.4, 400)
                elif f.t > f.period - 0.7 and int(f.t * 20) % 3 == 0:
                    self.fx.spray(f.x + random.uniform(-6, 6), 241, [YELLOW, ORANGE], 1, (-10, 10), (-60, -20), 0.3, 100)
            else:
                f.vy += 520 * dt
                f.y += f.vy * dt
                if f.y > 248 and f.vy > 0:
                    f.active = False
                    f.t = 0.0
                if hb.colliderect(f.rect):
                    if p.hurt(1, f.x):
                        self.on_player_hurt()
                if random.random() < 0.5:
                    self.fx.spray(f.x, f.y, [ORANGE, RED], 1, (-10, 10), (10, 30), 0.3, 0)

        # stalactites in the collapse zone
        for r in self.rocks:
            if r.state == "hang" and abs(b.cx - (r.x + 4)) < 44 and b.y < 200:
                r.state, r.t = "shake", 0.0
                self.audio.play("warn")
            elif r.state == "shake":
                r.t += dt
                if r.t > 0.45:
                    r.state = "fall"
            elif r.state == "fall":
                r.vy += 900 * dt
                r.y += r.vy * dt
                if hb.colliderect(r.rect):
                    if p.hurt(1, r.x):
                        self.on_player_hurt()
                    r.state = "gone"
                    self.fx.burst(r.x + 4, r.y + 7, [(110, 70, 70), GREY], 10, 80, 0.4)
                elif self.tmap.solid_at(r.x + 4, r.y + 14) or r.y > 250:
                    r.state = "gone"
                    self.shake(2)
                    self.audio.play("hit")
                    self.fx.burst(r.x + 4, r.y + 12, [(110, 70, 70), (66, 38, 52), ORANGE], 12, 100, 0.5)

        # embers drifting up
        if random.random() < 0.6:
            self.embers.append([self.camera.x + random.uniform(0, W), 260.0, random.uniform(-10, 10), random.uniform(20, 50)])
        for e in self.embers:
            e[0] += e[2] * dt + math.sin(e[1] * 0.05) * 0.3
            e[1] -= e[3] * dt
        self.embers = [e for e in self.embers if e[1] > 0][-120:]

        self.update_objects(dt)
        self.camera.follow(b.cx, b.cy, dt, p.facing * 34)
        # portal
        px, py = self.portal
        if self.won_t is None and pygame.Rect(px - 10, py - 16, 20, 34).colliderect(b.rect):
            self.won_t = 1.4
            p.locked = True
            self.show_banner("SURVIVED!", "THE HEAT FADES BEHIND YOU", 2.0)
            self.add_score(1000)
            self.add_score(max(0, 500 - self.deaths * 100))
            self.audio.play("checkpoint")
        if self.won_t is not None:
            b.vx *= 0.8
            self.won_t -= dt
            if self.won_t <= 0:
                self.complete()

    # -- drawing -------------------------------------------------------------
    def draw_world(self, surf):
        cx, cy = self.camera.ix, self.camera.iy
        self.bg.draw(surf, cx, cy)
        for e in self.embers:
            surf.fill(ORANGE if int(e[1]) % 3 else YELLOW, (int(e[0]) - cx, int(e[1]) - cy, 1, 1))
        surf.blit(self.static, (-cx, -cy))
        # crumble blocks
        for c in self.crumbles:
            if c.state == "gone":
                if c.t > 2.4 and int(c.t * 10) % 2 == 0:
                    pygame.draw.rect(surf, (120, 60, 50), (c.x - cx, c.y - cy, TILE, TILE), 1)
                continue
            jx = random.randint(-1, 1) if c.state == "shake" else 0
            x, y = c.x - cx + jx, c.y - cy + int(c.dy)
            pygame.draw.rect(surf, OUTLINE, (x, y, TILE, TILE))
            pygame.draw.rect(surf, (96, 60, 58), (x + 1, y + 1, TILE - 2, TILE - 3))
            surf.fill((150, 100, 84), (x + 1, y + 1, TILE - 2, 1))
            pygame.draw.line(surf, (40, 20, 24), (x + 4, y + 3), (x + 8, y + 9))
            pygame.draw.line(surf, (40, 20, 24), (x + 8, y + 9), (x + 12, y + 6))
        # moving platforms
        for pl in self.h_movers:
            r = pl.rect.move(-cx, -cy)
            pygame.draw.rect(surf, OUTLINE, r.inflate(2, 2))
            pygame.draw.rect(surf, (88, 76, 104), r)
            surf.fill(LGREY, (r.x, r.y, r.w, 1))
            surf.fill((60, 50, 74), (r.x, r.bottom - 2, r.w, 2))
            for i in range(4, r.w, 10):
                surf.fill(GOLD, (r.x + i, r.y + 3, 2, 2))
            # glowing runes underneath
            k = int(self.time * 6) % 2
            surf.fill(ORANGE if k else YELLOW, (r.centerx - 1, r.bottom + 1, 2, 2))
        # lava
        frame = self.lava_frames[int(self.time * 10) % 8]
        x0 = max(0, cx // TILE)
        x1 = min(self.tmap.w - 1, (cx + W) // TILE + 1)
        for cyy in (15, 16):
            for cxx in range(x0, x1 + 1):
                if self.tmap.grid[cyy][cxx] != LAVA:
                    continue
                px, py = cxx * TILE - cx, cyy * TILE - cy
                if cyy == 15:
                    surf.blit(frame, (px, py), ((cxx * TILE) % 64, 0, TILE, TILE))
                else:
                    surf.fill((150, 28, 30), (px, py, TILE, TILE))
                    if (cxx + int(self.time * 3)) % 5 == 0:
                        surf.fill((200, 60, 40), (px + 4, py + 4, 4, 1))
        # checkpoints
        for x, y, on in self.checkpoints:
            img = art.sprite("flag_up" if on else "flag_down")
            surf.blit(img, (x - cx, y + 16 - img.get_height() - cy))
        # portal
        px, py = self.portal
        pimg = art.portal_frame(self.time)
        surf.blit(pimg, (px - pimg.get_width() // 2 - cx, py - 12 - cy))
        # fireballs
        for f in self.fires:
            x, y = int(f.x) - cx, int(f.y) - cy
            if f.active:
                pygame.draw.circle(surf, RED, (x, y), 6)
                pygame.draw.circle(surf, ORANGE, (x, y), 5)
                pygame.draw.circle(surf, YELLOW, (x, y - (1 if f.vy < 0 else -1)), 3)
                surf.fill(WHITE, (x - 1, y - 1, 2, 2))
        # rocks
        for r in self.rocks:
            if r.state == "gone":
                continue
            jx = random.randint(-1, 1) if r.state == "shake" else 0
            x, y = int(r.x) - cx + jx, int(r.y) - cy
            pygame.draw.polygon(surf, OUTLINE, [(x - 1, y), (x + 10, y), (x + 4, y + 16)])
            pygame.draw.polygon(surf, (110, 70, 76), [(x, y), (x + 9, y), (x + 4, y + 14)])
            surf.fill((150, 100, 100), (x + 2, y + 1, 2, 6))
        self.draw_list(surf, self.pickups)
        if self.won_t is None or self.won_t > 0.6:
            self.player.draw(surf, cx, cy)

    def draw_overlay(self, surf):
        surf.blit(self.vig, (0, 0))
        # heat shimmer tint
        t = pygame.Surface((W, 40), pygame.SRCALPHA)
        t.fill((255, 120, 40, 18 + int(math.sin(self.time * 3) * 6)))
        surf.blit(t, (0, H - 40))

    def draw_hud_extra(self, surf):
        hud.objective(surf, "GOAL: REACH THE PORTAL ACROSS THE LAVA")
        got = sum(1 for c in self.checkpoints if c[2])
        font.draw(surf, f"FLAGS {got}/{len(self.checkpoints)}", 8, 39, CREAM, 1, OUTLINE)
        bx, bw = 120, 240
        frac = min(1.0, self.player.body.cx / self.portal[0])
        hud.bar(surf, bx, 42, bw, 4, frac, ORANGE)
        surf.blit(art.sprite("skull"), (bx + int(bw * frac) - 3, 41))
