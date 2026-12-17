"""Screens: title, how-to-play, options, gameplay (intro/pause/death/clear),
stage clear, game over and the ending."""
import math
import pygame

from .settings import (W, H, BLACK, NIGHT, PURPLE, LAVENDER, CREAM, GOLD, WHITE, GREY, OUTLINE,
                       RED, DRED)
from . import font, art, hud, gfx
from .stages import STAGES
from .player import Player

MENU_SEL = (244, 224, 150)


class Session:
    def __init__(self):
        self.score = 0
        self.stage_start_score = 0
        self.stage_index = 0
        self.total_time = 0.0
        self.deaths = 0
        self.stage_times = []


class Scene:
    def __init__(self, game):
        self.game = game
        self.t = 0.0

    def update(self, dt, inp):
        self.t += dt

    def draw(self, surf):
        pass


def menu(surf, items, sel, x, y, t, gap=18, scale=2):
    for i, it in enumerate(items):
        col = MENU_SEL if i == sel else WHITE
        font.draw(surf, it, x, y + i * gap, col, scale, OUTLINE)
        if i == sel:
            bob = int(math.sin(t * 6) * 1.5)
            cy = y + i * gap + 7
            pygame.draw.polygon(surf, MENU_SEL, [(x - 16 + bob, cy - 6), (x - 16 + bob, cy + 6), (x - 8 + bob, cy)])


def nav(inp, sel, n, audio):
    if inp.hit("up"):
        sel = (sel - 1) % n
        audio.play("move")
    if inp.hit("down"):
        sel = (sel + 1) % n
        audio.play("move")
    return sel


# ---------------------------------------------------------------------------
class TitleScene(Scene):
    ITEMS = ["START", "HOW TO PLAY", "OPTION", "EXIT"]

    def __init__(self, game):
        super().__init__(game)
        self.sel = 0
        self.stars_surf, self.stars = gfx.starfield(W, 180, 40, 77)
        self.clouds = [[30.0, 146, gfx.pixel_cloud(56, 1)], [370.0, 168, gfx.pixel_cloud(66, 2)],
                       [250.0, 22, gfx.pixel_cloud(40, 3, (40, 32, 64), (30, 24, 50))]]
        self.mount = gfx.mountains(W + 40, 64, 12, (34, 26, 52), 9)
        self.mount2 = gfx.mountains(W + 40, 46, 13, (24, 18, 38), 12)
        self.tower = gfx.castle_tower()
        self.floor = gfx.brick_floor(W, 34)
        self.knight = Player(0, 0)
        game.audio.music("title")

    def update(self, dt, inp):
        super().update(dt, inp)
        for c in self.clouds:
            c[0] += dt * (4 if c[1] > 100 else 2)
            if c[0] > W + 10:
                c[0] = -c[2].get_width()
        self.knight.anim += dt
        self.knight.blink_t -= dt
        if self.knight.blink_t < -0.12:
            self.knight.blink_t = 2.8
        self.sel = nav(inp, self.sel, len(self.ITEMS), self.game.audio)
        if inp.hit("confirm") or inp.hit("attack"):
            self.game.audio.play("select")
            it = self.ITEMS[self.sel]
            if it == "START":
                self.game.new_game()
            elif it == "HOW TO PLAY":
                self.game.switch(HowToScene(self.game, self))
            elif it == "OPTION":
                self.game.switch(OptionsScene(self.game, self))
            else:
                self.game.quit()

    def draw(self, surf):
        draw_title_backdrop(surf, self)
        # logo frame
        fr = pygame.Rect(126, 30, 228, 78)
        hud.frame(surf, fr, (0, 0, 0, 0), WHITE)
        pygame.draw.rect(surf, WHITE, fr.inflate(-6, -6), 1)
        for (x, y) in (fr.topleft, (fr.right - 4, fr.top), (fr.left, fr.bottom - 4), (fr.right - 4, fr.bottom - 4)):
            surf.fill(BLACK, (x, y, 4, 4))
            surf.fill(WHITE, (x + 1, y + 1, 2, 2))
        if not hasattr(self, "logo"):
            self.logo = font.render_logo("5-BIT", 7, (248, 242, 228), (128, 110, 180))
        surf.blit(self.logo, (W // 2 - self.logo.get_width() // 2, 40))
        menu(surf, self.ITEMS, self.sel, 196, 124, self.t)
        if int(self.t * 2) % 2 == 0:
            font.draw(surf, "W/S: SELECT   SPACE: CONFIRM", W // 2, H - 10, (170, 160, 200), 1, OUTLINE, align="center")


def draw_title_backdrop(surf, sc):
    surf.fill((7, 5, 11))
    surf.blit(sc.stars_surf, (0, 0))
    for (x, y, c, ph) in sc.stars[::4]:
        if math.sin(sc.t * 2 + ph) > 0.7:
            surf.fill(WHITE, (x - 1, y, 3, 1))
            surf.fill(WHITE, (x, y - 1, 1, 3))
    for x, y, img in sc.clouds:
        surf.blit(img, (int(x), y))
    surf.blit(sc.mount, (-10, H - 34 - 64))
    surf.blit(sc.mount2, (-20, H - 34 - 46))
    surf.blit(sc.tower, (10, H - 34 - 96))
    surf.blit(sc.floor, (0, H - 34))
    k = sc.knight
    k.body.x, k.body.y = 96, H - 34 - 16
    k.body.on_ground = True
    k.draw(surf, 0, 0)


# ---------------------------------------------------------------------------
class HowToScene(Scene):
    PAGES = [
        ("CONTROLS", [
            ("A / D", "MOVE LEFT / RIGHT"),
            ("W", "JUMP (HOLD FOR HIGHER)"),
            ("S", "SLIDE  /  DROP FROM LEDGE  /  CLIMB DOWN"),
            ("SPACE", "SWORD ATTACK - PRESS 3X FOR A COMBO"),
            ("E", "INTERACT (DOORS, LEVERS, CHESTS, SIGNS)"),
            ("ESC", "PAUSE"),
        ]),
        ("THE FIVE STAGES", [
            ("1 CASTLE", "BATTLE: DEFEAT EVERY MONSTER"),
            ("2 FOREST", "RUNNER: JUMP, SLIDE, SURVIVE THE SPEED"),
            ("3 PRISON", "PUZZLE: FIND KEYS IN THE DARK, ESCAPE"),
            ("4 LAVA", "PLATFORMS: PRECISE JUMPS OVER LAVA"),
            ("5 THRONE", "BOSS: DODGE, THEN STRIKE THE DEMON KING"),
        ]),
        ("TIPS", [
            ("HEARTS", "YOU HAVE 5. MONSTERS SOMETIMES DROP ONE."),
            ("SOULS", "COLLECT THEM FOR EXTRA SCORE."),
            ("COMBO", "THE 3RD SWORD HIT DEALS DOUBLE DAMAGE."),
            ("SLASH", "YOUR SWORD CAN DESTROY MAGIC ORBS!"),
            ("GAME OVER", "YOU CAN RETRY THE CURRENT STAGE."),
        ]),
    ]

    def __init__(self, game, back):
        super().__init__(game)
        self.back = back
        self.page = 0

    def update(self, dt, inp):
        super().update(dt, inp)
        if inp.hit("right") or inp.hit("confirm") or inp.hit("attack"):
            self.game.audio.play("move")
            if self.page + 1 >= len(self.PAGES):
                self.game.switch(self.back)
            else:
                self.page += 1
        elif inp.hit("left"):
            self.page = max(0, self.page - 1)
            self.game.audio.play("move")
        elif inp.hit("back"):
            self.game.switch(self.back)

    def draw(self, surf):
        if isinstance(self.back, TitleScene):
            self.back.t = self.t
            draw_title_backdrop(surf, self.back)
        else:
            surf.fill(NIGHT)
        r = pygame.Rect(36, 22, W - 72, H - 50)
        hud.frame(surf, r, (10, 8, 18, 235))
        title, rows = self.PAGES[self.page]
        font.draw(surf, "HOW TO PLAY", W // 2, r.y + 10, LAVENDER, 1, align="center")
        font.draw(surf, title, W // 2, r.y + 22, CREAM, 2, (92, 72, 136), align="center")
        y = r.y + 50
        for key, desc in rows:
            font.draw(surf, key, r.x + 22, y, GOLD, 1)
            font.draw(surf, desc, r.x + 112, y, WHITE, 1)
            y += 18
        # page dots
        for i in range(len(self.PAGES)):
            col = CREAM if i == self.page else PURPLE
            surf.fill(col, (W // 2 - 14 + i * 10, r.bottom - 26, 5, 5))
        font.draw(surf, "D / SPACE: NEXT   A: BACK   ESC: CLOSE", W // 2, r.bottom - 14, GREY, 1, align="center")
        if self.page == 0:
            k, hand = art.knight_frame("idle", 0)
            x0, y0 = r.right - 56, r.y + 58
            surf.blit(k, (x0, y0))
            art.draw_sword(surf, x0 + hand[0], y0 + hand[1], -72, 1)


class OptionsScene(Scene):
    def __init__(self, game, back):
        super().__init__(game)
        self.back = back
        self.sel = 0

    def items(self):
        o = self.game.options
        return [f"MUSIC  {'ON' if o['music'] else 'OFF'}",
                f"SOUND  {'ON' if o['sfx'] else 'OFF'}",
                f"SHAKE  {'ON' if o['shake'] else 'OFF'}",
                f"SCREEN {'FULL' if o['fullscreen'] else 'WINDOW'}",
                "BACK"]

    def update(self, dt, inp):
        super().update(dt, inp)
        self.sel = nav(inp, self.sel, 5, self.game.audio)
        if inp.hit("back"):
            self.game.switch(self.back)
            return
        if inp.hit("confirm") or inp.hit("attack") or inp.hit("left") or inp.hit("right"):
            o = self.game.options
            self.game.audio.play("select")
            if self.sel == 0:
                o["music"] = not o["music"]
                self.game.audio.set_music(o["music"])
            elif self.sel == 1:
                o["sfx"] = not o["sfx"]
                self.game.audio.sfx_on = o["sfx"]
            elif self.sel == 2:
                o["shake"] = not o["shake"]
            elif self.sel == 3:
                self.game.toggle_fullscreen()
            elif inp.hit("confirm") or inp.hit("attack"):
                self.game.switch(self.back)

    def draw(self, surf):
        if isinstance(self.back, TitleScene):
            self.back.t = self.t
            draw_title_backdrop(surf, self.back)
        else:
            surf.fill(NIGHT)
        r = pygame.Rect(120, 40, 240, 170)
        hud.frame(surf, r, (10, 8, 18, 235))
        font.draw(surf, "OPTION", W // 2, r.y + 12, CREAM, 2, (92, 72, 136), align="center")
        menu(surf, self.items(), self.sel, r.x + 50, r.y + 46, self.t, 22, 1)


# ---------------------------------------------------------------------------
class GameplayScene(Scene):
    """Runs one stage and handles its intro card, pause, death and clear."""

    def __init__(self, game, index):
        super().__init__(game)
        self.index = index
        s = game.session
        s.stage_index = index
        s.stage_start_score = s.score
        cls = STAGES[index]
        self.stage = cls(s, game.audio, game.options)
        self.mode = "intro"
        self.pause_sel = 0
        self.dead_t = 0.0
        self.clear_t = 0.0
        game.audio.music(cls.music)

    def update(self, dt, inp):
        super().update(dt, inp)
        st = self.stage
        if self.mode == "intro":
            if (self.t > 0.8 and (inp.hit("confirm") or inp.hit("attack"))) or self.t > 3.4:
                self.mode = "play"
                st.started = True
            return
        if self.mode == "paused":
            items = 4
            self.pause_sel = nav(inp, self.pause_sel, items, self.game.audio)
            if inp.hit("pause"):
                self.mode = "play"
                return
            if inp.hit("confirm") or inp.hit("attack"):
                self.game.audio.play("select")
                if self.pause_sel == 0:
                    self.mode = "play"
                elif self.pause_sel == 1:
                    self.game.session.score = self.game.session.stage_start_score
                    self.game.switch(GameplayScene(self.game, self.index))
                elif self.pause_sel == 2:
                    self.game.switch(HowToScene(self.game, self))
                    self.mode = "paused"
                else:
                    self.game.to_title()
            return
        if inp.hit("pause") and self.mode == "play":
            self.mode = "paused"
            self.pause_sel = 0
            self.game.audio.play("move")
            return
        self.game.session.total_time += dt
        st.update(dt, inp if self.mode == "play" else _NullInput)
        if self.mode == "play":
            if st.player.dead:
                self.mode = "dead"
                self.dead_t = 0.0
                self.game.audio.stop_music()
            elif st.cleared:
                self.mode = "clear"
                self.clear_t = 0.0
        elif self.mode == "dead":
            self.dead_t += dt
            if self.dead_t > 1.6:
                self.game.session.deaths += 1
                self.game.switch(GameOverScene(self.game, self.index))
        elif self.mode == "clear":
            self.clear_t += dt
            if self.clear_t > 0.8:
                self.game.session.stage_times.append(st.time)
                if self.index == len(STAGES) - 1:
                    self.game.switch(EndingScene(self.game), fade_color=(255, 255, 255))
                else:
                    self.game.switch(StageClearScene(self.game, self.index, st))

    def draw(self, surf):
        st = self.stage
        st.draw(surf)
        if self.mode == "intro":
            dim = pygame.Surface((W, H), pygame.SRCALPHA)
            dim.fill((6, 4, 12, 200))
            surf.blit(dim, (0, 0))
            k = min(1.0, self.t * 3)
            r = pygame.Rect(60, 70, W - 120, 120)
            r.x += int((1 - k) * 60)
            hud.frame(surf, r, (10, 8, 18, 240))
            font.draw(surf, f"STAGE {st.number}", W // 2, r.y + 12, LAVENDER, 1, align="center")
            font.draw(surf, st.name, W // 2, r.y + 26, CREAM, 2, (92, 72, 136), align="center")
            font.draw(surf, "GOAL", W // 2, r.y + 56, GOLD, 1, align="center")
            font.draw(surf, st.goal, W // 2, r.y + 68, WHITE, 1, align="center")
            for i, ln in enumerate(font.wrap(st.tip, 60)):
                font.draw(surf, ln, W // 2, r.y + 86 + i * 10, GREY, 1, align="center")
            if self.t > 0.8 and int(self.t * 3) % 2 == 0:
                font.draw(surf, "PRESS SPACE", W // 2, r.bottom + 10, CREAM, 1, OUTLINE, align="center")
        elif self.mode == "paused":
            dim = pygame.Surface((W, H), pygame.SRCALPHA)
            dim.fill((6, 4, 12, 180))
            surf.blit(dim, (0, 0))
            r = pygame.Rect(150, 60, 180, 140)
            hud.frame(surf, r, (10, 8, 18, 240))
            font.draw(surf, "PAUSED", W // 2, r.y + 12, CREAM, 2, (92, 72, 136), align="center")
            menu(surf, ["RESUME", "RESTART STAGE", "HOW TO PLAY", "QUIT TO TITLE"], self.pause_sel,
                 r.x + 34, r.y + 46, self.t, 20, 1)
        elif self.mode == "dead":
            k = min(1.0, self.dead_t / 1.4)
            dim = pygame.Surface((W, H), pygame.SRCALPHA)
            dim.fill((40, 0, 16, int(170 * k)))
            surf.blit(dim, (0, 0))
        elif self.mode == "clear":
            hud.big_banner(surf, "STAGE CLEAR!", None, 110, GOLD)


class _NullInputCls:
    held = pressed = released = frozenset()

    def down(self, a):
        return False

    def hit(self, a):
        return False

    def up(self, a):
        return False

    def axis(self):
        return 0


_NullInput = _NullInputCls()


class StageClearScene(Scene):
    def __init__(self, game, index, stage):
        super().__init__(game)
        self.index = index
        s = game.session
        self.name = stage.name
        self.time = stage.time
        self.hp_bonus = stage.player.hp * 100
        self.time_bonus = max(0, int(900 - stage.time * 5)) // 10 * 10
        s.score += self.hp_bonus + self.time_bonus
        self.score = s.score
        self.knight = Player(0, 0)
        game.audio.music(None)
        game.audio.play("clear")

    def update(self, dt, inp):
        super().update(dt, inp)
        self.knight.anim += dt
        self.knight.body.vx = 60
        self.knight.body.on_ground = True
        if self.t > 0.8 and (inp.hit("confirm") or inp.hit("attack")):
            self.game.audio.play("select")
            self.game.switch(GameplayScene(self.game, self.index + 1))

    def draw(self, surf):
        surf.fill((8, 6, 14))
        for i in range(40):
            x = (i * 53 + int(self.t * 20)) % W
            y = (i * 37) % 160 + 10
            surf.fill(GREY if i % 3 else CREAM, (x, y, 1, 1))
        font.draw(surf, f"STAGE {self.index + 1}", W // 2, 30, LAVENDER, 1, align="center")
        font.draw(surf, "STAGE CLEAR!", W // 2, 44, CREAM, 3, (92, 72, 136), align="center")
        font.draw(surf, self.name, W // 2, 76, WHITE, 1, align="center")
        rows = [("TIME", f"{int(self.time // 60)}:{int(self.time % 60):02d}"),
                ("HEART BONUS", f"+{self.hp_bonus}"),
                ("TIME BONUS", f"+{self.time_bonus}"),
                ("SCORE", f"{self.score:06d}")]
        for i, (a, b) in enumerate(rows):
            if self.t > 0.3 + i * 0.25:
                y = 104 + i * 16
                font.draw(surf, a, 150, y, GOLD if a == "SCORE" else GREY, 1)
                font.draw(surf, b, 330, y, CREAM if a == "SCORE" else WHITE, 1, align="right")
        nxt = STAGES[self.index + 1]
        font.draw(surf, "NEXT", W // 2, 184, LAVENDER, 1, align="center")
        font.draw(surf, f"STAGE {self.index + 2}  {nxt.name}", W // 2, 196, WHITE, 1, align="center")
        surf.blit(gfx.brick_floor(W, 30), (0, H - 30))
        k = self.knight
        k.body.x = (self.t * 60) % (W + 40) - 20
        k.body.y = H - 30 - 16
        k.draw(surf, 0, 0)
        if self.t > 0.8 and int(self.t * 3) % 2 == 0:
            font.draw(surf, "PRESS SPACE TO CONTINUE", W // 2, 214, CREAM, 1, OUTLINE, align="center")


class GameOverScene(Scene):
    def __init__(self, game, index):
        super().__init__(game)
        self.index = index
        self.sel = 0
        game.audio.music(None)

    def update(self, dt, inp):
        super().update(dt, inp)
        self.sel = nav(inp, self.sel, 2, self.game.audio)
        if self.t > 0.6 and (inp.hit("confirm") or inp.hit("attack")):
            self.game.audio.play("select")
            if self.sel == 0:
                self.game.session.score = self.game.session.stage_start_score
                self.game.switch(GameplayScene(self.game, self.index))
            else:
                self.game.to_title()

    def draw(self, surf):
        surf.fill((10, 4, 10))
        for i in range(30):
            x = (i * 71) % W
            y = (i * 43 + int(self.t * 10)) % H
            surf.fill((60, 20, 40), (x, y, 1, 2))
        font.draw(surf, "GAME OVER", W // 2, 60, RED, 4, DRED, align="center")
        s = art.sprite("skull")
        big = pygame.transform.scale(s, (s.get_width() * 4, s.get_height() * 4))
        surf.blit(big, (W // 2 - big.get_width() // 2, 104 + int(math.sin(self.t * 2) * 2)))
        font.draw(surf, f"STAGE {self.index + 1} - {STAGES[self.index].name}", W // 2, 140, GREY, 1, align="center")
        menu(surf, ["RETRY STAGE", "TITLE"], self.sel, 196, 164, self.t, 20, 1)


class EndingScene(Scene):
    LINES = [
        "THE DEMON KING HAS FALLEN.",
        "",
        "DAWN BREAKS OVER THE CURSED LANDS",
        "FOR THE FIRST TIME IN A HUNDRED YEARS.",
        "",
        "THE LITTLE SKULL KNIGHT SHEATHES HIS SWORD",
        "AND WALKS TOWARD THE RISING SUN.",
    ]

    def __init__(self, game):
        super().__init__(game)
        self.knight = Player(-20, 0)
        self.mount = gfx.mountains(W + 40, 60, 99, (70, 50, 96), 8)
        self.mount2 = gfx.mountains(W + 40, 44, 98, (44, 32, 66), 11)
        self.tower = gfx.castle_tower(col=(40, 30, 60))
        self.floor = gfx.brick_floor(W, 30, 9)
        game.audio.music("ending")
        s = game.session
        self.final = s.score + 2000

    def update(self, dt, inp):
        super().update(dt, inp)
        k = self.knight
        k.anim += dt
        k.body.on_ground = True
        if k.body.x < W // 2 - 5:
            k.body.x += 34 * dt
            k.body.vx = 34
        else:
            k.body.vx = 0
        if self.t > 4 and (inp.hit("confirm") or inp.hit("attack")):
            self.game.audio.play("select")
            self.game.to_title()

    def draw(self, surf):
        # dawn sky
        rise = min(1.0, self.t / 8)
        top = (20, 14, 38)
        bot = (int(120 + 110 * rise), int(80 + 120 * rise), int(140 + 50 * rise))
        for y in range(H):
            k = (y / H) ** 1.4
            band = int(k * 10) / 10
            surf.fill([int(top[i] + (bot[i] - top[i]) * band) for i in range(3)], (0, y, W, 1))
        sun_y = int(190 - rise * 60)
        pygame.draw.circle(surf, (255, 220, 170), (W // 2 + 80, sun_y), 26)
        pygame.draw.circle(surf, (255, 246, 214), (W // 2 + 80, sun_y), 20)
        for i in range(6):
            a = self.t * 0.2 + i * math.pi / 3
            x = W // 2 + 80 + math.cos(a) * 40
            y = sun_y + math.sin(a) * 40
            surf.fill(CREAM, (int(x), int(y), 2, 2))
        surf.blit(self.mount, (-10, H - 30 - 60))
        surf.blit(self.mount2, (-20, H - 30 - 44))
        surf.blit(self.tower, (W - 90, H - 30 - 96))
        surf.blit(self.floor, (0, H - 30))
        k = self.knight
        k.body.y = H - 30 - 16
        k.draw(surf, 0, 0)
        font.draw(surf, "THE END", W // 2, 18, CREAM, 3, (92, 72, 136), align="center")
        y = 54
        shown = int(self.t * 1.4)
        for i, ln in enumerate(self.LINES):
            if i < shown:
                font.draw(surf, ln, W // 2, y, WHITE, 1, OUTLINE, align="center")
            y += 11
        s = self.game.session
        if self.t > 5:
            tt = s.total_time
            font.draw(surf, f"FINAL SCORE {self.final:06d}   TIME {int(tt // 60)}:{int(tt % 60):02d}   FALLS {s.deaths}",
                      W // 2, 140, GOLD, 1, OUTLINE, align="center")
            font.draw(surf, "THANK YOU FOR PLAYING 5-BIT!", W // 2, 156, CREAM, 1, OUTLINE, align="center")
        if self.t > 4 and int(self.t * 2) % 2 == 0:
            font.draw(surf, "PRESS SPACE", W // 2, H - 44, WHITE, 1, OUTLINE, align="center")
