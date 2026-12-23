"""Enemies, projectiles and pickups shared by the stages."""
import math
import random
import pygame

from .settings import TILE, WHITE, CREAM, LAVENDER, LILAC, MPURPLE, PURPLE, RED, ORANGE, \
    YELLOW
from .core import Body, move_body, SOLID, ONEWAY
from . import art


class Enemy:
    kind = "enemy"
    max_hp = 2
    score = 100
    contact_dmg = 1
    w, h = 12, 14
    gravity = True
    knock_resist = 1.0

    def __init__(self, x, y):
        # x, y = spawn tile position (feet at the bottom of the tile)
        self.body = Body(x * TILE + (TILE - self.w) / 2, (y + 1) * TILE - self.h, self.w, self.h)
        self.home = (self.body.x, self.body.y)
        self.hp = self.max_hp
        self.alive = True
        self.remove = False
        self.flash = 0.0
        self.stun = 0.0
        self.facing = -1
        self.anim = random.random()
        self.last_swing = -1
        self.state = "idle"
        self.t = 0.0
        self.counted = True  # counts toward "defeat all enemies"

    @property
    def rect(self):
        return self.body.rect

    def hurt_rect(self):
        return self.body.rect.inflate(-2, -2)

    def attack_rect(self):
        return None

    def take_hit(self, dmg, direction, knock, stage):
        if not self.alive:
            return False
        self.hp -= dmg
        self.flash = 0.12
        self.stun = 0.25
        self.body.vx = direction * knock * self.knock_resist
        if self.gravity:
            self.body.vy = -110 * self.knock_resist
        stage.fx.burst(self.body.cx, self.body.cy, [WHITE, CREAM, LAVENDER], 7, 90, 0.35)
        if self.hp <= 0:
            self.die(stage)
        else:
            stage.audio.play("hit")
        return True

    def die(self, stage):
        self.alive = False
        self.remove = True
        stage.audio.play("kill")
        b = self.body
        stage.fx.burst(b.cx, b.cy, [WHITE, LILAC, LAVENDER, MPURPLE, CREAM], 22, 140, 0.7, 250, (1, 3))
        stage.fx.ring(b.cx, b.cy, CREAM, 2, 20, 0.3)
        stage.add_kill(self.score, b.cx, b.y - 4)
        stage.on_enemy_killed(self)

    def update(self, dt, stage):
        self.anim += dt
        self.flash = max(0.0, self.flash - dt)
        self.t += dt
        if self.stun > 0:
            self.stun -= dt
            self.body.vx *= 0.88
            move_body(self.body, dt, stage.tmap, stage.solids)
            return
        self.think(dt, stage)

    def think(self, dt, stage):
        move_body(self.body, dt, stage.tmap, stage.solids)

    def edge_ahead(self, stage):
        b = self.body
        fx = b.x + b.w + 2 if self.facing > 0 else b.x - 2
        below = stage.tmap.kind(int(fx // TILE), int((b.bottom + 4) // TILE))
        return below not in (SOLID, ONEWAY)

    def frame(self):
        raise NotImplementedError

    def draw(self, surf, cx, cy):
        img = self.frame()
        if self.facing > 0:
            img = art.flipped(img)
        if self.flash > 0:
            img = art.tinted(img, WHITE)
        b = self.body
        x = int(b.cx - img.get_width() / 2) - cx
        y = int(b.bottom - img.get_height()) - cy
        surf.blit(img, (x, y))


class Ghoul(Enemy):
    """Hollow soldier: patrols, chases, then telegraphs a lunge."""
    kind = "ghoul"
    max_hp = 3
    score = 150
    w, h = 12, 16

    def think(self, dt, stage):
        b = self.body
        p = stage.player.body
        dx = p.cx - b.cx
        dy = abs(p.cy - b.cy)
        see = abs(dx) < 150 and dy < 40
        if self.state in ("idle", "patrol", "chase"):
            if see:
                self.state = "chase"
                self.facing = 1 if dx > 0 else -1
                speed = 52
                if abs(dx) < 34 and self.t > 0.4:
                    self.state, self.t = "windup", 0.0
                    stage.audio.play("warn")
            else:
                self.state = "patrol"
                speed = 26
            if self.state != "windup":
                if b.on_ground and (self.edge_ahead(stage) or b.hit_wall):
                    if self.state == "patrol":
                        self.facing *= -1
                    speed = 0
                b.vx = self.facing * speed
        elif self.state == "windup":
            b.vx = 0
            if self.t > 0.45:
                self.state, self.t = "lunge", 0.0
                b.vx = self.facing * 190
                b.vy = -120
        elif self.state == "lunge":
            if b.on_ground and self.t > 0.1:
                b.vx *= 0.85
            if self.t > 0.45:
                self.state, self.t = "recover", 0.0
        elif self.state == "recover":
            b.vx *= 0.8
            if self.t > 0.6:
                self.state, self.t = "chase", 0.0
        move_body(b, dt, stage.tmap, stage.solids)

    def frame(self):
        fr = art.sprite("ghoul")
        if self.state == "windup":
            return fr[0]
        speed = abs(self.body.vx)
        return fr[int(self.anim * (8 if speed > 40 else 4)) % 2]

    def draw(self, surf, cx, cy):
        super().draw(surf, cx, cy)
        if self.state == "windup" and int(self.t * 16) % 2 == 0:
            b = self.body
            pygame.draw.rect(surf, RED, (int(b.cx) - cx - 1, int(b.y) - cy - 9, 2, 5))
            pygame.draw.rect(surf, RED, (int(b.cx) - cx - 1, int(b.y) - cy - 3, 2, 2))


class Slime(Enemy):
    kind = "slime"
    max_hp = 2
    score = 100
    w, h = 14, 10

    def think(self, dt, stage):
        b = self.body
        p = stage.player.body
        dx = p.cx - b.cx
        if b.on_ground:
            b.vx *= 0.7
            if self.t > 1.1 and abs(dx) < 170 and abs(p.cy - b.cy) < 70:
                self.facing = 1 if dx > 0 else -1
                b.vx = self.facing * random.uniform(70, 95)
                b.vy = -random.uniform(200, 250)
                self.t = 0.0
        move_body(b, dt, stage.tmap, stage.solids)
        if b.hit_wall:
            self.facing *= -1

    def frame(self):
        fr = art.sprite("slime")
        if not self.body.on_ground:
            return fr[0]
        squash = self.t < 0.15 or 0.85 < self.t < 1.1
        return fr[1] if squash else fr[0]


class Bat(Enemy):
    """Sleeps on the ceiling until the knight comes close, then swoops."""
    kind = "bat"
    max_hp = 1
    score = 120
    w, h = 10, 8
    gravity = False

    def __init__(self, x, y):
        super().__init__(x, y)
        self.body.y = y * TILE + 1
        self.home = (self.body.x, self.body.y)
        self.state = "sleep"

    def think(self, dt, stage):
        b = self.body
        p = stage.player.body
        dx, dy = p.cx - b.cx, p.cy - b.cy
        if self.state == "sleep":
            # wake when the knight walks under it (any height), or when bats are
            # all that is left, so nobody is stuck hunting a sleeper on the ceiling
            only_bats = all(isinstance(e, Bat) for e in stage.enemies
                            if e.alive and getattr(e, "counted", True))
            if abs(dx) < 96 or math.hypot(dx, dy) < 120 or only_bats:
                self.state, self.t = "fly", 0.0
                stage.audio.play("warn")
            return
        d = math.hypot(dx, dy) or 1
        # swoop toward the player with a sine wobble
        speed = 78
        tx, ty = dx / d * speed, dy / d * speed + math.sin(self.t * 5) * 50
        b.vx += (tx - b.vx) * min(1, dt * 2.2)
        b.vy += (ty - b.vy) * min(1, dt * 2.2)
        self.facing = 1 if b.vx > 0 else -1
        b.x += b.vx * dt
        b.y += b.vy * dt
        # keep out of solid walls softly
        if stage.tmap.solid_at(b.cx, b.cy):
            b.x -= b.vx * dt * 2
            b.y -= b.vy * dt * 2
            b.vx *= -0.5
            b.vy *= -0.5

    def update(self, dt, stage):
        self.anim += dt
        self.flash = max(0.0, self.flash - dt)
        self.t += dt
        if self.stun > 0:
            self.stun -= dt
            self.body.x += self.body.vx * dt
            self.body.vx *= 0.9
            return
        self.think(dt, stage)

    def frame(self):
        fr = art.sprite("bat")
        if self.state == "sleep":
            return fr[1]
        return fr[int(self.anim * 10) % 2]

    def draw(self, surf, cx, cy):
        if self.state == "sleep":
            img = pygame.transform.flip(art.sprite("bat")[1], False, True)
            b = self.body
            x, y = int(b.cx - img.get_width() / 2) - cx, int(b.y) - cy - 1
            surf.blit(img, (x, y))
            # eyes glint now and then so a sleeping bat can be spotted
            if (self.t + self.home[0] * 0.01) % 1.6 < 0.5:
                ex, ey = int(b.cx) - cx, y + img.get_height() - 3
                surf.fill((255, 214, 92), (ex - 2, ey, 1, 1))
                surf.fill((255, 214, 92), (ex + 1, ey, 1, 1))
            return
        super().draw(surf, cx, cy)


class Cultist(Enemy):
    """Hooded caster: keeps distance and throws slow orbs."""
    kind = "cultist"
    max_hp = 3
    score = 200
    w, h = 12, 16

    def think(self, dt, stage):
        b = self.body
        p = stage.player.body
        dx = p.cx - b.cx
        self.facing = 1 if dx > 0 else -1
        near = abs(dx) < 230 and abs(p.cy - b.cy) < 90
        b.vx *= 0.8
        if abs(dx) < 50 and b.on_ground and self.state != "cast":
            b.vx = -self.facing * 45  # back away
            if self.edge_ahead_back(stage):
                b.vx = 0
        if near:
            if self.state != "cast" and self.t > 1.6:
                self.state, self.t = "cast", 0.0
            elif self.state == "cast" and self.t > 0.55:
                self.state, self.t = "idle", 0.0
                ox, oy = b.cx + self.facing * 8, b.y + 6
                ang = math.atan2(p.cy - oy, p.cx - ox)
                stage.projectiles.append(Projectile(ox, oy, math.cos(ang) * 105, math.sin(ang) * 105, "orb"))
                stage.audio.play("shoot")
        move_body(b, dt, stage.tmap, stage.solids)

    def edge_ahead_back(self, stage):
        self.facing *= -1
        e = self.edge_ahead(stage)
        self.facing *= -1
        return e

    def frame(self):
        return art.sprite("cultist")[0]

    def draw(self, surf, cx, cy):
        b = self.body
        bob = int(math.sin(self.anim * 3) * 1.5)
        img = self.frame()
        if self.facing > 0:
            img = art.flipped(img)
        if self.flash > 0:
            img = art.tinted(img, WHITE)
        surf.blit(img, (int(b.cx - img.get_width() / 2) - cx, int(b.bottom - img.get_height()) - cy + bob))
        if self.state == "cast":
            r = 2 + int(self.t * 8)
            hx = int(b.cx + self.facing * 9) - cx
            hy = int(b.y + 5) - cy + bob
            pygame.draw.circle(surf, MPURPLE, (hx, hy), min(r, 6))
            pygame.draw.circle(surf, CREAM, (hx, hy), max(1, min(r, 6) - 2))


class Ghost(Enemy):
    """Prison warden spirit: drifts through walls; returns after being banished."""
    kind = "ghost"
    max_hp = 2
    score = 150
    w, h = 12, 14
    gravity = False

    def __init__(self, x, y):
        super().__init__(x, y)
        self.counted = False
        self.respawn = 0.0
        self.patrol = 40

    def update(self, dt, stage):
        if not self.alive:
            self.respawn -= dt
            if self.respawn <= 0:
                self.alive = True
                self.hp = self.max_hp
                self.body.x, self.body.y = self.home
                stage.fx.burst(self.body.cx, self.body.cy, [LILAC, LAVENDER], 10, 40, 0.5, 0)
            return
        self.anim += dt
        self.flash = max(0.0, self.flash - dt)
        self.t += dt
        b = self.body
        p = stage.player.body
        if self.stun > 0:
            self.stun -= dt
            b.x += b.vx * dt
            b.vx *= 0.9
            return
        dx, dy = p.cx - b.cx, p.cy - b.cy
        d = math.hypot(dx, dy)
        if d < 105:
            sp = 34
            b.vx += (dx / (d or 1) * sp - b.vx) * min(1, dt * 2)
            b.vy += (dy / (d or 1) * sp - b.vy) * min(1, dt * 2)
        else:
            hx, hy = self.home
            b.vx += ((hx + math.sin(self.t * 0.8) * self.patrol - b.x) * 0.8 - b.vx) * min(1, dt * 2)
            b.vy += ((hy + math.sin(self.t * 1.7) * 6 - b.y) * 0.8 - b.vy) * min(1, dt * 2)
        self.facing = 1 if b.vx > 0 else -1
        b.x += b.vx * dt
        b.y += b.vy * dt

    def die(self, stage):
        self.alive = False
        self.respawn = 9.0
        stage.audio.play("kill")
        b = self.body
        stage.fx.burst(b.cx, b.cy, [WHITE, LILAC, LAVENDER], 18, 90, 0.6, -40)
        stage.add_kill(self.score, b.cx, b.y - 4)

    def frame(self):
        return art.sprite("ghost")[int(self.anim * 4) % 2]

    def draw(self, surf, cx, cy):
        if not self.alive:
            return
        b = self.body
        bob = int(math.sin(self.anim * 3) * 2)
        img = self.frame()
        if self.facing > 0:
            img = art.flipped(img)
        if self.flash > 0:
            img = art.tinted(img, WHITE)
        surf.blit(img, (int(b.cx - img.get_width() / 2) - cx, int(b.bottom - img.get_height()) - cy + bob))


ENEMY_TYPES = {"g": Ghoul, "s": Slime, "b": Bat, "c": Cultist, "h": Ghost}


class Projectile:
    def __init__(self, x, y, vx, vy, kind="orb", life=4.0, grav=0.0, r=4, dmg=1):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.kind, self.life, self.grav, self.r, self.dmg = kind, life, grav, r, dmg
        self.alive = True
        self.t = 0.0
        self.breakable = kind in ("orb", "fire")
        self.solid_stop = kind != "meteor_air"

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.r + 1), int(self.y - self.r + 1), self.r * 2 - 2, self.r * 2 - 2)

    def update(self, dt, stage):
        self.t += dt
        self.life -= dt
        self.vy += self.grav * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.life <= 0:
            self.alive = False
        tm = getattr(stage, "tmap", None)
        if tm is not None and tm.solid_at(self.x, self.y) and self.kind != "ghostorb":
            self.alive = False
            stage.fx.burst(self.x, self.y, self.colors(), 6, 50, 0.3)

    def colors(self):
        if self.kind in ("fire", "meteor"):
            return [ORANGE, YELLOW, RED]
        return [LAVENDER, CREAM, MPURPLE]

    def draw(self, surf, cx, cy):
        x, y = int(self.x) - cx, int(self.y) - cy
        pulse = 1 if int(self.t * 12) % 2 else 0
        if self.kind in ("fire", "meteor"):
            pygame.draw.circle(surf, RED, (x, y), self.r + 1 + pulse)
            pygame.draw.circle(surf, ORANGE, (x, y), self.r)
            pygame.draw.circle(surf, YELLOW, (x, y), max(1, self.r - 2))
            # trail
            surf.fill(ORANGE, (x - int(self.vx * 0.03) - 1, y - int(self.vy * 0.03) - 1, 2, 2))
        else:
            pygame.draw.circle(surf, PURPLE, (x, y), self.r + 1 + pulse)
            pygame.draw.circle(surf, LAVENDER, (x, y), self.r)
            pygame.draw.circle(surf, CREAM, (x, y), max(1, self.r - 2))


class Pickup:
    def __init__(self, x, y, kind):
        self.x, self.y, self.kind = x, y, kind
        self.t = random.random() * 3
        self.alive = True
        self.vy = -120 if kind in ("heart",) else 0
        self.resting = kind != "heart"
        self.base_y = y

    @property
    def rect(self):
        return pygame.Rect(int(self.x - 5), int(self.y - 5), 10, 10)

    def update(self, dt, stage):
        self.t += dt
        if not self.resting:
            self.vy += 600 * dt
            self.y += self.vy * dt
            tm = getattr(stage, "tmap", None)
            if tm is not None and (tm.solid_at(self.x, self.y + 5) or tm.kind(int(self.x // TILE), int((self.y + 5) // TILE)) == ONEWAY) and self.vy > 0:
                self.y = (int((self.y + 5) // TILE)) * TILE - 5
                self.resting = True
                self.base_y = self.y

    def draw(self, surf, cx, cy):
        bob = math.sin(self.t * 4) * 2 if self.resting else 0
        img = art.sprite(self.kind)
        surf.blit(img, (int(self.x - img.get_width() / 2) - cx, int(self.y - img.get_height() / 2 + bob) - cy))
