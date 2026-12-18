"""The skull knight: movement, jumping, sliding, ladders, sword combos."""
import math
import random

import pygame

from .settings import (RUN_SPEED, RUN_ACCEL, RUN_DECEL, AIR_ACCEL, JUMP_SPEED, JUMP_CUT,
                       COYOTE_TIME, JUMP_BUFFER, SLIDE_SPEED, SLIDE_TIME, INVULN_TIME,
                       PLAYER_MAX_HP, GRAVITY, TILE, WHITE, CREAM, RED)
from .core import Body, move_body, approach, LADDER, ONEWAY, SOLID
from . import art

STAND_H, SLIDE_H, BODY_W = 16, 9, 10

# combo definitions: duration, active window, swing angles, reach, damage
COMBO = [
    dict(dur=0.25, a0=0.04, a1=0.13, start=-115, end=40, reach=22, dmg=1, knock=120, sfx="slash"),
    dict(dur=0.25, a0=0.04, a1=0.13, start=45, end=-95, reach=22, dmg=1, knock=120, sfx="slash"),
    dict(dur=0.40, a0=0.11, a1=0.22, start=-160, end=60, reach=28, dmg=2, knock=230, sfx="slash3"),
]


class Player:
    def __init__(self, x, y, audio=None):
        self.body = Body(x, y, BODY_W, STAND_H)
        self.audio = audio
        self.facing = 1
        self.max_hp = PLAYER_MAX_HP
        self.hp = self.max_hp
        self.attacking = False
        self.attack_t = 0.0
        self.combo = 0
        self.queued = False
        self.attack_cd = 0.0
        self.swing_id = 0
        self.sliding = False
        self.slide_t = 0.0
        self.invuln = 0.0
        self.hurt_t = 0.0
        self.coyote = 0.0
        self.jump_buf = 0.0
        self.anim = 0.0
        self.climbing = False
        self.dead = False
        self.hits_taken = 0
        self.locked = False
        self.flash = 0.0
        self.landed = False
        self.blink_t = 2.0
        self.just_jumped = False
        # purely cosmetic: a skeleton that can't quite hold itself together
        self.idle_t = 0.0          # standing still -> looks around nervously
        self.wobble = 0.0          # wobbles after a hard landing
        self.loose_bones = []      # [x, y, vx, vy, t] bones knocked loose by a hit
        self.rung_dist = 0.0       # climbing distance since the last ladder creak

    # -- helpers -------------------------------------------------------------
    def sfx(self, name):
        if self.audio:
            self.audio.play(name)

    @property
    def rect(self):
        return self.body.rect

    @property
    def hurtbox(self):
        return self.body.rect.inflate(-2, -2)

    def attack_box(self):
        if not self.attacking:
            return None
        c = COMBO[self.combo]
        if not (c["a0"] <= self.attack_t <= c["a1"]):
            return None
        b = self.body
        reach = c["reach"]
        h = 24 if self.combo == 2 else 20
        x = b.cx + (2 if self.facing > 0 else -2 - reach)
        return pygame.Rect(int(x), int(b.y + b.h / 2 - h / 2 - 3), reach, h)

    def damage(self):
        return COMBO[self.combo]["dmg"]

    def knock(self):
        return COMBO[self.combo]["knock"]

    def start_attack(self, idx):
        self.attacking = True
        self.attack_t = 0.0
        self.combo = idx
        self.queued = False
        self.swing_id += 1
        self.sfx(COMBO[idx]["sfx"])
        if self.body.on_ground:
            self.body.vx = self.facing * (40 if idx < 2 else 90)

    def can_stand(self, tmap, solids):
        b = self.body
        test = pygame.Rect(int(b.x), int(b.y + b.h - STAND_H), b.w, STAND_H)
        if tmap is not None:
            for cx, cy, k in tmap.cells(test.x, test.y, test.w, test.h):
                if k == SOLID:
                    return False
        for s in solids:
            if test.colliderect(s):
                return False
        return True

    def hurt(self, dmg, from_x=None, knock=150):
        if self.invuln > 0 or self.dead:
            return False
        self.hp -= dmg
        self.hits_taken += 1
        self.invuln = INVULN_TIME
        self.hurt_t = 0.22
        self.flash = 0.12
        self.attacking = False
        if self.climbing:
            self.climbing = False
        d = -self.facing if from_x is None else (1 if self.body.cx > from_x else -1)
        self.body.vx = d * knock
        self.body.vy = -170
        self.sfx("hurt")
        b = self.body
        self.loose_bones.append([b.cx, b.y + 6, -d * random.uniform(30, 70), -190.0, 0.0])
        if self.hp <= 0:
            self.hp = 0
            self.dead = True
        return True

    def heal(self, n=1):
        self.hp = min(self.max_hp, self.hp + n)

    # -- update --------------------------------------------------------------
    def update(self, dt, inp, tmap=None, solids=(), platforms=(), mode="platform", scroll_speed=0.0):
        b = self.body
        self.anim += dt
        self.invuln = max(0.0, self.invuln - dt)
        self.hurt_t = max(0.0, self.hurt_t - dt)
        self.flash = max(0.0, self.flash - dt)
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.jump_buf = max(0.0, self.jump_buf - dt)
        self.coyote = max(0.0, self.coyote - dt)
        self.blink_t -= dt
        if self.blink_t < -0.12:
            self.blink_t = 2.5 + (self.anim * 7.3) % 2
        self.just_jumped = False
        self.wobble = max(0.0, self.wobble - dt)
        self._update_bones(dt)

        if self.dead:
            b.vx *= 0.9
            move_body(b, dt, tmap, solids, platforms)
            return

        control = not self.locked and self.hurt_t <= 0
        ax = inp.axis() if control else 0

        # -- ladders (prison) ----------------------------------------------
        if tmap is not None and mode == "platform":
            if self._update_ladder(dt, inp, tmap, solids, ax, control):
                return

        # -- attack ---------------------------------------------------------
        if self.attacking:
            self.attack_t += dt
            c = COMBO[self.combo]
            if control and inp.hit("attack") and self.combo < 2 and self.attack_t > 0.06:
                self.queued = True
            if self.attack_t >= c["dur"]:
                if self.queued:
                    self.start_attack(self.combo + 1)
                else:
                    self.attacking = False
                    self.attack_cd = 0.22 if self.combo == 2 else 0.05
        elif control and inp.hit("attack") and self.attack_cd <= 0 and not self.sliding:
            self.start_attack(0)

        # -- slide ------------------------------------------------------------
        if self.sliding:
            self.slide_t -= dt
            if mode == "runner":
                done = self.slide_t <= 0 or (not inp.down("down") and self.slide_t < SLIDE_TIME * 3 - 0.32)
            else:
                done = self.slide_t <= 0
                frac = max(0.0, self.slide_t / SLIDE_TIME)
                b.vx = self.facing * (SLIDE_SPEED * (0.35 + 0.65 * frac))
            if done and self.can_stand(tmap, solids):
                self.sliding = False
                b.set_height(STAND_H)
            elif done and mode == "platform":
                b.vx = self.facing * 60  # keep crawling out from under a ceiling
        elif control and b.on_ground and (inp.hit("down") or (mode == "runner" and inp.down("down"))):
            below = self._ground_kind(tmap)
            if mode == "platform" and below in (ONEWAY, LADDER) and abs(ax) == 0:
                b.drop_timer = 0.22
                b.y += 2
                b.on_ground = False
            else:
                self.sliding = True
                self.attacking = False
                self.slide_t = SLIDE_TIME * (3 if mode == "runner" else 1)
                b.set_height(SLIDE_H)
                if ax:
                    self.facing = ax
                self.sfx("slide")

        # -- horizontal movement -------------------------------------------
        if mode == "runner":
            target = scroll_speed + ax * 75
            b.vx = approach(b.vx, target, 900 * dt)
            self.facing = 1
        elif not self.sliding:
            target = ax * RUN_SPEED
            if self.attacking and b.on_ground:
                target = 0
            if self.hurt_t > 0:
                accel = 300
            elif b.on_ground:
                accel = RUN_ACCEL if ax else RUN_DECEL
                if self.attacking:
                    accel = 500
            else:
                accel = AIR_ACCEL
            b.vx = approach(b.vx, target, accel * dt)
            if ax and not self.attacking:
                self.facing = ax

        # -- jump -----------------------------------------------------------
        if control and inp.hit("up"):
            self.jump_buf = JUMP_BUFFER
        if b.on_ground:
            self.coyote = COYOTE_TIME
        if self.jump_buf > 0 and self.coyote > 0 and control:
            if not self.sliding or self.can_stand(tmap, solids):
                if self.sliding:
                    self.sliding = False
                    b.set_height(STAND_H)
                b.vy = -JUMP_SPEED
                b.on_ground = False
                b.ground_plat = None
                self.coyote = self.jump_buf = 0
                self.just_jumped = True
                self.sfx("jump")
        if inp.up("up") and b.vy < 0:
            b.vy *= JUMP_CUT
        if control and inp.down("down") and not b.on_ground and not self.sliding and b.vy > -50:
            b.vy += GRAVITY * 0.9 * dt  # fast fall

        was_ground = b.on_ground
        fall_speed = b.vy
        move_body(b, dt, tmap, solids, platforms)
        self.landed = b.on_ground and not was_ground
        if self.landed and fall_speed > 330 and mode != "runner":
            self.wobble = 0.32
        still = (b.on_ground and abs(b.vx) < 5 and ax == 0 and not self.attacking
                 and not self.sliding and mode != "runner")
        self.idle_t = self.idle_t + dt if still else 0.0

    def _update_bones(self, dt):
        """A loose bone flies off, then hurries back to its owner."""
        b = self.body
        for bone in self.loose_bones:
            bone[4] += dt
            if bone[4] < 0.45:
                bone[3] += 700 * dt
                bone[0] += bone[2] * dt
                bone[1] += bone[3] * dt
            else:
                k = min(1.0, 9 * dt)
                bone[0] += (b.cx - bone[0]) * k
                bone[1] += (b.y + 6 - bone[1]) * k
        self.loose_bones = [bn for bn in self.loose_bones
                            if bn[4] < 1.3 and (bn[4] < 0.5 or abs(bn[0] - b.cx) + abs(bn[1] - b.y - 6) > 3)]

    def look_dir(self):
        """Standing still for a while, the skeleton glances behind itself."""
        if self.idle_t < 3.0 or self.dead:
            return 1
        ph = (self.idle_t - 3.0) % 5.0
        return -1 if (0.4 < ph < 1.0 or 1.6 < ph < 2.1) else 1

    def _ground_kind(self, tmap):
        if tmap is None:
            return None
        b = self.body
        cy = int((b.y + b.h + 1) // TILE)
        kinds = {tmap.kind(int(x // TILE), cy) for x in (b.x + 1, b.x + b.w - 1)}
        if SOLID in kinds:
            return SOLID
        for k in (ONEWAY, LADDER):
            if k in kinds:
                return k
        return None

    def _ladder_at(self, tmap, x, y):
        return tmap.kind(int(x // TILE), int(y // TILE)) == LADDER

    def _update_ladder(self, dt, inp, tmap, solids, ax, control):
        b = self.body
        cx = b.cx
        on_ladder = self._ladder_at(tmap, cx, b.y + 2) or self._ladder_at(tmap, cx, b.bottom - 2)
        ladder_below = self._ladder_at(tmap, cx, b.bottom + 2)
        if not self.climbing:
            if control and not self.sliding and not self.attacking:
                if (inp.down("up") and on_ladder and self._ladder_at(tmap, cx, b.bottom - 6)) or \
                        (inp.down("down") and b.on_ground and ladder_below and not on_ladder):
                    self.climbing = True
                    self.rung_dist = 12           # first step creaks straight away
                    col = int(cx // TILE)
                    b.x = col * TILE + TILE / 2 - b.w / 2
                    b.vx = b.vy = 0
                    if inp.down("down"):
                        b.y += 3
            if not self.climbing:
                return False
        # climbing
        b.drop_timer = 0.05
        vy = 0
        if control:
            if inp.down("up"):
                vy = -78
            elif inp.down("down"):
                vy = 78
        b.vy = vy
        b.vx = ax * 30 if control else 0
        if ax:
            self.facing = ax
        if vy:
            self.anim += dt * 0.5
        y_before = b.y
        move_body(b, dt, tmap, solids, (), apply_gravity=False)
        # a creak each time a hand or foot reaches the next rung
        self.rung_dist += abs(b.y - y_before)
        if self.rung_dist >= 12:
            self.rung_dist -= 12
            self.sfx("ladder")
        still = self._ladder_at(tmap, b.cx, b.y + 4) or self._ladder_at(tmap, b.cx, b.bottom - 1)
        if control and inp.hit("up") and ax != 0:
            self.climbing = False
            b.vy = -JUMP_SPEED * 0.8
            self.sfx("jump")
        elif not still:
            self.climbing = False
            if vy < 0:
                # popped out of the top: stand on the ladder's top rung
                b.vy = 0
                b.drop_timer = 0
                b.y = round(b.bottom / TILE) * TILE - b.h
                b.on_ground = True
        elif b.on_ground and vy > 0:
            self.climbing = False
        return True

    # -- drawing -------------------------------------------------------------
    def _pose(self):
        b = self.body
        if self.sliding:
            surf, hand = art.knight_slide()
            return surf, hand, 165
        if self.climbing:
            legs = "climb1" if int(self.anim * 8) % 2 == 0 else "climb2"
            surf, hand = art.knight_frame(legs, 0)
            return surf, hand, -100
        if not b.on_ground:
            if b.vy < 0:
                surf, hand = art.knight_frame("jump", 0)
                ang = -105
            else:
                surf, hand = art.knight_frame("fall", 0)
                ang = -60
        elif abs(b.vx) > 15 and not self.attacking:
            seq = ["run1", "run2", "run3", "run2"]
            i = int(self.anim * 11) % 4
            surf, hand = art.knight_frame(seq[i], 1 if i % 2 else 0)
            ang = -38
        else:
            bob = 1 if int(self.anim * 2.2) % 2 else 0
            surf, hand = art.knight_frame("idle", bob, self.blink_t < 0)
            ang = -72
        if self.attacking:
            c = COMBO[self.combo]
            t = self.attack_t
            if t < c["a0"]:
                ang = c["start"]
            elif t <= c["a1"]:
                k = (t - c["a0"]) / (c["a1"] - c["a0"])
                k = 1 - (1 - k) ** 2
                ang = c["start"] + (c["end"] - c["start"]) * k
            else:
                ang = c["end"]
        return surf, hand, ang

    def draw_bones(self, surf, camx, camy):
        for x, y, _, _, t in self.loose_bones:
            a = t * 18
            dx, dy = math.cos(a) * 3, math.sin(a) * 3
            x, y = x - camx, y - camy
            ends = ((x - dx, y - dy), (x + dx, y + dy))
            pygame.draw.line(surf, (20, 14, 30), (int(x - dx), int(y - dy)), (int(x + dx), int(y + dy)), 3)
            for px, py in ends:
                surf.fill((20, 14, 30), (int(px) - 1, int(py) - 1, 4, 4))
            pygame.draw.line(surf, WHITE, (int(x - dx), int(y - dy)), (int(x + dx), int(y + dy)))
            for px, py in ends:
                surf.fill(WHITE, (int(px), int(py), 2, 2))

    def draw(self, surf, camx, camy):
        b = self.body
        self.draw_bones(surf, camx, camy)
        if self.invuln > 0 and not self.dead and int(self.invuln * 14) % 2 == 0 and self.flash <= 0:
            return
        sprite, hand, ang = self._pose()
        sw, sh = sprite.get_size()
        feet = int(round(b.bottom)) - camy
        cx = int(round(b.cx)) - camx
        anchor = 9 if not self.sliding else 7
        facing = self.facing * self.look_dir()
        if self.wobble > 0:
            cx += (1 if int(self.wobble * 30) % 2 else -1) if self.wobble < 0.24 else 0
        if facing > 0:
            x = cx - anchor
            img = sprite
            hx = x + hand[0]
        else:
            x = cx - (sw - anchor)
            img = art.flipped(sprite)
            hx = x + (sw - 1 - hand[0])
        y = feet - sh
        hy = y + hand[1]
        if self.dead:
            img = pygame.transform.rotate(img, -90 * facing)
            surf.blit(img, (x, feet - img.get_height()))
            return
        # slash trail behind the sword
        if self.attacking:
            c = COMBO[self.combo]
            if c["a0"] <= self.attack_t <= c["a1"] + 0.05:
                k = min(1.0, (self.attack_t - c["a0"]) / (c["a1"] - c["a0"]))
                k = 1 - (1 - k) ** 2
                cur = c["start"] + (c["end"] - c["start"]) * k
                trail_start = c["start"] + (c["end"] - c["start"]) * max(0.0, k - 0.7)
                r = c["reach"] - 3
                col = CREAM if self.combo < 2 else (255, 240, 200)
                art.draw_slash(surf, cx + self.facing * 1, hy, self.facing, trail_start, cur, r, r - 7,
                               col, WHITE)
        if self.flash > 0:
            img = art.tinted(img, RED if self.hp < self.max_hp else WHITE)
        if self.wobble > 0.24:
            # squashed for a moment by the landing
            img = pygame.transform.scale(img, (sw + 2, sh - 2))
            x -= 1
            y += 2
            hy += 2
        surf.blit(img, (x, y))
        if not self.sliding:
            art.draw_sword(surf, hx, hy, ang, facing, glow=self.attacking)
        else:
            art.draw_sword(surf, hx, hy, ang, facing, length=9)
