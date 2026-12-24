"""Screens: title, how-to-play, options, gameplay (intro/pause/death/clear),
stage clear, game over, the ending, name entry and the ranking table."""
import math
import pygame

from .settings import (W, H, BLACK, NIGHT, PURPLE, LAVENDER, CREAM, GOLD, WHITE, GREY, OUTLINE,
                       RED, DRED)
from . import font, art, hud, gfx, scoring, textfont
from .ranking import clean_name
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
        self.results = []      # one dict per cleared stage (see stage_result)
        self.continues = 0     # retries after a game over / restart
        self.finished = False  # beat the Demon King
        self.recorded = False  # already written to the ranking


def stage_result(session, stage):
    """Award the clear bonuses for a finished stage and remember the breakdown."""
    p = stage.player
    rows, g = scoring.clear_bonuses(stage.number, stage.time, p.hp, p.hits_taken)
    gained = session.score - session.stage_start_score
    session.score += sum(v for _, v in rows)
    res = {"number": stage.number, "name": stage.name, "time": stage.time, "hits": p.hits_taken,
           "max_chain": stage.chain.best, "kills": stage.chain.kills, "earned": gained,
           "bonuses": rows, "grade": g, "score": session.score}
    session.results.append(res)
    return res


def fmt_time(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def finish_run(game):
    """End of a run (ending or giving up): name entry if it ranks, else the table/title."""
    s = game.session
    if s.recorded:
        game.to_title()
        return
    s.recorded = True
    if game.ranking.rank_for(s.score) is not None:
        game.switch(NameEntryScene(game))
    else:
        game.switch(RankingScene(game, None))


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
    ITEMS = ["START", "RANKING", "HOW TO PLAY", "OPTION", "EXIT"]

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
            elif it == "RANKING":
                self.game.switch(RankingScene(self.game, None, back=self))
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
        menu(surf, self.ITEMS, self.sel, 196, 118, self.t, 17)
        font.draw(surf, f"HI-SCORE {self.game.ranking.high:06d}", W // 2, 10, GOLD, 1, OUTLINE, align="center")
        if int(self.t * 2) % 2 == 0:
            font.draw(surf, "W/S: 선택   SPACE: 확인", W // 2, H - 10, (170, 160, 200), 1, OUTLINE, align="center")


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
class OpeningScene(Scene):
    """A rib bone rolls into the Demon King's castle, the skeleton follows, the door slams."""
    LINES = [
        "굴러간 갈비뼈 하나 주우러 들어왔을 뿐인데.",
        "여기 주인이 마왕이라고?",
        "뼈는 찾았는데, 나가는 길을 못 찾겠어.",
    ]
    FLOOR_Y = H - 34
    DOOR_X = W - 150 + 64          # centre of the tower door
    SLAM_T = 6.2

    def __init__(self, game):
        super().__init__(game)
        self.stars_surf, _ = gfx.starfield(W, 150, 40, 41)
        self.mount = gfx.mountains(W + 40, 56, 21, (34, 26, 52), 8)
        self.tower = pygame.transform.scale_by(gfx.castle_tower(), 2)
        self.floor = gfx.brick_floor(W, 34, 7)
        self.knight = Player(-60, 0)
        self.slammed = False
        self.shake = 0.0
        game.audio.music("title")

    def bone_x(self):
        return min(self.DOOR_X, -10 + self.t * 150)

    def update(self, dt, inp):
        super().update(dt, inp)
        k = self.knight
        k.anim += dt
        k.body.on_ground = True
        if self.t > 0.9 and k.body.x < self.DOOR_X + 10:
            k.body.x += 105 * dt          # scrambling after the bone
            k.body.vx = 105
            k.facing = 1
        else:
            k.body.vx = 0
        if not self.slammed and self.t > self.SLAM_T:
            self.slammed = True
            self.shake = 0.35
            self.game.audio.play("door")
        self.shake = max(0.0, self.shake - dt)
        if self.t > 0.6 and (inp.hit("confirm") or inp.hit("attack")):
            self.game.audio.play("select")
            self.game.switch(GameplayScene(self.game, 0))

    def draw(self, surf):
        surf.fill((14, 10, 26))
        surf.blit(self.stars_surf, (0, 0))
        pygame.draw.circle(surf, (236, 226, 240), (282, 34), 14)
        pygame.draw.circle(surf, (14, 10, 26), (288, 30), 12)
        ox = int(math.sin(self.t * 60) * 3 * self.shake / 0.35)
        surf.blit(self.mount, (-20 + ox, self.FLOOR_Y - 56))
        tx = W - 150 + ox
        surf.blit(self.tower, (tx, self.FLOOR_Y - 192))
        door = pygame.Rect(tx + 50, self.FLOOR_Y - 42, 28, 42)
        if self.slammed:
            pygame.draw.circle(surf, (70, 42, 30), (door.centerx, door.y + 2), 14)
            surf.fill((70, 42, 30), door)
            for x in range(door.x + 4, door.right, 6):
                surf.fill((44, 26, 20), (x, door.y - 8, 1, door.h + 8))
            surf.fill(GOLD, (door.centerx + 5, door.y + 22, 2, 2))
        else:
            # warm light spilling out of the open door
            pygame.draw.circle(surf, (120, 40, 40), (door.centerx, door.y + 2), 14)
            surf.fill((120, 40, 40), door)
        surf.blit(self.floor, (ox, self.FLOOR_Y))
        # the runaway rib bone
        if self.bone_x() < self.DOOR_X - 4:
            bx, by = int(self.bone_x()), self.FLOOR_Y - 5
            a = self.t * 14
            for i in range(-2, 3):
                x = bx + int(math.cos(a) * i * 2)
                y = by + int(math.sin(a) * i * 2) - (1 if abs(i) == 2 else 0)
                surf.fill(OUTLINE, (x - 1, y - 1, 4, 4))
            for i in range(-2, 3):
                x = bx + int(math.cos(a) * i * 2)
                y = by + int(math.sin(a) * i * 2) - (1 if abs(i) == 2 else 0)
                surf.fill(CREAM, (x, y, 2, 2))
        k = self.knight
        if k.body.x < self.DOOR_X - 10:
            k.body.y = self.FLOOR_Y - 16
            k.draw(surf, -ox, 0)
            if 2.0 < self.t < 2.8:
                font.draw(surf, "?!", int(k.body.cx) + ox, int(k.body.y) - 14, WHITE, 1, OUTLINE,
                          align="center")
        # narration, one line at a time
        for i, ln in enumerate(self.LINES):
            appear = 1.2 + i * 1.8
            if self.t > appear:
                font.draw(surf, ln, 24, 30 + i * 16, CREAM if i < 2 else WHITE, 1, OUTLINE)
        if self.t > self.SLAM_T + 0.6 and int(self.t * 2) % 2 == 0:
            font.draw(surf, "SPACE", W // 2, H - 14, CREAM, 1, OUTLINE, align="center")


class HowToScene(Scene):
    PAGES = [
        ("CONTROLS", [
            ("A / D", "왼쪽 / 오른쪽 이동"),
            ("W", "점프 (길게 누르면 더 높이)"),
            ("S", "슬라이딩 / 발판에서 내려가기 / 사다리 내려가기"),
            ("SPACE", "칼 공격 - 3번 연속 누르면 콤보"),
            ("E", "조사하기 (문, 레버, 상자, 표지판)"),
            ("ESC", "일시정지"),
        ]),
        ("THE FIVE STAGES", [
            ("1 CASTLE", "전투: 몬스터를 모두 처치"),
            ("2 FOREST", "러너: 점프와 슬라이딩으로 빨라지는 숲 통과"),
            ("3 PRISON", "퍼즐: 어둠 속에서 열쇠를 찾아 탈출"),
            ("4 LAVA", "플랫폼: 용암 위를 정확한 점프로 건너기"),
            ("5 THRONE", "보스: 공격을 피하고 마왕이 무릎 꿇으면 공격"),
        ]),
        ("TIPS", [
            ("HEARTS", "하트는 5개. 몬스터가 가끔 하트를 떨어뜨림"),
            ("SOULS", "영혼을 모으면 추가 점수"),
            ("COMBO", "세 번째 칼 공격은 2배 피해"),
            ("SLASH", "칼로 마법 구슬을 부술 수 있음"),
            ("GAME OVER", "지금 스테이지부터 다시 도전 가능"),
        ]),
        ("SCORE", [
            ("CHAIN", "빠르게 연속 처치하면 점수 최대 x5"),
            ("TIME", "기준 시간보다 빨리 깨면 시간 보너스"),
            ("HEARTS", "클리어할 때 남은 하트 1개당 +200"),
            ("NO DAMAGE", "한 번도 맞지 않으면 +2000"),
            ("GRADE", "등급 보너스 S +3000  A +1500  B +500  C 0"),
            ("ALL CLEAR", "+5000, 재도전 없이 깨면 +3000 추가"),
            ("RANKING", "모든 기록 저장 (W/S로 넘겨 보기), 한글 이름 입력 가능"),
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
        gap = 18 if len(rows) <= 6 else 15
        for key, desc in rows:
            font.draw(surf, key, r.x + 22, y, GOLD, 1)
            font.draw(surf, desc, r.x + 112, y, WHITE, 1)
            y += gap
        # page dots
        for i in range(len(self.PAGES)):
            col = CREAM if i == self.page else PURPLE
            surf.fill(col, (W // 2 - 14 + i * 10, r.bottom - 26, 5, 5))
        font.draw(surf, "D / SPACE: 다음   A: 이전   ESC: 닫기", W // 2, r.bottom - 14, GREY, 1, align="center")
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
                self.game.audio.set_sfx(o["sfx"])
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
        self.game.audio.pause_ambient(self.mode == "paused")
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
                    self.game.session.continues += 1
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
                self.result = stage_result(self.game.session, st)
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
                    self.game.switch(StageClearScene(self.game, self.index, self.result))

    def draw(self, surf):
        st = self.stage
        st.draw(surf)
        if self.mode == "intro":
            dim = pygame.Surface((W, H), pygame.SRCALPHA)
            dim.fill((6, 4, 12, 120))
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
                font.draw(surf, ln, W // 2, r.y + 84 + i * 12, GREY, 1, align="center")
            if self.t > 0.8 and int(self.t * 3) % 2 == 0:
                font.draw(surf, "SPACE 키를 눌러 시작", W // 2, r.bottom + 10, CREAM, 1, OUTLINE, align="center")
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


GRADE_COL = {"S": (255, 214, 110), "A": (244, 224, 150), "B": (190, 170, 230), "C": (150, 140, 170)}


class StageClearScene(Scene):
    def __init__(self, game, index, result):
        super().__init__(game)
        self.index = index
        self.res = result
        par = scoring.PAR_TIME[result["number"]]
        self.rows = [("TIME", f"{fmt_time(result['time'])}  PAR {fmt_time(par)}"),
                     ("STAGE POINTS", f"{result['earned']}")]
        names = {"TIME": "TIME BONUS", "HEARTS": "HEART BONUS", "NO DAMAGE": "NO DAMAGE BONUS"}
        self.rows += [(names.get(label, "GRADE BONUS"), f"+{v}") for label, v in result["bonuses"]]
        self.rows.append(("MAX CHAIN", f"x{min(result['max_chain'], scoring.CHAIN_MAX)}"))
        self.rows.append(("SCORE", f"{result['score']:06d}"))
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
        font.draw(surf, f"STAGE {self.index + 1}", W // 2, 18, LAVENDER, 1, align="center")
        font.draw(surf, "STAGE CLEAR!", W // 2, 30, CREAM, 3, (92, 72, 136), align="center")
        font.draw(surf, self.res["name"], W // 2, 58, WHITE, 1, align="center")
        for i, (a, b) in enumerate(self.rows):
            if self.t > 0.3 + i * 0.18:
                y = 76 + i * 12
                last = a == "SCORE"
                font.draw(surf, a, 96, y, GOLD if last else GREY, 1)
                font.draw(surf, b, 300, y, CREAM if last else WHITE, 1, align="right")
        if self.t > 0.3 + len(self.rows) * 0.18:
            g = self.res["grade"]
            font.draw(surf, "GRADE", 370, 80, LAVENDER, 1, align="center")
            font.draw(surf, g, 370, 94, GRADE_COL[g], 7, (92, 72, 136), align="center")
        nxt = STAGES[self.index + 1]
        font.draw(surf, f"NEXT: STAGE {self.index + 2}  {nxt.name}", W // 2, 196, LAVENDER, 1, align="center")
        surf.blit(gfx.brick_floor(W, 30), (0, H - 30))
        k = self.knight
        k.body.x = (self.t * 60) % (W + 40) - 20
        k.body.y = H - 30 - 16
        k.draw(surf, 0, 0)
        if self.t > 0.8 and int(self.t * 3) % 2 == 0:
            font.draw(surf, "SPACE 키를 눌러 계속", W // 2, 212, CREAM, 1, OUTLINE, align="center")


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
            s = self.game.session
            if self.sel == 0:
                s.score = s.stage_start_score
                s.continues += 1
                self.game.switch(GameplayScene(self.game, self.index))
            else:
                finish_run(self.game)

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
        s = self.game.session
        font.draw(surf, f"SCORE {s.score:06d}", W // 2, 151, CREAM, 1, align="center")
        menu(surf, ["RETRY STAGE", "GIVE UP"], self.sel, 196, 170, self.t, 20, 1)
        if self.sel == 0:
            font.draw(surf, f"재도전하면 점수가 {s.stage_start_score:06d}점으로 돌아갑니다", W // 2, 216, GREY, 1, align="center")
        else:
            font.draw(surf, "게임을 끝내고 랭킹에 기록합니다", W // 2, 216, GREY, 1, align="center")


def draw_crown(surf, cx, bottom, crooked=True):
    """A small gold crown; crooked, it slumps one pixel lower every three columns."""
    shape = ["#...#...#",
             "##.###.##",
             "#########",
             "#########"]
    cells = [(x, len(shape) - y, row[x]) for y, row in enumerate(shape) for x in range(9)]
    for col_pass in (0, 1):
        for x, up, ch in cells:
            if ch != "#":
                continue
            px = cx - 4 + x
            py = bottom - up + (x // 3 if crooked else 0)
            if col_pass == 0:
                surf.fill(OUTLINE, (px - 1, py - 1, 3, 3))
            else:
                shine = up == len(shape) or (up == 2 and x % 2)
                surf.fill((255, 230, 120) if shine else GOLD, (px, py, 1, 1))
    surf.fill(RED, (cx, bottom - 2 + (1 if crooked else 0), 1, 1))


class EndingScene(Scene):
    # the ending plays in beats: walk in, first line, the crown drops, a pause, second line, score
    WALK_SPEED = 60
    CROWN_T = 5.0          # the crown drops onto the new king's head
    LINES = [              # (text, time it starts to fade in)
        ("문은 이제 언제든 열 수 있다.", 1.6),
        ("그런데, 나갈 이유가 사라졌다.", 7.0),
    ]
    PANEL_T = 9.5          # score panel
    FADE = 0.9

    def __init__(self, game):
        super().__init__(game)
        self.knight = Player(-20, 0)
        self.mount = gfx.mountains(W + 40, 60, 99, (70, 50, 96), 8)
        self.mount2 = gfx.mountains(W + 40, 44, 98, (44, 32, 66), 11)
        self.tower = gfx.castle_tower(col=(40, 30, 60))
        self.floor = gfx.brick_floor(W, 30, 9)
        game.audio.music("ending")
        s = game.session
        s.finished = True
        self.stage_bonus = sum(v for _, v in s.results[-1]["bonuses"]) if s.results else 0
        self.bonuses = scoring.final_bonuses(s.continues)
        s.score += sum(v for _, v in self.bonuses)
        self.final = s.score
        self.rank = game.ranking.rank_for(self.final)
        grades = [r["grade"] for r in s.results]
        self.grades = "".join(grades)
        self.crown_landed = False

    def update(self, dt, inp):
        super().update(dt, inp)
        k = self.knight
        k.anim += dt
        k.body.on_ground = True
        if k.body.x < W // 2 - 5:
            k.body.x += self.WALK_SPEED * dt
            k.body.vx = self.WALK_SPEED
        else:
            k.body.vx = 0
        if not self.crown_landed and self.t > self.CROWN_T + 0.45:
            self.crown_landed = True
            self.game.audio.play("clank")
        if self.t > 0.5 and (inp.hit("confirm") or inp.hit("attack")):
            if self.t < self.PANEL_T + 0.5:
                # first press: skip to the end of the scene (crown on, both lines and the score shown)
                self.t = self.PANEL_T + 0.5
                k.body.x = W // 2 - 5
                self.crown_landed = True
            else:
                self.game.audio.play("select")
                finish_run(self.game)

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
        if self.t > self.CROWN_T:
            ft = self.t - self.CROWN_T
            head = H - 30 - 17
            if ft < 0.45:
                y = head - 70 + 70 * (ft / 0.45) ** 2
                draw_crown(surf, int(k.body.cx) + 1, int(y), crooked=False)
            else:
                bounce = -2 if ft < 0.55 else 0
                draw_crown(surf, int(k.body.cx) + 1, head + 1 + bounce)
        font.draw(surf, "THE END", W // 2, 18, CREAM, 3, (92, 72, 136), align="center")
        for i, (ln, start) in enumerate(self.LINES):
            a = (self.t - start) / self.FADE
            if a > 0:
                img = font.render(ln, WHITE, 1, OUTLINE)
                img.set_alpha(int(255 * min(1.0, a)))
                surf.blit(img, (W // 2 - img.get_width() // 2, 56 + i * 22))
        s = self.game.session
        if self.t > self.PANEL_T:
            tt = s.total_time
            panel = pygame.Surface((W - 60, 56), pygame.SRCALPHA)
            panel.fill((10, 8, 18, 190))
            surf.blit(panel, (30, 138))
            parts = [f"BOSS CLEAR +{self.stage_bonus}"] + [f"{a} +{v}" for a, v in self.bonuses]
            font.draw(surf, "   ".join(parts), W // 2, 143, WHITE, 1, OUTLINE, align="center")
            font.draw(surf, f"FINAL SCORE {self.final:06d}   TIME {fmt_time(tt)}   GRADES {self.grades}",
                      W // 2, 155, GOLD, 1, OUTLINE, align="center")
            if self.rank is not None and int(self.t * 3) % 2 == 0:
                font.draw(surf, f"NEW RECORD! RANK {self.rank}", W // 2, 167, (255, 214, 110), 1, OUTLINE,
                          align="center")
            font.draw(surf, "5-BIT를 플레이해 주셔서 감사합니다!", W // 2, 179, CREAM, 1, OUTLINE, align="center")
        if self.t > self.PANEL_T + 0.5 and int(self.t * 2) % 2 == 0:
            font.draw(surf, "SPACE 키를 누르세요", W // 2, 202, WHITE, 1, OUTLINE, align="center")


# ---------------------------------------------------------------------------
class NameEntryScene(Scene):
    """Type a name with the keyboard (Korean IME included) for the ranking."""

    BOX = pygame.Rect(110, 108, W - 220, 22)

    def __init__(self, game):
        super().__init__(game)
        s = game.session
        self.score = s.score
        self.rank = game.ranking.rank_for(s.score)
        self.name = game.ranking.last_name
        self.composition = ""
        self.warn = 0.0
        self.stars_surf, _ = gfx.starfield(W, H, 60, 31)
        self.text_on = False
        game.audio.music("title")

    def start_text(self):
        if self.text_on:
            return
        self.text_on = True
        try:
            pygame.key.start_text_input()
            win = pygame.display.get_surface()
            sx = win.get_width() / W if win else 2
            sy = win.get_height() / H if win else 2
            r = self.BOX
            pygame.key.set_text_input_rect(pygame.Rect(int(r.x * sx), int(r.bottom * sy), int(r.w * sx), 20))
        except pygame.error:
            pass

    def stop_text(self):
        if self.text_on:
            self.text_on = False
            try:
                pygame.key.stop_text_input()
            except pygame.error:
                pass

    def update(self, dt, inp):
        super().update(dt, inp)
        self.start_text()
        self.warn = max(0.0, self.warn - dt)
        for chunk in inp.text:
            add = "".join(ch for ch in chunk if ch.isprintable())
            if add:
                self.name += add
                self.game.audio.play("move")
        self.composition = inp.composition
        if inp.key_hit(pygame.K_BACKSPACE) and self.name:
            self.name = self.name[:-1]
            self.game.audio.play("move")
        if inp.key_hit(pygame.K_DELETE):
            self.name = ""
        if self.t > 0.4 and (inp.key_hit(pygame.K_RETURN) or inp.key_hit(pygame.K_KP_ENTER)):
            if clean_name(self.name):
                self.game.audio.play("select")
                self.submit()
            else:
                self.warn = 1.2
                self.game.audio.play("hurt")

    def submit(self):
        self.stop_text()
        s = self.game.session
        stage = len(STAGES) if s.finished else s.stage_index + 1
        rank = self.game.ranking.add(clean_name(self.name), self.score, stage, s.finished, s.total_time)
        self.game.switch(RankingScene(self.game, rank))

    def draw(self, surf):
        surf.fill((8, 6, 14))
        surf.blit(self.stars_surf, (0, 0))
        r = pygame.Rect(70, 30, W - 140, 196)
        hud.frame(surf, r, (10, 8, 18, 240))
        font.draw(surf, "NEW HIGH SCORE!", W // 2, r.y + 12, GOLD, 2, (92, 72, 136), align="center")
        font.draw(surf, f"RANK {self.rank}    SCORE {self.score:06d}", W // 2, r.y + 36, CREAM, 1, align="center")
        textfont.draw(surf, "새 마왕의 이름은?  ENTER YOUR NAME", W // 2, r.y + 58, LAVENDER, align="center")
        # text box: typed name + IME composition (underlined) + caret; long names scroll left
        box = self.BOX
        pygame.draw.rect(surf, (20, 16, 32), box)
        pygame.draw.rect(surf, MENU_SEL if self.warn <= 0 else RED, box, 1)
        name_img = textfont.render(self.name, WHITE) if self.name else None
        comp_img = textfont.render(self.composition, MENU_SEL) if self.composition else None
        nw = name_img.get_width() if name_img else 0
        cw = comp_img.get_width() if comp_img else 0
        inner = pygame.Rect(box.x + 5, box.y + 4, box.w - 10, box.h - 6)
        scroll = max(0, nw + cw + 3 - inner.w)
        clip = surf.get_clip()
        surf.set_clip(inner)
        x = inner.x - scroll
        if name_img:
            surf.blit(name_img, (x, inner.y))
        if comp_img:
            surf.blit(comp_img, (x + nw, inner.y))
            surf.fill(MENU_SEL, (x + nw, inner.y + 12, cw, 1))
        if int(self.t * 2.5) % 2 == 0:
            surf.fill(MENU_SEL, (x + nw + cw + 1, inner.y, 1, 11))
        surf.set_clip(clip)
        if scroll:
            surf.fill(GREY, (box.x + 2, box.y + 4, 1, box.h - 8))
        textfont.draw(surf, f"{len(self.name)}자", box.right, box.bottom + 5, GREY, align="right")
        if self.warn > 0:
            textfont.draw(surf, "이름을 한 글자 이상 입력하세요", W // 2, box.bottom + 18, RED, align="center")
        textfont.draw(surf, "한글 / 영문 / 숫자 입력 가능 (한/영 키로 전환)", W // 2, r.bottom - 40, GREY, align="center")
        textfont.draw(surf, "ENTER 확인   BACKSPACE 지우기   DELETE 전체 지우기", W // 2, r.bottom - 26, GREY,
                      align="center")


class RankingScene(Scene):
    """The whole table, ROWS at a time (W/S scrolls, A/D jumps a page).
    `highlight` is the 1-based rank just entered (or None); the view starts on it."""
    ROWS = 10

    def __init__(self, game, highlight, back=None):
        super().__init__(game)
        self.highlight = highlight
        self.back = back
        self.top = 0
        if highlight:
            self.top = self.clamp_top(highlight - 1 - self.ROWS // 2)
        self.stars_surf, _ = gfx.starfield(W, H, 60, 53)
        if back is None:
            game.audio.music("title")

    def clamp_top(self, top):
        return max(0, min(top, len(self.game.ranking.entries) - self.ROWS))

    def update(self, dt, inp):
        super().update(dt, inp)
        step = (inp.hit("down") - inp.hit("up")) + self.ROWS * (inp.hit("right") - inp.hit("left"))
        if step:
            top = self.clamp_top(self.top + step)
            if top != self.top:
                self.top = top
                self.game.audio.play("select")
        if self.t > 0.2 and (inp.hit("confirm") or inp.hit("attack") or inp.hit("back")):
            self.game.audio.play("select")
            if self.back is not None:
                self.game.switch(self.back)
            else:
                self.game.to_title()

    def draw(self, surf):
        if isinstance(self.back, TitleScene):
            self.back.t = self.t
            draw_title_backdrop(surf, self.back)
        else:
            surf.fill((8, 6, 14))
            surf.blit(self.stars_surf, (0, 0))
        r = pygame.Rect(40, 12, W - 80, H - 30)
        hud.frame(surf, r, (10, 8, 18, 240))
        font.draw(surf, "RANKING", W // 2, r.y + 10, CREAM, 2, (92, 72, 136), align="center")
        cols = [(r.x + 14, "RANK", "left"), (r.x + 48, "NAME", "left"), (r.x + 218, "SCORE", "right"),
                (r.x + 264, "STAGE", "right"), (r.x + 304, "TIME", "right"), (r.right - 14, "DATE", "right")]
        name_w = cols[2][0] - 44 - cols[1][0]
        y = r.y + 34
        for x, label, al in cols:
            font.draw(surf, label, x, y, LAVENDER, 1, align=al)
        surf.fill(PURPLE, (r.x + 14, y + 10, r.w - 28, 1))
        entries = self.game.ranking.entries
        if not entries:
            font.draw(surf, "아직 이 성의 주인은 아무도 없어", W // 2, r.y + 110, GREY, 1, align="center")
        for i in range(self.top, min(len(entries), self.top + self.ROWS)):
            e = entries[i]
            y = r.y + 50 + (i - self.top) * 15
            hi = self.highlight == i + 1
            if hi:
                if int(self.t * 4) % 2 == 0:
                    surf.fill((60, 46, 92), (r.x + 12, y - 3, r.w - 24, 13))
                col = MENU_SEL
            else:
                col = GOLD if i == 0 else (WHITE if i < 3 else (200, 192, 220))
            vals = [f"{i + 1:>2}", None, f"{e['score']:06d}",
                    "CLEAR" if e["clear"] else f"{e['stage']}/5", fmt_time(e["time"]), e["date"][2:]]
            for (x, _, al), v in zip(cols, vals):
                if v is not None:
                    font.draw(surf, v, x, y, col, 1, align=al)
            # names: any script and length; long ones scroll inside the column
            textfont.draw_clipped(surf, e["name"], cols[1][0], y, name_w, col, t=self.t + i * 0.7)
            if i == 0:
                surf.blit(art.sprite("skull"), (r.x + 30, y - 1))
        if len(entries) > self.ROWS:
            last = min(len(entries), self.top + self.ROWS)
            font.draw(surf, f"{self.top + 1}-{last} / {len(entries)}   W/S: 넘겨 보기   A/D: 10명씩",
                      W // 2, r.bottom - 26, GREY, 1, align="center")
            if self.top > 0:
                surf.fill(LAVENDER, (r.right - 9, r.y + 50, 3, 3))
            if last < len(entries):
                surf.fill(LAVENDER, (r.right - 9, r.y + 50 + (self.ROWS - 1) * 15 + 4, 3, 3))
        if self.t > 0.4 and int(self.t * 2) % 2 == 0:
            font.draw(surf, "SPACE 키를 눌러 돌아가기", W // 2, r.bottom - 12, CREAM, 1, OUTLINE, align="center")
