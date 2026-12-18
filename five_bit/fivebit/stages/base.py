"""Common stage machinery: score, effects, combat resolution and HUD."""
import random
import pygame

from ..settings import W, H, CREAM, WHITE, LAVENDER, OUTLINE, RED
from ..core import FX, Camera
from ..enemies import Pickup
from .. import hud, font, scoring


class Stage:
    number = 0
    name = "STAGE"
    goal = ""
    music = None
    tip = ""

    def __init__(self, session, audio, options):
        self.session = session
        self.audio = audio
        self.options = options
        self.fx = FX()
        self.enemies = []
        self.projectiles = []
        self.pickups = []
        self.solids = []
        self.platforms = []
        self.tmap = None
        self.player = None
        self.camera = Camera(W, H)
        self.time = 0.0
        self.cleared = False
        self.hitstop = 0.0
        self.banner = None  # (text, sub, timer)
        self.message = None  # (lines, title, timer)
        self.flash = 0.0
        self.started = False  # set by the scene when the intro card ends
        self.chain = scoring.Chain()

    # -- helpers -------------------------------------------------------------
    def add_score(self, n, x=None, y=None):
        self.session.score += n
        if x is not None:
            self.fx.text(x, y, f"+{n}", CREAM)

    def add_kill(self, base, x, y):
        """Score a monster kill; quick successive kills raise the CHAIN multiplier."""
        mult = self.chain.kill()
        self.add_score(base * mult, x, y)
        if mult > 1:
            self.fx.text(x, y - 10, f"CHAIN x{mult}", (244, 224, 150), 0.9)

    def on_enemy_killed(self, enemy):
        if random.random() < 0.22 and self.player.hp < self.player.max_hp:
            self.pickups.append(Pickup(enemy.body.cx, enemy.body.y, "heart"))
        else:
            self.pickups.append(Pickup(enemy.body.cx, enemy.body.y, "soul"))
            self.pickups[-1].resting = False
            self.pickups[-1].vy = -100

    def shake(self, amount):
        self.camera.add_shake(amount)

    def show_banner(self, text, sub=None, t=1.8):
        self.banner = [text, sub, t]

    def show_message(self, lines, title=None, t=3.5):
        self.message = [lines, title, t]

    def complete(self):
        if not self.cleared:
            self.cleared = True
            self.audio.play("clear")

    # -- shared combat -------------------------------------------------------
    def resolve_combat(self):
        p = self.player
        box = p.attack_box()
        if box is not None:
            for e in self.enemies:
                if e.alive and e.last_swing != p.swing_id and box.colliderect(e.hurt_rect()):
                    e.last_swing = p.swing_id
                    if e.take_hit(p.damage(), p.facing, p.knock(), self):
                        self.hitstop = 0.05 if e.alive else 0.08
                        self.shake(2 if e.alive else 3)
            for pr in self.projectiles:
                if pr.alive and pr.breakable and box.colliderect(pr.rect):
                    pr.alive = False
                    self.fx.burst(pr.x, pr.y, pr.colors(), 8, 70, 0.3)
                    self.audio.play("clank")
                    self.add_score(10, pr.x, pr.y - 6)
        if not p.dead:
            hb = p.hurtbox
            for e in self.enemies:
                if e.alive and e.stun <= 0 and hb.colliderect(e.hurt_rect()):
                    if p.hurt(e.contact_dmg, e.body.cx):
                        self.on_player_hurt()
            for pr in self.projectiles:
                if pr.alive and hb.colliderect(pr.rect):
                    if p.hurt(pr.dmg, pr.x):
                        pr.alive = False
                        self.on_player_hurt()

    def on_player_hurt(self):
        self.shake(4)
        self.hitstop = 0.06
        b = self.player.body
        self.fx.burst(b.cx, b.cy, [RED, WHITE, CREAM], 10, 100, 0.4)

    def update_objects(self, dt):
        for e in self.enemies:
            e.update(dt, self)
        self.enemies = [e for e in self.enemies if not e.remove]
        for pr in self.projectiles:
            pr.update(dt, self)
        self.projectiles = [p for p in self.projectiles if p.alive]
        pb = self.player.body.rect.inflate(6, 6)
        for pk in self.pickups:
            pk.update(dt, self)
            if pk.alive and pb.colliderect(pk.rect):
                pk.alive = False
                self.collect(pk)
        self.pickups = [p for p in self.pickups if p.alive]

    def collect(self, pk):
        if pk.kind == "heart":
            self.player.heal(1)
            self.fx.text(pk.x, pk.y - 8, "+1 HP", RED)
            self.audio.play("pickup")
        elif pk.kind == "soul":
            self.add_score(50, pk.x, pk.y - 8)
            self.audio.play("pickup")

    # -- frame ---------------------------------------------------------------
    def update(self, dt, inp):
        self.camera.update_shake(dt, self.options.get("shake", True))
        self.fx.update(dt)
        self.flash = max(0.0, self.flash - dt)
        if self.banner:
            self.banner[2] -= dt
            if self.banner[2] <= 0:
                self.banner = None
        if self.message:
            self.message[2] -= dt
            if self.message[2] <= 0:
                self.message = None
        if self.hitstop > 0:
            self.hitstop -= dt
            return
        self.time += dt
        self.chain.update(dt)
        self.step(dt, inp)

    def step(self, dt, inp):
        raise NotImplementedError

    def draw(self, surf):
        self.draw_world(surf)
        self.fx.draw(surf, self.camera.ix, self.camera.iy)
        self.draw_overlay(surf)
        if self.flash > 0:
            f = pygame.Surface((W, H), pygame.SRCALPHA)
            f.fill((255, 255, 255, int(255 * min(1, self.flash * 3))))
            surf.blit(f, (0, 0))
        self.draw_hud(surf)

    def draw_world(self, surf):
        pass

    def draw_overlay(self, surf):
        pass

    def draw_hud(self, surf):
        hud.hearts(surf, self.player.hp, self.player.max_hp)
        hud.score(surf, self.session.score)
        if self.chain.count >= 2:
            hud.chain(surf, self.chain.mult, self.chain.timer / scoring.CHAIN_WINDOW)
        if getattr(self, "show_title", True):
            font.draw(surf, f"STAGE {self.number}", W // 2, 6, LAVENDER, 1, OUTLINE, align="center")
            font.draw(surf, self.name, W // 2, 15, WHITE, 1, OUTLINE, align="center")
        self.draw_hud_extra(surf)
        if self.banner:
            txt, sub, t = self.banner
            if t > 0.2 or int(t * 20) % 2 == 0:
                hud.big_banner(surf, txt, sub, 92)
        if self.message:
            lines, title, t = self.message
            top = getattr(self, "message_top", None)
            if top is None:              # keep the note on the other half of the screen from the player
                top = self.player.body.cy - self.camera.iy > H * 0.55
            hud.message_box(surf, lines, title, top, min(1.0, t / 0.3))

    def draw_hud_extra(self, surf):
        pass

    def draw_list(self, surf, objs):
        cx, cy = self.camera.ix, self.camera.iy
        view = pygame.Rect(cx - 32, cy - 32, W + 64, H + 64)
        for o in objs:
            r = o.rect if hasattr(o, "rect") else None
            if r is None or view.colliderect(r):
                o.draw(surf, cx, cy)
