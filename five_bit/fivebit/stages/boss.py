"""STAGE 5 - Demon King's Castle: the final boss.

The Demon King is shielded while he attacks.  Dodge each pattern, then
strike while he is EXHAUSTED.  He gets faster and gains new attacks at
65% and 33% health.
"""
import math
import random
import pygame

from ..settings import (W, H, TILE, CREAM, WHITE, GOLD, RED, DRED, ORANGE, YELLOW, OUTLINE,
                        LAVENDER, MPURPLE, PURPLE, GREY)
from ..core import TileMap, SOLID, ONEWAY, Camera
from ..player import Player
from ..enemies import Bat, Projectile, Pickup
from ..gfx import Background, render_tilemap, vignette
from .. import art, hud, font
from .base import Stage
from .mapgen import Grid

LEGEND = {"#": SOLID, "-": ONEWAY}
FLOOR = 14 * TILE
MAX_HP = 16
CHAIN_CHANCE = 0.0   # phase 3 chaining two attacks without a rest (0 = never)


def build_map():
    g = Grid(30, 17)
    g.rect(0, 14, 29, 16)
    g.rect(0, 0, 0, 16)
    g.rect(29, 0, 29, 16)
    g.hline(3, 7, 10)
    g.hline(22, 26, 10)
    return g.rows()


class Wave:
    def __init__(self, x, d, speed):
        self.x, self.d, self.speed = x, d, speed
        self.alive = True
        self.t = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x) - 5, FLOOR - 12, 10, 12)


class Pillar:
    def __init__(self, x, delay):
        self.x = x
        self.t = -delay
        self.alive = True

    @property
    def active(self):
        return 0.0 <= self.t <= 0.5

    @property
    def rect(self):
        k = min(1.0, self.t / 0.12) if self.t >= 0 else 0
        h = int(FLOOR * k)
        return pygame.Rect(int(self.x) - 7, FLOOR - h, 14, h)


class DemonKing:
    def __init__(self, x):
        self.x = float(x)
        self.y = -80.0           # feet position
        self.vy = 0.0
        self.vx = 0.0
        self.w, self.h = 28, 46
        self.hp = MAX_HP
        self.phase = 1
        self.state = "intro"
        self.t = 0.0
        self.facing = -1
        self.flash = 0.0
        self.last_swing = -1
        self.anim = 0.0
        self.plan = []
        self.combo_chain = 0
        self.dash_dir = 1
        self.volleys = 0
        self.target_x = x
        self.history = []

    @property
    def rect(self):
        if self.state in ("dash",):
            return pygame.Rect(int(self.x - 16), int(self.y - 30), 32, 30)
        if self.state == "tired":
            return pygame.Rect(int(self.x - 14), int(self.y - 34), 28, 34)
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), self.w, self.h)

    @property
    def vulnerable(self):
        return self.state == "tired"

    @property
    def speed_mult(self):
        return {1: 1.0, 2: 1.1, 3: 1.2}[self.phase]

    def pose(self):
        s = self.state
        if s in ("orbs_charge", "orbs_fire", "summon", "pillars", "meteor"):
            return "cast"
        if s in ("dash_prep",):
            return "crouch"
        if s == "dash":
            return "crouch"
        if s in ("slam_up", "slam_hover", "slam_down"):
            return "slam"
        if s in ("tired",):
            return "tired"
        if s in ("roar", "intro_roar", "dying"):
            return "roar"
        return "idle"


class BossStage(Stage):
    number = 5
    name = "DEMON KING'S CASTLE"
    goal = "마왕 쓰러뜨리기"
    music = "boss"
    tip = "공격을 피하다가 마왕이 지쳐서 멈추면 SPACE로 공격하세요."

    def __init__(self, session, audio, options):
        super().__init__(session, audio, options)
        self.tmap = TileMap(build_map(), LEGEND)
        self.static = render_tilemap(self.tmap, "boss", 31)
        self.bg = Background("boss")
        self.vig = vignette(150)
        self.player = Player(4 * TILE, FLOOR - 16, audio)
        self.player.facing = 1
        self.boss = DemonKing(W * 0.7)
        self.camera = Camera(W, self.tmap.ph)
        self.camera.x, self.camera.y = 0, 0
        self.camera.clamp()
        self.waves = []
        self.pillars = []
        self.warnings = []  # (x, timer, width) floor warnings
        self.dash_line = 0.0
        self.shadow_x = None
        self.dying_t = 0.0
        self.rage = 0.0
        self.braziers = [(60, FLOOR - 1), (W - 60, FLOOR - 1)]
        self.rng = random.Random()

    # -- boss brain ----------------------------------------------------------
    def choose_attack(self):
        b = self.boss
        options = ["orbs", "dash", "slam"]
        if b.phase >= 2:
            options += ["pillars", "summon"]
        if b.phase >= 3:
            options += ["meteor", "pillars"]
        # avoid repeating the same attack twice in a row
        if b.history:
            options = [o for o in options if o != b.history[-1]] or options
        if any(isinstance(e, Bat) and e.alive for e in self.enemies):
            options = [o for o in options if o != "summon"] or options
        a = self.rng.choice(options)
        b.history.append(a)
        return a

    def start(self, state):
        self.boss.state = state
        self.boss.t = 0.0

    def begin_attack(self, a):
        b = self.boss
        sm = b.speed_mult
        if a == "orbs":
            b.volleys = 1 if b.phase < 3 else 2
            self.start("orbs_charge")
            self.audio.play("warn")
        elif a == "dash":
            self.start("dash_prep")
            b.dash_dir = 1 if self.player.body.cx > b.x else -1
            b.facing = b.dash_dir
            self.audio.play("warn")
        elif a == "slam":
            self.start("slam_up")
            b.vy = -520
        elif a == "pillars":
            self.start("pillars")
            n = 3 if b.phase == 2 else 4
            xs = [self.player.body.cx]
            while len(xs) < n:
                x = self.rng.uniform(30, W - 30)
                if all(abs(x - o) > 34 for o in xs):
                    xs.append(x)
            for i, x in enumerate(xs):
                d = 1.25 / sm + (i * 0.25 if b.phase == 3 else 0)
                self.pillars.append(Pillar(x, d))
            self.audio.play("warn")
        elif a == "summon":
            self.start("summon")
        elif a == "meteor":
            self.start("meteor")

    def to_tired(self):
        b = self.boss
        if b.phase == 3 and b.combo_chain == 0 and self.rng.random() < CHAIN_CHANCE:
            b.combo_chain = 1
            self.begin_attack(self.choose_attack())
            return
        b.combo_chain = 0
        self.start("tired")
        self.fx.text(b.x, b.y - 66, "공격 기회!", GOLD, 1.0)
        self.audio.play("select")

    def update_boss(self, dt):
        b = self.boss
        p = self.player.body
        b.t += dt
        b.anim += dt
        b.flash = max(0.0, b.flash - dt)
        sm = b.speed_mult
        st = b.state
        if st not in ("dash", "dash_prep", "slam_up", "slam_hover", "slam_down") and b.state != "dying":
            b.facing = 1 if p.cx > b.x else -1

        if st == "intro":
            b.vy += 900 * dt
            b.y += b.vy * dt
            if b.y >= FLOOR:
                b.y = FLOOR
                b.vy = 0
                self.shake(6)
                self.audio.play("boom")
                self.spawn_waves(b.x, 0)
                self.fx.spray(b.x, FLOOR, [GREY, LAVENDER], 20, (-120, 120), (-160, -40), 0.6, 400)
                self.start("intro_roar")
                self.audio.play("roar")
        elif st == "intro_roar":
            if b.t < 1.2 and int(b.t * 10) % 2 == 0:
                self.shake(3)
            if b.t > 1.0:
                self.show_banner("THE DEMON KING", "마왕이 멈췄을 때만 공격이 통합니다", 2.2)
                self.start("idle")
        elif st == "idle":
            # drift toward a comfortable distance from the knight
            want = p.cx - b.facing * 110
            want = max(50, min(W - 50, want))
            b.x += max(-60 * sm * dt, min(60 * sm * dt, (want - b.x) * dt * 2))
            if b.t > 1.3 / sm:
                self.begin_attack(self.choose_attack())
        elif st == "orbs_charge":
            if b.t > 0.85 / sm:
                self.start("orbs_fire")
                n = {1: 3, 2: 3, 3: 4}[b.phase]
                spread = 0.22 if n > 3 else 0.3
                hx, hy = b.x + b.facing * 18, b.y - 56
                ang = math.atan2(p.cy - hy, p.cx - hx)
                for i in range(n):
                    a = ang + (i - (n - 1) / 2) * spread
                    sp = 95 * sm
                    self.projectiles.append(Projectile(hx, hy, math.cos(a) * sp, math.sin(a) * sp, "orb", 5.0, r=5))
                self.audio.play("shoot")
        elif st == "orbs_fire":
            if b.t > 0.5:
                b.volleys -= 1
                if b.volleys > 0:
                    self.start("orbs_charge")
                else:
                    self.to_tired()
        elif st == "dash_prep":
            self.dash_line = b.t
            if b.t > 1.05 / sm:
                self.start("dash")
                self.audio.play("slide")
        elif st == "dash":
            b.x += b.dash_dir * 320 * sm * dt
            if int(b.t * 30) % 2 == 0:
                self.fx.spray(b.x - b.dash_dir * 14, FLOOR - 4, [DRED, PURPLE], 2, (-30, 30), (-40, -10), 0.4, 50)
            if (b.dash_dir > 0 and b.x > W - 40) or (b.dash_dir < 0 and b.x < 40):
                b.x = max(40, min(W - 40, b.x))
                self.shake(4)
                self.audio.play("boom")
                if b.phase >= 2:
                    self.spawn_waves(b.x, -b.dash_dir)
                self.to_tired()
        elif st == "slam_up":
            b.vy = min(-380.0, b.vy - 600 * dt)  # keep rising until off-screen
            b.y += b.vy * dt
            if b.y < -40:
                self.start("slam_hover")
                b.y = -60
                self.shadow_x = b.x
        elif st == "slam_hover":
            if b.t < 0.7:   # tracks the knight, then the shadow stops so you can step away
                self.shadow_x += (p.cx - self.shadow_x) * min(1, dt * 3)
            if b.t > 1.25 / sm:
                b.x = self.shadow_x
                self.start("slam_down")
                b.vy = 200
        elif st == "slam_down":
            b.vy += 2200 * dt
            b.y += b.vy * dt
            if b.y >= FLOOR:
                b.y = FLOOR
                b.vy = 0
                self.shadow_x = None
                self.shake(7)
                self.audio.play("boom")
                self.spawn_waves(b.x, 0)
                self.fx.spray(b.x, FLOOR, [GREY, LAVENDER, CREAM], 24, (-140, 140), (-200, -40), 0.6, 400)
                self.to_tired()
        elif st == "pillars":
            if b.t > 1.9 + (0.8 if b.phase == 3 else 0):
                self.to_tired()
        elif st == "summon":
            if 0.5 < b.t and not getattr(self, "_summoned", False):
                self._summoned = True
                n = 1 if b.phase == 2 else 2
                for i in range(n):
                    bat = Bat(0, 0)
                    bat.body.x = b.x + (i - 1) * 30
                    bat.body.y = b.y - 70
                    bat.state = "fly"
                    bat.counted = False
                    self.enemies.append(bat)
                    self.fx.burst(bat.body.cx, bat.body.cy, [PURPLE, LAVENDER], 10, 60, 0.4)
                self.audio.play("roar")
            if b.t > 1.2:
                self._summoned = False
                self.to_tired()
        elif st == "meteor":
            if int(b.t * 4) != int((b.t - dt) * 4) and b.t < 2.2:
                x = self.rng.uniform(20, W - 20) if self.rng.random() < 0.85 else p.cx
                self.warnings.append([x, 1.0, 12])
                m = Projectile(x, -20 - 1.0 * 220, 0, 220, "meteor", 3.0, r=5)
                self.projectiles.append(m)
            if b.t > 2.8:
                self.to_tired()
        elif st == "tired":
            dur = {1: 2.6, 2: 2.3, 3: 2.0}[b.phase]
            if b.t > dur:
                self.start("idle")
        elif st == "roar":
            if int(b.t * 12) % 2 == 0:
                self.shake(3)
            if b.t > 1.2:
                self.start("idle")
        elif st == "dying":
            self.dying_t += dt
            if int(self.dying_t * 10) != int((self.dying_t - dt) * 10):
                ex = b.x + self.rng.uniform(-24, 24)
                ey = b.y - self.rng.uniform(0, 56)
                self.fx.burst(ex, ey, [RED, ORANGE, YELLOW, WHITE, LAVENDER], 14, 140, 0.6, 50, (1, 3))
                self.fx.ring(ex, ey, CREAM, 2, 18, 0.3)
                self.audio.play("boom")
                self.shake(4)
            if self.dying_t > 3.2:
                self.flash = 0.6
                self.complete()

        # contact damage
        if b.state not in ("tired", "dying", "slam_hover", "intro_roar") and not self.player.dead:
            if self.player.hurtbox.colliderect(b.rect.inflate(-6, -4)):
                if self.player.hurt(1, b.x, 200):
                    self.on_player_hurt()

    def spawn_waves(self, x, only_dir):
        sp = 160 * self.boss.speed_mult
        for d in (-1, 1):
            if only_dir and d != only_dir:
                continue
            self.waves.append(Wave(x + d * 12, d, sp))

    def hit_boss(self):
        p = self.player
        b = self.boss
        box = p.attack_box()
        if box is None or b.last_swing == p.swing_id or b.state in ("dying", "intro", "slam_hover", "slam_up"):
            return
        if not box.colliderect(b.rect):
            return
        b.last_swing = p.swing_id
        if b.vulnerable:
            b.hp -= p.damage()
            b.flash = 0.1
            self.hitstop = 0.06
            self.shake(3)
            self.audio.play("hit")
            hx = b.x - p.facing * 8
            self.fx.burst(hx, b.y - 24, [WHITE, CREAM, RED], 10, 120, 0.4)
            self.add_score(50 * p.damage(), b.x, b.y - 60)
            if b.hp <= 0:
                b.hp = 0
                self.start("dying")
                self.audio.play("roar")
                self.add_score(5000)
                self.projectiles.clear()
                self.pillars.clear()
                self.waves.clear()
                for e in self.enemies:
                    e.alive = False
                    e.remove = True
                self.player.locked = True
            elif b.phase == 1 and b.hp <= MAX_HP * 0.65:
                self.phase_up(2)
            elif b.phase == 2 and b.hp <= MAX_HP * 0.33:
                self.phase_up(3)
        else:
            self.audio.play("clank")
            self.fx.spray(box.centerx, box.centery, [WHITE, CREAM, LAVENDER], 6, (-60, 60), (-80, 0), 0.3, 200)
            self.fx.ring(b.x, b.y - 26, LAVENDER, 18, 28, 0.2)
            p.body.vx = -p.facing * 140

    def phase_up(self, n):
        b = self.boss
        b.phase = n
        self.start("roar")
        self.audio.play("roar")
        self.projectiles.clear()
        self.rage = 1.0
        if n == 2:
            self.show_banner("PHASE 2", "하트를 주우세요! 공격이 조금 빨라집니다", 2.2)
        else:
            self.show_banner("FINAL PHASE", "하트를 주우세요! 조금만 더!", 2.2)
        # shockwave pushes the knight away
        pb = self.player.body
        pb.vx = (1 if pb.cx > b.x else -1) * 220
        pb.vy = -200
        self.fx.ring(b.x, b.y - 26, RED, 4, 80, 0.5)
        # a heart drops from above at every new phase
        hx = 60 if b.x > W / 2 else W - 60
        self.pickups.append(Pickup(hx, 40, "heart"))

    # -- frame ---------------------------------------------------------------
    def step(self, dt, inp):
        p = self.player
        self.bg.update(dt)
        self.rage = max(0.0, self.rage - dt * 0.5)
        p.update(dt, inp, self.tmap, self.solids)
        if p.landed:
            self.fx.dust(p.body.cx, p.body.bottom)
        self.update_boss(dt)
        self.hit_boss()
        hb = p.hurtbox
        for wv in self.waves:
            wv.t += dt
            wv.x += wv.d * wv.speed * dt
            if wv.x < 8 or wv.x > W - 8:
                wv.alive = False
            if hb.colliderect(wv.rect):
                if p.hurt(1, wv.x):
                    self.on_player_hurt()
        self.waves = [w for w in self.waves if w.alive]
        for pl in self.pillars:
            pl.t += dt
            if pl.t > 0.6:
                pl.alive = False
            if pl.t >= 0 and pl.t - dt < 0:
                self.audio.play("boom")
                self.shake(2)
            if pl.active and hb.colliderect(pl.rect):
                if p.hurt(1, pl.x):
                    self.on_player_hurt()
        self.pillars = [pl for pl in self.pillars if pl.alive]
        for wn in self.warnings:
            wn[1] -= dt
        self.warnings = [w for w in self.warnings if w[1] > 0]
        for pr in self.projectiles:
            if pr.kind == "meteor" and pr.y >= FLOOR - 4:
                pr.alive = False
                self.fx.burst(pr.x, FLOOR - 2, [ORANGE, YELLOW, RED], 10, 100, 0.4)
        self.update_objects(dt)
        self.resolve_combat()

    # -- drawing -------------------------------------------------------------
    def draw_world(self, surf):
        cx, cy = self.camera.ix, self.camera.iy
        self.bg.draw(surf, cx, cy)
        if self.boss.phase >= 2 or self.rage > 0:
            tint = pygame.Surface((W, H), pygame.SRCALPHA)
            a = (25 if self.boss.phase == 2 else 45) + int(self.rage * 60)
            tint.fill((160, 20, 40, min(120, a)))
            surf.blit(tint, (0, 0))
        surf.blit(self.static, (-cx, -cy))
        # braziers
        for i, (x, y) in enumerate(self.braziers):
            pygame.draw.rect(surf, OUTLINE, (x - 7, y - 12, 14, 12))
            pygame.draw.rect(surf, GOLD, (x - 6, y - 11, 12, 2))
            pygame.draw.rect(surf, (60, 40, 30), (x - 5, y - 9, 10, 8))
            fl = [8, 10, 7, 11][int(self.time * 8 + i) % 4]
            col = RED if self.boss.phase >= 3 else ORANGE
            pygame.draw.polygon(surf, col, [(x - 6, y - 12), (x + 6, y - 12), (x, y - 12 - fl)])
            pygame.draw.polygon(surf, YELLOW, [(x - 3, y - 12), (x + 3, y - 12), (x, y - 12 - fl // 2)])
        b = self.boss
        # floor warnings
        for pl in self.pillars:
            if pl.t < 0:
                k = int(self.time * 16) % 2
                pygame.draw.rect(surf, RED if k else ORANGE, (int(pl.x) - 8, FLOOR - 2, 16, 2))
                pygame.draw.rect(surf, DRED, (int(pl.x) - 1, FLOOR - 40, 2, 38))
            elif pl.active:
                r = pl.rect
                pygame.draw.rect(surf, OUTLINE, r.inflate(2, 0))
                pygame.draw.rect(surf, MPURPLE, r)
                pygame.draw.rect(surf, LAVENDER, (r.x + 3, r.y, 4, r.h))
                pygame.draw.rect(surf, CREAM, (r.x + 5, r.y, 1, r.h))
        for x, t, w in self.warnings:
            if int(t * 14) % 2 == 0:
                pygame.draw.rect(surf, RED, (int(x) - 6, FLOOR - 2, 12, 2))
        if b.state == "dash_prep":
            if int(self.time * 16) % 2 == 0:
                y = FLOOR - 16
                x0, x1 = (b.x, W - 16) if b.dash_dir > 0 else (16, b.x)
                pygame.draw.line(surf, RED, (x0, y), (x1, y))
        if self.shadow_x is not None:
            sw = 24 + int(self.boss.t * 20) % 8
            pygame.draw.ellipse(surf, (10, 4, 12), (int(self.shadow_x) - sw, FLOOR - 4, sw * 2, 7))
            col = RED if int(self.time * 12) % 2 else ORANGE
            pygame.draw.ellipse(surf, col, (int(self.shadow_x) - sw, FLOOR - 4, sw * 2, 7), 1)
            pygame.draw.polygon(surf, col, [(int(self.shadow_x) - 4, FLOOR - 26), (int(self.shadow_x) + 4, FLOOR - 26), (int(self.shadow_x), FLOOR - 18)])
        for wv in self.waves:
            r = wv.rect
            h = 12 + int(math.sin(wv.t * 30) * 2)
            pygame.draw.polygon(surf, OUTLINE, [(r.x - 1, FLOOR), (r.centerx, FLOOR - h - 1), (r.right + 1, FLOOR)])
            pygame.draw.polygon(surf, LAVENDER, [(r.x, FLOOR), (r.centerx, FLOOR - h), (r.right, FLOOR)])
            pygame.draw.line(surf, CREAM, (r.centerx, FLOOR - h + 2), (r.centerx, FLOOR - 1))
        self.draw_boss(surf)
        self.draw_list(surf, self.pickups)
        self.draw_list(surf, self.enemies)
        self.player.draw(surf, cx, cy)
        self.draw_list(surf, self.projectiles)

    def draw_boss(self, surf):
        b = self.boss
        if b.state == "dying" and int(self.dying_t * 14) % 2 == 0:
            return
        eye = YELLOW if b.vulnerable else RED
        img = art.demon_king_frame(b.pose(), b.anim, eye)
        if b.facing > 0:
            img = art.flipped(img)
        if b.flash > 0:
            img = art.tinted(img, WHITE)
        x = int(b.x - img.get_width() / 2)
        y = int(b.y - img.get_height())
        if b.state == "dash":
            for i in range(1, 4):
                ghost = img.copy()
                ghost.set_alpha(90 - i * 25)
                surf.blit(ghost, (x - b.dash_dir * i * 10, y))
        # shield aura while he is attacking
        if not b.vulnerable and b.state not in ("dying", "intro", "slam_hover", "slam_up"):
            k = int(self.time * 10) % 2
            r = b.rect.inflate(14, 10)
            aura = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.ellipse(aura, (120, 90, 200, 40 + k * 20), aura.get_rect())
            pygame.draw.ellipse(aura, (190, 170, 240, 110), aura.get_rect(), 1)
            surf.blit(aura, r.topleft)
        surf.blit(img, (x, y))
        if b.vulnerable and int(self.time * 6) % 2 == 0:
            font.draw(surf, "!", int(b.x), y - 12, GOLD, 2, OUTLINE, align="center")

    def draw_overlay(self, surf):
        surf.blit(self.vig, (0, 0))

    def draw_hud_extra(self, surf):
        hud.objective(surf, "목표: 마왕 쓰러뜨리기")
        b = self.boss
        if b.state not in ("intro",):
            bw = 260
            bx = W // 2 - bw // 2
            by = H - 18
            font.draw(surf, "DEMON KING", bx, by - 10, CREAM, 1, OUTLINE)
            font.draw(surf, ["", "I", "II", "III"][b.phase], bx + bw, by - 10, RED, 1, OUTLINE, align="right")
            hud.bar(surf, bx, by, bw, 6, b.hp / MAX_HP, RED if b.phase < 3 else ORANGE, (40, 10, 20))
            for f in (0.65, 0.33):
                surf.fill(OUTLINE, (bx + int(bw * f), by, 1, 6))
            if b.vulnerable:
                font.draw(surf, "지금 공격하세요!", W // 2, by - 22, GOLD, 1, OUTLINE, align="center")
