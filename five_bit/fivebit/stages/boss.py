"""STAGE 5 - Demon King's Castle: the final boss, seen from behind the knight.

Every other stage is a side view; here the camera sits behind the skull knight
and the giant Demon King faces the player across a throne-room floor drawn in
perspective.  It is still flat 2D: depth is faked with scale and position.

Each attack has one way out:
    magic orbs        step aside (or slash them)
    slam shockwave    W  jump
    flame breath      S  duck
    charge            move to the other side
    dark pillars      (phase 2+) step off the warning circles
    meteors           (phase 3) step off the shadows
After every attack the king is EXHAUSTED and kneels: stand under him and
press SPACE.  He gets a little faster at 65% and 33% health, and a heart
drops each time.
"""
import math
import random
import pygame

from ..settings import (W, H, CREAM, WHITE, GOLD, RED, DRED, ORANGE, YELLOW, OUTLINE,
                        LAVENDER, MPURPLE, PURPLE, GREY)
from ..player import Player
from ..gfx import Background, vignette
from .. import art, hud, font, boss_art
from .base import Stage

MAX_HP = 16
CHAIN_CHANCE = 0.0   # phase 3 chaining two attacks without a rest (0 = never)

HORIZON = 152        # the king's feet (depth z = 0)
PLANE = 236          # the knight's feet (depth z = 1)
KX_MIN, KX_MAX = 76, W - 76
BOSS_SCALE = 1.6
FLOAT_DROP = 40          # the king hovers in front of the horizon, looming over the hall
STAND_H, DUCK_H = 34, 16   # knight body height in pixels (standing / ducking)
REACH = 62                 # how far from under the king a slash still lands
LANE = 120                 # charge lanes: centre +- LANE

ATTACKS = ["orbs", "slam", "breath", "charge", "pillars", "meteor"]
HINTS = {"slam": "뛰어! (W)", "breath": "숙여, 머리 타겠어 (S)", "charge": "정면은 안 돼!",
         "pillars": "빨간 원은 밟지 말고", "meteor": "그림자 밑은 위험해", "orbs": "옆으로, 옆으로"}


def depth_scale(z):
    return 0.35 + 0.65 * z


def project(px, z, height=0.0):
    """Screen point of something at plane-x px, depth z (0 king .. 1 knight), height above floor."""
    s = depth_scale(z)
    x = W / 2 + (px - W / 2) * s
    y = HORIZON + (PLANE - HORIZON) * z - height * s
    return x, y


class Orb:
    """Magic ball thrown from the king's hand toward a spot on the knight's line."""

    def __init__(self, sx, sy, px, dur):
        self.sx, self.sy, self.px, self.dur = sx, sy, px, dur
        self.t = 0.0
        self.alive = True
        self.checked = False

    @property
    def z(self):
        return min(1.15, self.t / self.dur)

    def pos(self):
        z = self.z
        e = min(1.0, z * z)                 # accelerates toward the camera
        tx, ty = project(self.px, min(z, 1.0), 20)
        if z > 1:
            ty += (z - 1) * 120
        return self.sx + (tx - self.sx) * e, self.sy + (ty - self.sy) * e


class Wave:
    """A shock ring sliding along the floor toward the knight."""

    def __init__(self, dur, delay=0.0):
        self.dur = dur
        self.t = -delay
        self.alive = True
        self.checked = False

    @property
    def z(self):
        return max(0.0, self.t / self.dur)


class Breath:
    """Blue flame breath sweeping at head height from one side of the floor to the other."""

    def __init__(self, d):
        self.d = d                     # +1: right -> left,  -1: left -> right
        self.t = 0.0
        self.dur = 0.42
        self.alive = True
        self.hit_done = False

    @property
    def x(self):
        k = min(1.0, self.t / self.dur)
        a, b = (W + 30, -30) if self.d > 0 else (-30, W + 30)
        return a + (b - a) * k


class Pillar:
    def __init__(self, px, delay):
        self.px = px
        self.t = -delay
        self.alive = True

    @property
    def active(self):
        return 0.0 <= self.t <= 0.5


class Meteor:
    def __init__(self, px, fall):
        self.px = px
        self.fall = fall
        self.t = 0.0
        self.alive = True


class Heart:
    def __init__(self, px):
        self.px = px
        self.h = 150.0
        self.vy = 0.0
        self.alive = True
        self.t = 0.0


class Knight:
    """Back-view knight: moves left/right, jumps, ducks and slashes upward."""
    COMBO = [(0.24, 1), (0.24, 1), (0.36, 2)]   # (duration, damage); 3rd hit is double

    def __init__(self):
        self.x = W / 2
        self.air = 0.0
        self.vy = 0.0
        self.ducking = False
        self.slash_t = -1.0
        self.combo = 0
        self.since_slash = 9.0
        self.swing_id = 0
        self.walk = 0.0
        self.moving = False

    @property
    def on_ground(self):
        return self.air <= 0.0

    @property
    def slashing(self):
        return self.slash_t >= 0

    def slash_active(self):
        if not self.slashing:
            return False
        dur = self.COMBO[self.combo][0]
        return dur * 0.2 <= self.slash_t <= dur * 0.75

    def body_span(self):
        """(bottom, top) heights above the floor."""
        h = DUCK_H if self.ducking else STAND_H
        return self.air, self.air + h


class DemonKing:
    def __init__(self):
        self.x = W / 2.0          # screen x of his feet
        self.lift = -220.0         # vertical offset (negative = in the air)
        self.z = 0.0               # how far he has come toward the camera
        self.vy = 0.0
        self.hp = MAX_HP
        self.phase = 1
        self.state = "intro"
        self.t = 0.0
        self.flash = 0.0
        self.anim = 0.0
        self.combo_chain = 0
        self.history = []
        self.side = 1
        self.volleys = 0
        self.last_swing = -1

    @property
    def vulnerable(self):
        return self.state == "tired"

    @property
    def speed_mult(self):
        return {1: 1.0, 2: 1.1, 3: 1.2}[self.phase]

    def pose(self):
        s = self.state
        if s in ("orbs_charge", "orbs_fire", "pillars", "meteor"):
            return "cast"
        if s in ("charge_prep", "charge", "charge_back"):
            return "crouch"
        if s in ("slam_up", "slam_down"):
            return "slam"
        if s in ("breath_prep", "breath"):
            return "breath"
        if s == "tired":
            return "tired"
        if s in ("roar", "intro_roar", "dying"):
            return "roar"
        return "idle"


class BossStage(Stage):
    number = 5
    name = "THE THRONE"
    goal = "마왕 쓰러뜨리기 (어쩌다 보니)"
    music = "boss"
    tip = "A/D 피하기, W 점프, S 숙이기, 마왕이 무릎 꿇으면 아래로 가서 SPACE 공격"

    def __init__(self, session, audio, options):
        super().__init__(session, audio, options)
        self.bg = Background("boss")
        self.vig = vignette(150)
        self.floor = self._make_floor()
        self.player = Player(0, 0, audio)   # keeps HP, hits taken and invulnerability
        self.knight = Knight()
        self.boss = DemonKing()
        self.orbs, self.waves, self.breaths = [], [], []
        self.pillars, self.meteors, self.hearts = [], [], []
        self.dying_t = 0.0
        self.rage = 0.0
        self.hint = None             # [text, timer] shown above the knight
        self.message_top = True      # keep message boxes clear of the knight
        self.show_title = False      # the big king fills the top of the screen
        self.boss_flip = False       # the sprite looks left; mirrored it looks right
        self.charge_hit = False
        self.rng = random.Random()

    # -- art -----------------------------------------------------------------
    def _make_floor(self):
        """The throne-room floor in perspective (drawn once)."""
        top = HORIZON - 8
        surf = pygame.Surface((W, H - top), pygame.SRCALPHA)
        far_l, far_r = project(KX_MIN - 70, 0)[0], project(KX_MAX + 70, 0)[0]
        poly = [(far_l, 0), (far_r, 0), (W + 60, H - top), (-60, H - top)]
        pygame.draw.polygon(surf, (26, 18, 40), poly)
        line = (40, 30, 62)
        for i in range(1, 12):                       # depth bands, denser far away
            z = (i / 11) ** 1.7
            y = project(0, z)[1] - top
            pygame.draw.line(surf, line, (project(KX_MIN - 70, z)[0], y), (project(KX_MAX + 70, z)[0], y))
        for i in range(-6, 7):                       # lines to the vanishing point
            px = W / 2 + i * 48
            (x0, y0), (x1, y1) = project(px, 0), project(px, 1.4)
            pygame.draw.line(surf, line, (x0, y0 - top), (x1, y1 - top))
        carpet = [project(W / 2 - 60, 0), project(W / 2 + 60, 0), project(W / 2 + 60, 1.4), project(W / 2 - 60, 1.4)]
        pygame.draw.polygon(surf, (70, 14, 34), [(x, y - top) for x, y in carpet])
        for side in (-1, 1):
            (x0, y0), (x1, y1) = project(W / 2 + side * 60, 0), project(W / 2 + side * 60, 1.4)
            pygame.draw.line(surf, GOLD, (x0, y0 - top), (x1, y1 - top))
        pygame.draw.line(surf, (70, 56, 104), (far_l, 0), (far_r, 0))
        return surf

    # -- boss brain ----------------------------------------------------------
    def choose_attack(self):
        b = self.boss
        options = ["orbs", "slam", "breath", "charge"]
        if b.phase >= 2:
            options += ["pillars"]
        if b.phase >= 3:
            options += ["meteor"]
        if b.history:
            options = [o for o in options if o != b.history[-1]] or options
        a = self.rng.choice(options)
        # each new phase opens with its new attack so the player always sees it
        new = {2: "pillars", 3: "meteor"}.get(b.phase)
        if new and new not in b.history:
            a = new
        b.history.append(a)
        return a

    def start(self, state):
        self.boss.state = state
        self.boss.t = 0.0

    def begin_attack(self, a):
        b = self.boss
        sm = b.speed_mult
        self.hint = [HINTS[a], 1.6]
        if a == "orbs":
            b.volleys = 1 if b.phase < 3 else 2
            self.start("orbs_charge")
            self.audio.play("warn")
        elif a == "slam":
            self.start("slam_up")
            b.vy = -420
        elif a == "breath":
            b.side = 1 if self.rng.random() < 0.5 else -1
            self.start("breath_prep")
            self.audio.play("warn")
        elif a == "charge":
            b.side = 1 if self.knight.x > W / 2 else -1   # he charges down your side
            self.start("charge_prep")
            self.audio.play("warn")
        elif a == "pillars":
            self.start("pillars")
            n = 3 if b.phase == 2 else 4
            xs = [self.knight.x]
            while len(xs) < n:
                x = self.rng.uniform(KX_MIN, KX_MAX)
                if all(abs(x - o) > 60 for o in xs):
                    xs.append(x)
            for i, x in enumerate(xs):
                self.pillars.append(Pillar(x, 1.25 / sm + (i * 0.25 if b.phase == 3 else 0)))
            self.audio.play("warn")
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
        self.fx.text(self.knight.x, PLANE - 52, "...지쳤나?", GOLD, 1.0)
        self.audio.play("select")

    def update_boss(self, dt):
        b = self.boss
        k = self.knight
        b.t += dt
        b.anim += dt
        b.flash = max(0.0, b.flash - dt)
        sm = b.speed_mult
        st = b.state
        lane = W / 2 + b.side * LANE

        if st == "intro":
            b.vy += 700 * dt
            b.lift = min(0.0, b.lift + b.vy * dt)
            if b.lift >= 0:
                b.vy = 0
                self.shake(6)
                self.audio.play("boom")
                self.fx.spray(b.x, HORIZON, [GREY, LAVENDER], 20, (-120, 120), (-160, -40), 0.6, 400)
                self.start("intro_roar")
                self.audio.play("roar")
        elif st == "intro_roar":
            if b.t < 1.2 and int(b.t * 10) % 2 == 0:
                self.shake(3)
            if b.t > 1.0:
                self.show_banner("THE DEMON KING", "무릎 꿇을 때가 기회야. 아래로 가서 SPACE", 2.4)
                self.start("idle")
        elif st == "idle":
            want = W / 2 + (k.x - W / 2) * 0.45      # drift to roughly face the knight
            b.x += max(-50 * dt, min(50 * dt, (want - b.x) * dt * 2))
            b.z = max(0.0, b.z - dt)
            if b.t > 1.3 / sm:
                self.begin_attack(self.choose_attack())
        elif st == "orbs_charge":
            if b.t > 0.85 / sm:
                self.start("orbs_fire")
                n = {1: 3, 2: 3, 3: 4}[b.phase]
                gap = 90 if n == 3 else 72
                xs = [k.x + (i - (n - 1) / 2) * gap for i in range(n)]
                if b.volleys % 2 == 0:
                    xs = [x + gap / 2 for x in xs]
                hx, hy = self.boss_hand()
                for x in xs:
                    self.orbs.append(Orb(hx, hy, max(KX_MIN - 20, min(KX_MAX + 20, x)), 1.25 / sm))
                self.audio.play("shoot")
        elif st == "orbs_fire":
            if b.t > 0.6:
                if b.volleys > 1:
                    b.volleys -= 1
                    self.start("orbs_charge")
                elif not self.orbs:
                    self.to_tired()
        elif st == "slam_up":
            b.vy -= 300 * dt
            b.lift += b.vy * dt
            if b.lift < -260:
                self.start("slam_down")
                b.vy = 0
        elif st == "slam_down":
            if b.t > 0.5 / sm:
                b.vy += 2400 * dt
                b.lift = min(0.0, b.lift + b.vy * dt)
                if b.lift >= 0:
                    b.vy = 0
                    self.shake(7)
                    self.audio.play("boom")
                    self.fx.spray(b.x, HORIZON, [GREY, LAVENDER, CREAM], 24, (-140, 140), (-200, -40), 0.6, 400)
                    self.waves.append(Wave(1.15 / sm))
                    if b.phase >= 2:
                        self.waves.append(Wave(1.15 / sm, 0.9 / sm))
                    self.start("slam_wait")
        elif st == "slam_wait":
            if not self.waves:
                self.to_tired()
        elif st == "breath_prep":
            b.x += (W / 2 + b.side * 70 - b.x) * min(1, dt * 3)
            if b.t > 0.95 / sm:
                self.breaths.append(Breath(b.side))
                self.audio.play("sizzle")
                self.start("breath")
        elif st == "breath":
            if not self.breaths and b.t > 0.3:
                self.to_tired()
        elif st == "charge_prep":
            b.x += (project(lane, 0)[0] - b.x) * min(1, dt * 3)
            if b.t > 1.0 / sm:
                self.start("charge")
                self.audio.play("roar")
                self.charge_hit = False
        elif st == "charge":
            b.z = min(1.0, b.t / (0.5 / sm))
            b.x = project(lane, b.z)[0]
            if int(b.t * 30) % 2 == 0:
                fx, fy = project(lane, b.z)
                self.fx.spray(fx, fy, [DRED, PURPLE], 3, (-40, 40), (-60, -10), 0.4, 50)
            if b.z >= 0.9 and not self.charge_hit:
                self.charge_hit = True
                if abs(k.x - lane) < 90:
                    self.hurt_knight(b.x)
                self.shake(5)
                self.audio.play("boom")
            if b.z >= 1.0:
                self.start("charge_back")
        elif st == "charge_back":
            b.z = max(0.0, 1.0 - b.t / 0.6)
            b.x = project(lane, b.z)[0]
            if b.z <= 0:
                self.to_tired()
        elif st == "pillars":
            if b.t > 1.9 + (0.8 if b.phase == 3 else 0) and not self.pillars:
                self.to_tired()
        elif st == "meteor":
            if int(b.t * 4) != int((b.t - dt) * 4) and b.t < 2.2:
                x = self.rng.uniform(KX_MIN, KX_MAX) if self.rng.random() < 0.85 else k.x
                self.meteors.append(Meteor(x, 1.0))
            if b.t > 2.4 and not self.meteors:
                self.to_tired()
        elif st == "tired":
            b.z = min(0.25, b.z + dt)      # he staggers toward you
            if b.t > {1: 2.6, 2: 2.3, 3: 2.0}[b.phase]:
                self.start("idle")
        elif st == "roar":
            b.z = max(0.0, b.z - dt)
            if int(b.t * 12) % 2 == 0:
                self.shake(3)
            if b.t > 1.2:
                self.start("idle")
        elif st == "dying":
            self.dying_t += dt
            if int(self.dying_t * 10) != int((self.dying_t - dt) * 10):
                bx, by = self.boss_feet()
                ex = bx + self.rng.uniform(-48, 48)
                ey = by - self.rng.uniform(0, 110)
                self.fx.burst(ex, ey, [RED, ORANGE, YELLOW, WHITE, LAVENDER], 14, 140, 0.6, 50, (1, 3))
                self.fx.ring(ex, ey, CREAM, 2, 18, 0.3)
                self.audio.play("boom")
                self.shake(4)
            if self.dying_t > 3.2:
                self.flash = 0.6
                self.complete()

    def boss_feet(self):
        b = self.boss
        return b.x, project(W / 2, b.z)[1] + FLOAT_DROP + b.lift

    def boss_scale(self):
        return BOSS_SCALE * (1 + 0.45 * self.boss.z)

    def sprite_point(self, px, py):
        """Screen position of a pixel of the king's sprite."""
        fx, fy = self.boss_feet()
        sc = self.boss_scale()
        if self.boss_flip:
            px = 2 * boss_art.CX - px
        return fx + (px - boss_art.CX) * sc, fy - (boss_art.H - py) * sc

    def boss_hand(self):
        return self.sprite_point(*boss_art.hand_points(self.boss.pose())[1])

    def boss_chest(self):
        return self.sprite_point(boss_art.CX, boss_art.HEAD_Y + 30)

    # -- the knight ------------------------------------------------------------
    def update_knight(self, dt, inp):
        k = self.knight
        p = self.player
        p.invuln = max(0.0, p.invuln - dt)
        p.flash = max(0.0, p.flash - dt)
        locked = self.boss.state == "dying" or p.dead
        k.since_slash += dt
        k.ducking = (not locked) and k.on_ground and inp.down("down") and not k.slashing
        mv = 0 if (locked or k.ducking) else inp.axis()
        k.x = max(KX_MIN, min(KX_MAX, k.x + mv * (70 if k.slashing else 175) * dt))
        k.moving = mv != 0
        if k.moving and k.on_ground:
            k.walk += dt
        if not locked and inp.hit("up") and k.on_ground and not k.ducking:
            k.vy = 330
            self.audio.play("jump")
        if not k.on_ground or k.vy > 0:
            k.vy -= 1000 * dt
            k.air = max(0.0, k.air + k.vy * dt)
            if k.air <= 0:
                k.vy = 0
                self.fx.dust(k.x, PLANE)
        if k.slashing:
            k.slash_t += dt
            if k.slash_t > k.COMBO[k.combo][0]:
                k.slash_t = -1.0
                k.since_slash = 0.0
        if not locked and inp.hit("attack") and not k.slashing and not k.ducking:
            k.combo = (k.combo + 1) % 3 if k.since_slash < 0.45 else 0
            k.slash_t = 0.0
            k.swing_id += 1
            self.audio.play("slash3" if k.combo == 2 else "slash")

    def hurt_knight(self, from_x):
        if self.player.hurt(1, from_x):
            self.on_player_hurt()
            return True
        return False

    def on_player_hurt(self):
        self.shake(4)
        self.hitstop = 0.06
        k = self.knight
        self.fx.burst(k.x, PLANE - k.air - 18, [RED, WHITE, CREAM], 10, 100, 0.4)

    def hit_boss(self):
        k = self.knight
        b = self.boss
        if not k.slash_active() or b.last_swing == k.swing_id:
            return
        if b.state in ("dying", "intro", "slam_up", "slam_down", "charge", "charge_back"):
            return
        if abs(k.x - b.x) > REACH:
            return
        b.last_swing = k.swing_id
        dmg = k.COMBO[k.combo][1]
        bx, by = self.boss_feet()
        if not b.vulnerable:
            self.audio.play("clank")
            self.fx.ring(*self.boss_chest(), LAVENDER, 30, 50, 0.2)
            self.fx.spray(k.x, PLANE - 50, [WHITE, CREAM, LAVENDER], 6, (-60, 60), (-80, 0), 0.3, 200)
            return
        b.hp -= dmg
        b.flash = 0.1
        self.hitstop = 0.06
        self.shake(3)
        self.audio.play("hit")
        cx, cy = self.boss_chest()
        self.fx.burst(cx, cy, [WHITE, CREAM, RED], 12, 130, 0.4)
        self.add_score(50 * dmg, cx, cy - 70)
        if b.hp <= 0:
            b.hp = 0
            self.start("dying")
            self.audio.play("roar")
            self.add_score(5000)
            for lst in (self.orbs, self.waves, self.breaths, self.pillars, self.meteors):
                lst.clear()
        elif b.phase == 1 and b.hp <= MAX_HP * 0.65:
            self.phase_up(2)
        elif b.phase == 2 and b.hp <= MAX_HP * 0.33:
            self.phase_up(3)

    def phase_up(self, n):
        b = self.boss
        b.phase = n
        self.start("roar")
        self.audio.play("roar")
        self.orbs.clear()
        self.rage = 1.0
        if n == 2:
            self.show_banner("PHASE 2", "하트는 챙기고... 저쪽도 화났네", 2.2)
        else:
            self.show_banner("FINAL PHASE", "조금만 버티면 돼. 아마도", 2.2)
        bx, by = self.boss_feet()
        self.fx.ring(*self.boss_chest(), RED, 4, 90, 0.5)
        # a heart drops on the side away from the knight
        self.hearts.append(Heart(KX_MIN + 30 if self.knight.x > W / 2 else KX_MAX - 30))

    # -- frame ---------------------------------------------------------------
    def step(self, dt, inp):
        self.bg.update(dt)
        dx = self.knight.x - self.boss.x       # the king turns to glare at the knight
        if abs(dx) > 24 and self.boss.state not in ("charge", "dying"):
            self.boss_flip = dx > 0
        self.rage = max(0.0, self.rage - dt * 0.5)
        if self.hint:
            self.hint[1] -= dt
            if self.hint[1] <= 0:
                self.hint = None
        self.update_knight(dt, inp)
        self.update_boss(dt)
        self.hit_boss()
        self.update_attacks(dt)

    def update_attacks(self, dt):
        k = self.knight
        lo, hi = k.body_span()
        for o in self.orbs:
            o.t += dt
            if k.slash_active() and o.z > 0.8 and abs(o.px - k.x) < 30:
                o.alive = False
                x, y = o.pos()
                self.fx.burst(x, y, [LAVENDER, WHITE, CREAM], 8, 70, 0.3)
                self.audio.play("clank")
                self.add_score(10, x, y - 6)
                continue
            if o.z >= 1.0 and not o.checked:
                o.checked = True
                if abs(o.px - k.x) < 16 and lo < 27 and hi > 13:   # orbs fly at chest height
                    o.alive = False
                    self.hurt_knight(o.px)
            if o.z >= 1.15:
                o.alive = False
        self.orbs = [o for o in self.orbs if o.alive]
        for wv in self.waves:
            wv.t += dt
            if wv.z >= 1.0 and not wv.checked:
                wv.checked = True
                if lo < 12:                                          # jump over the ring
                    self.hurt_knight(k.x)
            if wv.z >= 1.2:
                wv.alive = False
        self.waves = [w for w in self.waves if w.alive]
        for c in self.breaths:
            c.t += dt
            if not c.hit_done and abs(c.x - k.x) < 14:
                c.hit_done = True
                if hi > 20:                                          # duck under the flames
                    self.hurt_knight(c.x)
            if c.t > c.dur:
                c.alive = False
        self.breaths = [c for c in self.breaths if c.alive]
        for pl in self.pillars:
            pl.t += dt
            if pl.t >= 0 and pl.t - dt < 0:
                self.audio.play("boom")
                self.shake(2)
            if pl.active and abs(pl.px - k.x) < 16:
                self.hurt_knight(pl.px)
            if pl.t > 0.6:
                pl.alive = False
        self.pillars = [p for p in self.pillars if p.alive]
        for m in self.meteors:
            m.t += dt
            if m.t >= m.fall:
                m.alive = False
                x, y = project(m.px, 1)
                self.fx.burst(x, y - 4, [ORANGE, YELLOW, RED], 12, 110, 0.4)
                self.audio.play("boom")
                if abs(m.px - k.x) < 16 and lo < 24:
                    self.hurt_knight(m.px)
        self.meteors = [m for m in self.meteors if m.alive]
        for h in self.hearts:
            h.t += dt
            if h.h > 0:
                h.vy += 500 * dt
                h.h = max(0.0, h.h - h.vy * dt)
            if h.h < 12 and abs(h.px - k.x) < 18 and lo < 14:
                h.alive = False
                self.player.heal(1)
                x, y = project(h.px, 1)
                self.fx.text(x, y - 30, "+1 HP", RED)
                self.audio.play("pickup")
            if h.t > 12:
                h.alive = False
        self.hearts = [h for h in self.hearts if h.alive]

    # -- drawing -------------------------------------------------------------
    def draw_world(self, surf):
        self.bg.draw(surf, 0, 0)
        b = self.boss
        if b.phase >= 2 or self.rage > 0:
            tint = pygame.Surface((W, H), pygame.SRCALPHA)
            a = (25 if b.phase == 2 else 45) + int(self.rage * 60)
            tint.fill((160, 20, 40, min(120, a)))
            surf.blit(tint, (0, 0))
        surf.blit(self.floor, (0, HORIZON - 8))
        self.draw_side_columns(surf)
        blink = int(self.time * 12) % 2
        for pl in self.pillars:                      # warnings lie on the floor
            if pl.t < 0:
                self.draw_floor_mark(surf, pl.px, RED if blink else ORANGE, 22)
        for m in self.meteors:
            r = int(8 + 14 * min(1.0, m.t / m.fall))
            self.draw_floor_mark(surf, m.px, (10, 4, 12), r, filled=True)
            self.draw_floor_mark(surf, m.px, RED if blink else ORANGE, r)
        if b.state == "charge_prep" and blink:
            lane = W / 2 + b.side * LANE
            pts = [project(lane - 90, 0.15), project(lane + 90, 0.15), project(lane + 90, 1), project(lane - 90, 1)]
            lay = pygame.Surface((W, H), pygame.SRCALPHA)
            pygame.draw.polygon(lay, (200, 30, 50, 70), pts)
            pygame.draw.polygon(lay, (255, 90, 90, 160), pts, 1)
            surf.blit(lay, (0, 0))
        for wv in self.waves:
            if wv.t >= 0:
                self.draw_wave(surf, wv)
        heart = art.sprite("heart")
        for h in self.hearts:
            x, y = project(h.px, 1)
            pygame.draw.ellipse(surf, (10, 4, 12), (int(x) - 6, int(y) - 2, 12, 4))
            if h.t < 9 or int(h.t * 8) % 2 == 0:
                bob = math.sin(h.t * 5) if h.h <= 0 else 0
                surf.blit(heart, (int(x - heart.get_width() / 2), int(y - h.h - heart.get_height() - 2 + bob)))
        if b.z < 0.6:                                # far away: behind the knight
            self.draw_boss(surf)
        for pl in self.pillars:
            if pl.active:
                x, y = project(pl.px, 1)
                k = min(1.0, pl.t / 0.1)
                r = pygame.Rect(int(x) - 10, int(y - 240 * k), 20, int(240 * k))
                pygame.draw.rect(surf, OUTLINE, r.inflate(2, 0))
                pygame.draw.rect(surf, MPURPLE, r)
                pygame.draw.rect(surf, LAVENDER, (r.x + 4, r.y, 5, r.h))
                pygame.draw.rect(surf, CREAM, (r.x + 6, r.y, 1, r.h))
        for o in sorted(self.orbs, key=lambda o: o.z):
            self.draw_orb(surf, o)
        self.draw_knight(surf)
        for c in self.breaths:
            self.draw_breath(surf, c)
        for m in self.meteors:
            k = min(1.0, m.t / m.fall)
            x, y = project(m.px, 1)
            my = y - 260 * (1 - k)
            pygame.draw.line(surf, ORANGE, (x - 6, my - 16), (x, my))
            pygame.draw.circle(surf, OUTLINE, (int(x), int(my)), 7)
            pygame.draw.circle(surf, ORANGE, (int(x), int(my)), 6)
            pygame.draw.circle(surf, YELLOW, (int(x) - 1, int(my) - 1), 3)
        if b.z >= 0.6:                               # charging: in front of everything
            self.draw_boss(surf)

    def draw_side_columns(self, surf):
        for side in (-1, 1):
            for z in (0.0, 0.5, 1.0):
                x, y = project(W / 2 + side * 290, z)
                s = depth_scale(z)
                w, h = int(26 * s), int(230 * s)
                r = pygame.Rect(int(x - w / 2), int(y - h), w, h)
                pygame.draw.rect(surf, OUTLINE, r.inflate(2, 0))
                pygame.draw.rect(surf, (44, 32, 66), r)
                pygame.draw.rect(surf, (62, 48, 90), (r.x + 2, r.y, max(1, w // 4), h))
                if z == 0.5:  # braziers on the middle pair
                    fl = [8, 10, 7, 11][int(self.time * 8 + side) % 4]
                    col = RED if self.boss.phase >= 3 else ORANGE
                    bx, by = int(x), int(y - h - 2)
                    pygame.draw.rect(surf, GOLD, (bx - 7, by, 14, 3))
                    pygame.draw.polygon(surf, col, [(bx - 6, by), (bx + 6, by), (bx, by - fl)])
                    pygame.draw.polygon(surf, YELLOW, [(bx - 3, by), (bx + 3, by), (bx, by - fl // 2)])

    def draw_floor_mark(self, surf, px, col, r, filled=False):
        x, y = project(px, 1)
        rect = pygame.Rect(int(x - r), int(y - r * 0.3), int(r * 2), max(3, int(r * 0.6)))
        pygame.draw.ellipse(surf, col, rect, 0 if filled else 2)

    def draw_wave(self, surf, wv):
        z = min(1.0, wv.z)
        y = project(W / 2, z)[1]
        half = (W / 2 + 40) * depth_scale(z)
        h = int(6 + 14 * z)
        for i, col in enumerate((OUTLINE, MPURPLE, LAVENDER, CREAM)):
            rect = (int(W / 2 - half), int(y - h + i * 2), int(half * 2), max(2, h - i * 3))
            pygame.draw.ellipse(surf, col, rect, 2)

    def draw_orb(self, surf, o):
        x, y = o.pos()
        z = min(1.0, o.z)
        r = max(2, int(7 * depth_scale(z)))
        sx, sy = project(o.px, z)
        pygame.draw.ellipse(surf, (10, 4, 12), (int(sx) - r, int(sy) - 2, r * 2, 4))
        flick = int(o.t * 16) % 2
        pygame.draw.polygon(surf, boss_art.CY3, [(x - r, y), (x + r, y), (x, y - r * 2 - flick * 2)])   # flame tip
        pygame.draw.circle(surf, boss_art.CY4, (int(x), int(y)), r + 1)
        pygame.draw.circle(surf, boss_art.CY2, (int(x), int(y)), r)
        pygame.draw.circle(surf, boss_art.CY1, (int(x) - r // 3, int(y) - r // 3), max(1, r // 2))

    def draw_breath(self, surf, c):
        """A jet of blue spirit fire from the king's mouth to a flame wall at head height."""
        x, y = c.x, PLANE - 28
        mx, my = self.sprite_point(*boss_art.mouth_point("breath"))
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(lay, (*boss_art.CY3, 110), [(mx - 4, my), (mx + 4, my), (x + 14, y + 12), (x - 14, y - 12)])
        pygame.draw.polygon(lay, (*boss_art.CY2, 150), [(mx - 2, my), (mx + 2, my), (x + 6, y + 6), (x - 6, y - 6)])
        surf.blit(lay, (0, 0))
        t = int(self.time * 20)
        for i in range(7):                                         # flame puffs trailing behind
            px = x + c.d * i * 9 + ((t + i * 3) % 5 - 2)
            py = y + ((t * 3 + i * 7) % 11 - 5)
            r = max(2, 9 - i)
            pygame.draw.circle(surf, boss_art.CY4, (int(px), int(py)), r + 1)
            pygame.draw.circle(surf, boss_art.CY3 if i > 2 else boss_art.CY2, (int(px), int(py)), r)
            if i < 3:
                pygame.draw.circle(surf, boss_art.CY1, (int(px), int(py) - 1), max(1, r - 4))

    def draw_boss(self, surf):
        b = self.boss
        if b.state == "dying" and int(self.dying_t * 14) % 2 == 0:
            return
        img = boss_art.frame(b.pose(), b.anim, YELLOW if b.vulnerable else RED, self.boss_flip)
        if b.flash > 0:
            img = art.tinted(img, WHITE)
        sc = self.boss_scale()
        w, h = int(img.get_width() * sc), int(img.get_height() * sc)
        img = pygame.transform.scale(img, (w, h))
        fx, fy = self.boss_feet()
        x, y = int(fx - w / 2), int(fy - h)
        if b.lift > -120:
            pygame.draw.ellipse(surf, (8, 4, 12), (int(fx - w * 0.35), int(fy - b.lift - 6), int(w * 0.7), 12))
        if b.state == "charge":
            for i in range(1, 3):
                ghost = img.copy()
                ghost.set_alpha(80 - i * 25)
                surf.blit(ghost, (x, y - i * 10))
        if not b.vulnerable and b.state not in ("dying", "intro", "slam_up", "slam_down"):
            k = int(self.time * 10) % 2
            r = pygame.Rect(0, 0, int(w * 0.5), int(h * 0.8))
            r.midbottom = (int(fx), int(fy))
            aura = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.ellipse(aura, (120, 90, 200, 40 + k * 20), aura.get_rect())
            pygame.draw.ellipse(aura, (190, 170, 240, 110), aura.get_rect(), 1)
            surf.blit(aura, r.topleft)
        surf.blit(img, (x, y))
        if b.state != "dying" and b.flash <= 0:
            self.draw_eye_glow(surf, YELLOW if b.vulnerable else RED)
        if b.vulnerable and int(self.time * 6) % 2 == 0:
            ey = max(30, int(self.sprite_point(0, boss_art.HEAD_Y - 4)[1]))
            font.draw(surf, "!", int(fx), ey, GOLD, 2, OUTLINE, align="center")

    def draw_eye_glow(self, surf, col):
        """Burning eyes light up the dark: an additive halo around each pupil."""
        b = self.boss
        sc = self.boss_scale()
        pulse = 0.8 + 0.2 * math.sin(self.time * 6)
        r = max(3, int(5 * sc * pulse))
        glow = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        for i in range(r, 0, -1):
            a = int(90 * (1 - i / r) ** 1.5)
            pygame.draw.circle(glow, (col[0] * a // 255, col[1] * a // 255, col[2] * a // 255), (r, r), i)
        for px, py in boss_art.eye_points(b.pose(), b.anim):
            ex, ey = self.sprite_point(px + 0.5, py + 0.5)
            surf.blit(glow, (int(ex) - r, int(ey) - r), special_flags=pygame.BLEND_ADD)

    def draw_knight(self, surf):
        k = self.knight
        p = self.player
        if p.invuln > 0 and int(p.invuln * 14) % 2 == 0 and not p.dead:
            return
        if k.ducking:
            pose = "duck"
        elif not k.on_ground:
            pose = "jump"
        elif k.moving:
            pose = "walk1" if int(k.walk * 8) % 2 == 0 else "walk2"
        else:
            pose = "idle"
        img, hand = art.knight_back_frame(pose)
        sc = 2
        big = pygame.transform.scale(img, (img.get_width() * sc, img.get_height() * sc))
        if p.flash > 0:
            big = art.tinted(big, WHITE)
        x = int(k.x - big.get_width() / 2)
        y = int(PLANE - k.air - big.get_height())
        sw = max(8, 16 - int(k.air / 8))
        pygame.draw.ellipse(surf, (8, 4, 12), (int(k.x) - sw, PLANE - 3, sw * 2, 6))
        surf.blit(big, (x, y))
        hx, hy = x + hand[0] * sc, y + hand[1] * sc
        if not k.slashing:
            art.draw_sword(surf, hx, hy, -70 if not k.ducking else -20, 1, 14)
            return
        # overhead slash toward the king
        t = min(1.0, k.slash_t / k.COMBO[k.combo][0])
        a0, a1 = ((-160, -20), (-20, -160), (-170, -10))[k.combo]
        art.draw_sword(surf, hx - 6, hy - 6, a0 + (a1 - a0) * min(1.0, t * 1.6), 1, 16, glow=k.combo == 2)
        if k.slash_active():
            r = 36 if k.combo < 2 else 46
            rect = pygame.Rect(int(k.x - r), int(y - r * 0.9), r * 2, int(r * 1.3))
            pygame.draw.arc(surf, CREAM if k.combo < 2 else GOLD, rect, math.radians(20), math.radians(160), 3)
            pygame.draw.arc(surf, WHITE, rect.inflate(-6, -6), math.radians(30), math.radians(150), 1)

    def draw_overlay(self, surf):
        surf.blit(self.vig, (0, 0))

    def draw_hud_extra(self, surf):
        hud.objective(surf, "목표: 마왕 쓰러뜨리기 (어쩌다 보니)")
        b = self.boss
        k = self.knight
        if b.state != "intro":
            bx, bw, by = 76, W - 76 - 30, H - 11
            font.draw(surf, "DEMON KING", 8, by - 2, CREAM, 1, OUTLINE)
            font.draw(surf, ["", "I", "II", "III"][b.phase], W - 8, by - 2, RED, 1, OUTLINE, align="right")
            hud.bar(surf, bx, by, bw, 5, b.hp / MAX_HP, RED if b.phase < 3 else ORANGE, (40, 10, 20))
            for f in (0.65, 0.33):
                surf.fill(OUTLINE, (bx + int(bw * f), by, 1, 5))
        if b.vulnerable:
            font.draw(surf, "지금 아니면 없어!", W // 2, 48, GOLD, 1, OUTLINE, align="center")
            if abs(k.x - b.x) > REACH and int(self.time * 4) % 2 == 0:   # arrow toward the king
                d = 1 if b.x > k.x else -1
                ax, ay = int(k.x + d * 26), PLANE - 30
                pygame.draw.polygon(surf, GOLD, [(ax, ay - 5), (ax, ay + 5), (ax + d * 7, ay)])
        elif self.hint and b.state != "dying":
            font.draw(surf, self.hint[0], int(k.x), PLANE - 58, GOLD, 1, OUTLINE, align="center")
