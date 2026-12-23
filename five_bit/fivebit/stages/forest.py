"""STAGE 2 - Cursed Forest: an auto-running dash through the woods.

The knight runs on his own and the forest keeps getting faster.
W jumps, S slides (hold), SPACE cuts bats down, A/D shifts position.
"""
import math
import random
import pygame

from ..settings import (W, H, CREAM, WHITE, GOLD, DRED, LAVENDER, LILAC, OUTLINE, MOSS, PURPLE)
from ..core import Camera
from ..player import Player
from ..enemies import Pickup
from ..gfx import Background, vignette
from .. import art, hud, font
from .base import Stage

GROUND = 214
GOAL = 5600
START_SPEED = 150.0
MAX_SPEED = 300.0


class Obstacle:
    def __init__(self, kind, x, y, w, h, **kw):
        self.kind, self.x, self.y, self.w, self.h = kind, x, y, w, h
        self.alive = True
        self.used = False      # already damaged the player
        self.passed = False
        self.t = random.random() * 3
        self.__dict__.update(kw)

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)


ROOT_DARK, ROOT_MID, ROOT_LIGHT, ROOT_HI = (74, 50, 52), (122, 86, 72), (160, 120, 92), (204, 166, 122)
ROOT_MOSS = (86, 132, 96)


def _thick_line(surf, pts, r, col):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0)))
        for i in range(n + 1):
            t = i / n
            pygame.draw.circle(surf, col, (round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)), r)


def _hump(x, top, w, h, n=8):
    """Points of a root bulging out of the ground and diving back in."""
    base = top + h
    return [(x + w * i / n, base + 1 - math.sin(math.pi * i / n) * (h - 2)) for i in range(n + 1)]


def draw_root_tangle(surf, x, y, w, h):
    """A gnarled knot of roots with a pointed snag sticking up (jump over it)."""
    base = y + h
    for ox, ww, hh, col in ((-3, 12, 7, ROOT_DARK), (w - 9, 12, 8, ROOT_DARK), (1, w - 2, h, ROOT_MID)):
        pts = _hump(x + ox, base - hh, ww, hh)
        _thick_line(surf, pts, 3, OUTLINE)
        _thick_line(surf, pts, 2, col)
    mid = x + w // 2
    pygame.draw.polygon(surf, OUTLINE, [(mid - 3, y + 4), (mid + 5, y - 6), (mid + 4, y + 5)])
    pygame.draw.polygon(surf, ROOT_LIGHT, [(mid - 1, y + 4), (mid + 4, y - 4), (mid + 3, y + 4)])
    for px in (x + 4, x + 9, x + 14):
        surf.fill(ROOT_HI, (px, y + 2 + px % 3, 1, 1))
    surf.fill(ROOT_MOSS, (x + w - 6, base - 7, 4, 2))


GATE_STONE, GATE_STONE_L, GATE_STONE_D, GATE_MORTAR = (92, 84, 108), (124, 116, 140), (62, 56, 78), (44, 38, 58)
GATE_IRON, GATE_IRON_L, GATE_RUST = (70, 70, 86), (130, 130, 150), (120, 70, 56)


def _bricks(surf, rect, seed):
    x, y, w, h = rect
    surf.fill(GATE_MORTAR, rect)
    rng = random.Random(seed)
    clip = pygame.Rect(rect)
    for row, by in enumerate(range(y, y + h, 7)):
        for bx in range(x - (5 if row % 2 else 0), x + w, 11):
            r = pygame.Rect(bx + 1, by + 1, 10, 6).clip(clip)
            if r.w > 0 and r.h > 0:
                surf.fill(GATE_STONE if rng.random() > 0.25 else GATE_STONE_D, r)
                surf.fill(GATE_STONE_L, (r.x, r.y, r.w, 1))


def draw_portcullis(surf, x, w, bottom, ground):
    """A stone gate frame with its iron bars stuck just above the path (slide under it)."""
    left, right, lintel = x - 8, x + w + 8, 82
    _bricks(surf, (left, -10, right - left, lintel + 10), 7)
    pygame.draw.rect(surf, OUTLINE, (left - 1, -10, right - left + 2, lintel + 11), 1)
    for px in (left, right - 7):
        _bricks(surf, (px, lintel, 7, ground - lintel), 3)
        pygame.draw.rect(surf, OUTLINE, (px - 1, lintel, 9, ground - lintel), 1)
    surf.fill((24, 18, 34), (left + 7, lintel, right - left - 14, ground - lintel))
    for bx in range(x - 1, x + w + 2, 5):
        surf.fill(OUTLINE, (bx - 1, lintel, 4, bottom - lintel))
        surf.fill(GATE_IRON, (bx, lintel, 2, bottom - lintel - 2))
        surf.fill(GATE_IRON_L, (bx, lintel, 1, bottom - lintel - 2))
        pygame.draw.polygon(surf, OUTLINE, [(bx - 2, bottom - 4), (bx + 3, bottom - 4), (bx + 1, bottom + 1)])
        pygame.draw.polygon(surf, GATE_IRON_L, [(bx - 1, bottom - 4), (bx + 2, bottom - 4), (bx + 1, bottom)])
    for cy in (lintel + 18, lintel + 58, bottom - 10):
        surf.fill(OUTLINE, (x - 2, cy - 1, w + 4, 4))
        surf.fill(GATE_IRON, (x - 1, cy, w + 2, 2))
    surf.fill(GATE_RUST, (x + 6, lintel + 59, 5, 1))
    surf.fill(GATE_RUST, (x + 18, lintel + 19, 4, 1))
    for cy in range(lintel + 2, lintel + 18, 3):          # chain up into the lintel
        surf.fill(GATE_IRON_L, (x + w // 2, cy, 2, 2))


class ForestStage(Stage):
    number = 2
    name = "RUN, BONES, RUN"
    goal = "출구가 어딘지 몰라도, 일단 뛰기"
    music = "forest"
    tip = "자동으로 달립니다. W 점프, S 누르고 있기: 슬라이딩, SPACE 박쥐 공격"

    def __init__(self, session, audio, options):
        super().__init__(session, audio, options)
        self.rng = random.Random(2024)
        self.player = Player(120, GROUND - 16, audio)
        self.player.body.vx = START_SPEED
        self.camera = Camera(10 ** 7, H)
        self.scroll = 0.0
        self.speed = START_SPEED
        self.obstacles = []
        self.pits = []          # (x0, x1)
        self.next_x = 620.0
        self.bg = Background("forest")
        self.vig = vignette(170)
        self.speed_level = 0
        self.streak = 0
        self.best_streak = 0
        self.finished = False
        self.fireflies = [[self.rng.uniform(0, W), self.rng.uniform(60, 200), self.rng.random() * 6] for _ in range(18)]
        self.lines = []
        self.mist = 0.0
        self.ferns = self._make_ferns()
        self.fog = self._make_fog()

    def _make_fog(self):
        s = pygame.Surface((W * 2, 60), pygame.SRCALPHA)
        r = random.Random(8)
        for _ in range(26):
            w = r.randint(60, 140)
            x = r.randint(0, W * 2 - w)
            y = r.randint(10, 44)
            for k, a in ((0, 22), (6, 22), (12, 26)):
                pygame.draw.ellipse(s, (120, 104, 160, a), (x + k, y + k // 3, w - 2 * k, 12 - k // 2))
        return s

    def _make_ferns(self):
        s = pygame.Surface((W * 2, 40), pygame.SRCALPHA)
        r = random.Random(4)
        for i in range(70):
            x = r.randint(0, W * 2)
            h = r.randint(8, 26)
            col = r.choice([(10, 8, 18), (16, 12, 26)])
            for k in range(-3, 4):
                pygame.draw.line(s, col, (x, 40), (x + k * 3, 40 - h + abs(k) * 2))
        return s

    # -- world helpers ------------------------------------------------------
    def progress(self):
        return min(1.0, self.scroll / GOAL)

    def ground_rects(self, x0, x1):
        rects = []
        cur = x0
        for a, b in sorted(self.pits):
            if b < x0 or a > x1:
                continue
            if a > cur:
                rects.append(pygame.Rect(int(cur), GROUND, int(a - cur), 120))
            cur = max(cur, b)
        if cur < x1:
            rects.append(pygame.Rect(int(cur), GROUND, int(x1 - cur), 120))
        return rects

    def in_pit(self, x):
        return any(a <= x <= b for a, b in self.pits)

    def add(self, kind, x, **kw):
        if kind == "root":
            o = Obstacle(kind, x, GROUND - 10, 18, 10)
        elif kind == "thorns":
            o = Obstacle(kind, x, GROUND - 13, kw.pop("w", 28), 13)
        elif kind == "log":
            o = Obstacle(kind, x, 0, 30, GROUND - 13)
        elif kind == "bat_low":
            o = Obstacle("bat", x, GROUND - 13, 12, 9, base=GROUND - 13, amp=0, vx=-30)
        elif kind == "bat_high":
            o = Obstacle("bat", x, GROUND - 23, 12, 9, base=GROUND - 23, amp=0, vx=-30)
        elif kind == "bat_wave":
            o = Obstacle("bat", x, GROUND - 30, 12, 9, base=GROUND - 22, amp=14, vx=-50)
        elif kind == "pit":
            w = kw.get("w", 48)
            self.pits.append((x, x + w))
            return
        o.__dict__.update(kw)
        self.obstacles.append(o)

    def souls_arc(self, x, w, height=46, n=4):
        for i in range(n):
            t = (i + 0.5) / n
            px = x + w * t
            py = GROUND - 14 - math.sin(t * math.pi) * height
            pk = Pickup(px, py, "soul")
            pk.resting = True
            self.pickups.append(pk)

    def generate(self):
        d = self.progress()
        x = self.next_x
        if x > GOAL - 350:
            return
        pool = [("root", 3), ("thorns", 3), ("log", 3), ("bat_low", 2), ("bat_high", 2)]
        if d > 0.15:
            pool += [("pit", 3), ("bat_wave", 2)]
        if d > 0.35:
            pool += [("root_log", 3), ("double_thorns", 2), ("log_bat", 2)]
        if d > 0.6:
            pool += [("pit_bat", 2), ("gauntlet", 2), ("big_pit", 2)]
        names = [p[0] for p in pool]
        weights = [p[1] for p in pool]
        kind = self.rng.choices(names, weights)[0]
        sp = self.speed
        width = 30
        if kind in ("root", "thorns", "bat_low", "bat_high", "log", "bat_wave"):
            self.add(kind, x)
            if kind in ("root", "thorns", "bat_low"):
                self.souls_arc(x - 30, 80, 44, 3)
            elif kind == "log":
                for i in range(3):
                    pk = Pickup(x - 10 + i * 18, GROUND - 6, "soul")
                    self.pickups.append(pk)
            width = 30
        elif kind == "pit":
            w = int(40 + 30 * d)
            self.add("pit", x, w=w)
            self.souls_arc(x - 20, w + 40, 50, 4)
            width = w
        elif kind == "big_pit":
            w = int(64 + 10 * d)
            self.add("pit", x, w=w)
            self.add("thorns", x + w + 4, w=20)
            width = w + 30
        elif kind == "root_log":
            self.add("root", x)
            gap = int(sp * 1.05)
            self.add("log", x + gap)
            width = gap + 30
        elif kind == "double_thorns":
            self.add("thorns", x)
            gap = int(sp * 0.9)
            self.add("thorns", x + gap, w=34)
            width = gap + 34
        elif kind == "log_bat":
            self.add("log", x)
            gap = int(sp * 0.7)
            self.add("bat_low", x + gap)
            width = gap + 20
        elif kind == "pit_bat":
            w = 52
            self.add("pit", x, w=w)
            self.add("bat_high", x + w + int(sp * 0.8))
            width = w + int(sp * 0.8) + 20
        elif kind == "gauntlet":
            self.add("thorns", x, w=22)
            g1 = int(sp * 1.05)
            self.add("log", x + g1)
            g2 = g1 + int(sp * 0.8)
            self.add("root", x + g2)
            width = g2 + 20
        gap = sp * self.rng.uniform(0.95, 1.35) * (1.0 - 0.3 * d)
        self.next_x = x + width + max(sp * 0.62, gap)

    # -- update ---------------------------------------------------------------
    def step(self, dt, inp):
        p = self.player
        b = p.body
        self.bg.update(dt)
        # speed curve: gradually faster, with announced speed-ups
        if not self.finished:
            target = min(MAX_SPEED, START_SPEED + self.time * 5.5)
            self.speed += (target - self.speed) * min(1, dt * 2)
            lvl = int((self.speed - START_SPEED) / 38)
            if lvl > self.speed_level:
                self.speed_level = lvl
                self.show_banner("SPEED UP!", None, 1.2)
                self.audio.play("speed")
        else:
            self.speed = max(80.0, self.speed - 200 * dt)
        self.scroll += self.speed * dt
        while self.next_x < self.scroll + W + 160:
            if self.next_x > GOAL - 350:
                break
            self.generate()

        solids = self.ground_rects(self.scroll - 80, self.scroll + W + 80)
        p.update(dt, inp, None, solids, (), mode="runner", scroll_speed=self.speed)
        # keep the knight inside the running band
        lo, hi = self.scroll + 40, self.scroll + 250
        if b.x < lo:
            b.x = lo
        if b.x > hi and not self.finished:
            b.x = hi
        if p.landed:
            self.fx.dust(b.cx, b.bottom, (90, 80, 110), 3, -1)
        if b.on_ground and abs(b.vx) > 0 and int(self.time * 12) % 3 == 0:
            self.fx.dust(b.x, b.bottom, (60, 52, 80), 1, -1)

        # pit fall
        if b.y > GROUND + 60 and not p.dead:
            if p.hurt(1):
                self.on_player_hurt()
            self.streak = 0
            nx = b.x + 40
            while self.in_pit(nx) or self.in_pit(nx + b.w):
                nx += 8
            b.x = nx
            b.y = GROUND - b.h - 30
            b.vy = 0
            self.fx.burst(b.cx, b.cy, [LILAC, CREAM], 12, 60, 0.4)

        # obstacles
        hb = p.hurtbox
        abox = p.attack_box()
        for o in self.obstacles:
            o.t += dt
            if o.kind == "bat" and o.alive:
                o.x += o.vx * dt
                o.y = o.base + math.sin(o.t * 4) * o.amp
            if not o.alive:
                continue
            r = o.rect
            if o.kind == "bat" and abox is not None and abox.colliderect(r.inflate(4, 4)):
                o.alive = False
                self.audio.play("kill")
                self.fx.burst(r.centerx, r.centery, [WHITE, LAVENDER, PURPLE], 14, 110, 0.5)
                self.add_kill(150, r.centerx, r.y - 8)
                self.hitstop = 0.04
                continue
            if not o.used and hb.colliderect(r):
                o.used = True
                if p.hurt(1, b.cx + 10, knock=60):
                    self.on_player_hurt()
                    self.streak = 0
                    self.mist = 1.0
            if not o.passed and r.right < b.x:
                o.passed = True
                if not o.used:
                    self.streak += 1
                    self.best_streak = max(self.best_streak, self.streak)
                    if self.streak % 5 == 0:
                        bonus = 50 * (self.streak // 5)
                        self.add_score(bonus, b.cx, b.y - 20)
                        self.fx.text(b.cx, b.y - 30, f"STREAK {self.streak}!", GOLD, 1.0)
        cut = self.scroll - 200
        self.obstacles = [o for o in self.obstacles if o.x + o.w > cut and (o.alive or o.kind != "bat" or o.x > cut)]
        self.pits = [pp for pp in self.pits if pp[1] > cut]
        self.pickups = [pk for pk in self.pickups if pk.x > cut]
        self.update_objects(dt)

        self.mist = max(0.0, self.mist - dt * 0.6)
        # speed lines
        if self.rng.random() < (self.speed - 140) / 160 * 0.8:
            self.lines.append([W + 5, self.rng.uniform(40, GROUND - 10), self.rng.randint(10, 30)])
        for ln in self.lines:
            ln[0] -= self.speed * 2.2 * dt
        self.lines = [ln for ln in self.lines if ln[0] + ln[2] > 0]
        for f in self.fireflies:
            f[0] -= self.speed * 0.3 * dt
            f[2] += dt
            if f[0] < -4:
                f[0] = W + 4
                f[1] = self.rng.uniform(60, 200)

        self.camera.x = self.scroll
        self.camera.y = 0
        if self.scroll >= GOAL and not self.finished:
            self.finished = True
            self.show_banner("ESCAPED!", None, 2.5)
            self.add_score(1000)
            self.add_score(self.best_streak * 20)
        if self.finished and b.x > GOAL + W - 120:
            self.complete()
        if self.finished:
            b.vx = 140
            p.locked = True

    # -- drawing -------------------------------------------------------------
    def draw_world(self, surf):
        cx = self.camera.ix
        cy = self.camera.iy
        self.bg.draw(surf, cx, 0)
        # drifting translucent fog
        fw = self.fog.get_width()
        fx = -int(cx * 0.75 + self.time * 12) % fw
        surf.blit(self.fog, (fx - fw, 148))
        surf.blit(self.fog, (fx, 148))
        for f in self.fireflies:
            if math.sin(f[2] * 3) > -0.3:
                surf.fill((236, 230, 150), (int(f[0]), int(f[1] + math.sin(f[2]) * 6), 1, 1))
        # forest end: glowing exit
        gx = GOAL + W - 60 - cx
        if gx < W + 80:
            for r, col in ((60, (60, 48, 90)), (44, (140, 120, 180)), (30, (230, 220, 200)), (18, WHITE)):
                pygame.draw.ellipse(surf, col, (gx - r // 2, GROUND - r * 2, r, r * 2))
        # ground
        for r in self.ground_rects(cx - 20, cx + W + 20):
            rr = r.move(-cx, -cy)
            pygame.draw.rect(surf, (26, 18, 30), rr)
            surf.fill((40, 30, 44), (rr.x, rr.y + 4, rr.w, 3))
            surf.fill(MOSS, (rr.x, rr.y, rr.w, 2))
            surf.fill((112, 150, 110), (rr.x, rr.y, rr.w, 1))
            for gx2 in range(rr.x - (rr.x + cx) % 6, rr.right, 6):
                if rr.x <= gx2 < rr.right:
                    surf.fill(MOSS, (gx2, rr.y - 2, 1, 2))
            for sx in range(rr.x - (rr.x + cx) % 23, rr.right, 23):
                if rr.x <= sx < rr.right - 4:
                    surf.fill((56, 40, 52), (sx, rr.y + 12, 4, 2))
                    surf.fill((20, 14, 24), (sx + 9, rr.y + 26, 3, 2))
            if rr.x > -5:
                surf.fill((16, 10, 20), (rr.x, rr.y, 2, rr.h))
            if rr.right < W + 5:
                surf.fill((16, 10, 20), (rr.right - 2, rr.y, 2, rr.h))
        for o in self.obstacles:
            if o.alive and -60 < o.x - cx < W + 60:
                self.draw_obstacle(surf, o, cx)
        self.draw_list(surf, self.pickups)
        # cursed mist chasing from the left
        m = 30 + int(self.mist * 50) + int(math.sin(self.time * 3) * 4)
        mist = pygame.Surface((m + 30, H), pygame.SRCALPHA)
        for i in range(m + 30):
            a = int(200 * max(0, 1 - i / (m + 30)) ** 1.5)
            mist.fill((40, 14, 44, a), (i, 0, 1, H))
        surf.blit(mist, (0, 0))
        self.player.draw(surf, cx, cy)
        for x, y, ln in self.lines:
            surf.fill((180, 170, 210), (int(x), int(y), ln, 1))
        surf.blit(self.ferns, (-int(cx * 1.4) % (W * 2) - W * 2, H - 40))
        surf.blit(self.ferns, (-int(cx * 1.4) % (W * 2), H - 40))

    def draw_obstacle(self, surf, o, cx):
        x, y = int(o.x) - cx, int(o.y)
        if o.kind == "root":
            draw_root_tangle(surf, x, y, o.w, o.h)
        elif o.kind == "thorns":
            base = y + o.h
            surf.fill((30, 20, 36), (x, base - 5, o.w, 5))
            for i in range(0, o.w - 2, 5):
                h = 9 + (i * 7) % 5
                pygame.draw.polygon(surf, OUTLINE, [(x + i - 1, base), (x + i + 6, base), (x + i + 2, base - h - 1)])
                pygame.draw.polygon(surf, (110, 40, 70), [(x + i, base), (x + i + 5, base), (x + i + 2, base - h)])
                surf.set_at((x + i + 2, base - h + 1), (220, 160, 190))
            for i in range(2, o.w, 6):
                surf.set_at((x + i, base - 6), LILAC)
        elif o.kind == "log":
            # an old gatehouse in the woods, its iron gate jammed just above the ground
            bottom = y + o.h
            draw_portcullis(surf, x, o.w, bottom, GROUND)
            # warning marker under the log
            if int(self.time * 6) % 2 == 0:
                surf.fill(GOLD, (x + 12, bottom + 3, 3, 3))
        elif o.kind == "bat":
            img = art.sprite("bat")[int(o.t * 10) % 2]
            surf.blit(img, (x - 1, y - 1))

    def draw_overlay(self, surf):
        surf.blit(self.vig, (0, 0))
        if self.player.hp <= 2 and int(self.time * 3) % 2 == 0:
            pygame.draw.rect(surf, DRED, (0, 0, W, H), 2)

    def draw_hud_extra(self, surf):
        hud.objective(surf, "목표: " + self.goal)
        bx, by, bw = 120, 42, 240
        hud.bar(surf, bx, by, bw, 4, self.progress(), LAVENDER)
        sk = art.sprite("skull")
        surf.blit(sk, (bx + int(bw * self.progress()) - 3, by - 1))
        font.draw(surf, "EXIT", bx + bw + 6, by - 1, CREAM, 1, OUTLINE)
        mult = self.speed / START_SPEED
        font.draw(surf, f"SPEED x{mult:.1f}", W - 8, 22, GOLD if mult > 1.6 else WHITE, 1, OUTLINE, align="right")
        if self.streak >= 3:
            font.draw(surf, f"STREAK {self.streak}", W - 8, 32, CREAM, 1, OUTLINE, align="right")
