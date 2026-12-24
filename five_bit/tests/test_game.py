"""Automated tests for 5-BIT.  Run from the project folder:

    python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from harness import make_game, run, start_stage, fresh_ranking, DT  # noqa: E402
from planner import bfs_reach, beam_reach  # noqa: E402

import pygame  # noqa: E402
from fivebit import scenes, scoring  # noqa: E402
from fivebit.ranking import Ranking  # noqa: E402
from fivebit.core import TileMap, SOLID, ONEWAY, LADDER, LAVA, Body, move_body  # noqa: E402
from fivebit.settings import TILE  # noqa: E402
from fivebit.stages.castle import CastleStage  # noqa: E402
from fivebit.stages.forest import ForestStage  # noqa: E402
from fivebit.stages.prison import PrisonStage  # noqa: E402
from fivebit.stages.lava import LavaStage  # noqa: E402
from fivebit.stages.boss import BossStage, MAX_HP  # noqa: E402
from fivebit.stages import boss as boss_mod  # noqa: E402


def type_keys(game, text=None, compose=None, key=None, frames=1):
    """One frame of keyboard typing: committed text, IME composition and/or a raw key."""
    game.input.begin_frame()
    if text is not None:              # SDL order: TEXTINPUT (commit), then TEXTEDITING
        game.input.type_text(text)
    if compose is not None:
        game.input.compose(compose)
    if key is not None:
        game.input.key(key)
    game.step(DT)
    run(game, frames)


def press_once(game, action, frames=1):
    game.input.begin_frame()
    game.input.press(action)
    game.step(DT)
    game.input.release(action)
    run(game, frames)


class TestScoring(unittest.TestCase):
    def test_chain_multiplier_and_timeout(self):
        g, st = start_stage(0)
        g.session.score = 0
        st.add_kill(100, 50, 50)
        st.add_kill(100, 50, 50)
        st.add_kill(100, 50, 50)
        self.assertEqual(g.session.score, 100 + 200 + 300)
        self.assertEqual(st.chain.mult, 3)
        st.update(scoring.CHAIN_WINDOW + 0.1, g.input)
        self.assertEqual(st.chain.count, 0)
        st.add_kill(100, 50, 50)
        self.assertEqual(g.session.score, 700)
        for _ in range(10):
            st.add_kill(10, 50, 50)
        self.assertEqual(st.chain.mult, scoring.CHAIN_MAX)
        self.assertEqual(st.chain.best, 11)
        surf = pygame.Surface((480, 270))
        st.draw(surf)  # HUD with the chain meter

    def test_real_kills_build_a_chain(self):
        g, st = start_stage(0)
        g.session.score = 0
        for e in [e for e in st.enemies if e.counted][:3]:
            e.take_hit(99, 1, 0, st)
        self.assertEqual(st.chain.kills, 3)
        self.assertEqual(st.chain.best, 3)

    def test_clear_bonuses_and_grades(self):
        rows, g = scoring.clear_bonuses(1, 20, 5, 0)
        d = dict(rows)
        self.assertEqual(g, "S")
        self.assertEqual(d["HEARTS"], 1000)
        self.assertEqual(d["NO DAMAGE"], 2000)
        self.assertEqual(d["GRADE S"], 3000)
        self.assertGreater(d["TIME"], 0)
        rows, g = scoring.clear_bonuses(1, 999, 1, 4)
        d = dict(rows)
        self.assertEqual(g, "C")
        self.assertEqual((d["TIME"], d["NO DAMAGE"], d["GRADE C"]), (0, 0, 0))
        self.assertEqual(scoring.grade(1, 40, 1), "A")
        self.assertEqual(scoring.grade(1, 70, 3), "B")
        self.assertEqual(dict(scoring.final_bonuses(2))["NO CONTINUE"], 0)

    def test_hits_taken_lower_the_result(self):
        g, st = start_stage(0)
        st.player.hurt(1)
        st.complete()
        run(g, 10)
        res = g.session.results[-1]
        self.assertEqual(res["hits"], 1)
        self.assertNotEqual(res["grade"], "S")
        self.assertEqual(dict(res["bonuses"])["NO DAMAGE"], 0)
        run(g, 80)
        self.assertIsInstance(g.scene, scenes.StageClearScene)
        run(g, 120)  # all rows and the grade drawn


class TestRanking(unittest.TestCase):
    def test_sorting_no_limit_and_persistence(self):
        r = fresh_ranking()
        self.assertEqual(r.high, 0)
        self.assertIsNone(r.rank_for(0))
        for i, sc in enumerate([500, 3000, 1000, 2000, 100, 900, 800, 700, 600, 400]):
            r.add(f"P{i}", sc, 2, False, 60)
        self.assertEqual([e["score"] for e in r.entries][:3], [3000, 2000, 1000])
        self.assertEqual(len(r.entries), 10)
        self.assertEqual(r.rank_for(50), 11, "no size limit: the 11th place is kept")
        self.assertEqual(r.rank_for(2500), 2)
        self.assertEqual(r.add("abc", 2500, 5, True, 180), 2)
        self.assertEqual(len(r.entries), 11)
        self.assertIn(100, [e["score"] for e in r.entries])
        again = Ranking(r.path)
        self.assertEqual(again.entries, r.entries)
        self.assertEqual(again.last_name, "abc")
        self.assertEqual(again.entries[1]["name"], "abc")
        self.assertEqual(r.add("low", 50, 1, False, 30), 12)
        self.assertEqual(len(Ranking(r.path).entries), 12)

    def test_damaged_file_is_ignored(self):
        r = fresh_ranking()
        with open(r.path, "w") as f:
            f.write("{not json")
        self.assertEqual(Ranking(r.path).entries, [])
        with open(r.path, "w") as f:
            f.write('{"entries": [{"name": "OK", "score": 10}, {"score": "x"}, 5]}')
        self.assertEqual([e["name"] for e in Ranking(r.path).entries], ["OK"])

    def test_give_up_after_game_over_enters_ranking(self):
        g, st = start_stage(1)
        g.session.score = 1234
        st.player.hurt(99)
        run(g, 200)
        self.assertIsInstance(g.scene, scenes.GameOverScene)
        g.scene.sel = 1
        press_once(g, "confirm", 40)
        self.assertIsInstance(g.scene, scenes.NameEntryScene)
        self.assertEqual(g.scene.name, "KNIGHT", "starts with the default / last name")
        type_keys(g, key=pygame.K_BACKSPACE)
        self.assertEqual(g.scene.name, "KNIGH")
        run(g, 30)
        # SPACE and E type text here; they must not submit the name
        type_keys(g, text=" ", key=pygame.K_SPACE)
        type_keys(g, text="e", key=pygame.K_e)
        self.assertIsInstance(g.scene, scenes.NameEntryScene)
        type_keys(g, key=pygame.K_RETURN, frames=40)
        self.assertIsInstance(g.scene, scenes.RankingScene)
        e = g.ranking.entries[0]
        self.assertEqual((e["name"], e["score"], e["stage"], e["clear"]), ("KNIGH e", 1234, 2, False))

    def test_empty_name_is_refused_and_long_names_have_no_limit(self):
        g, st = start_stage(0)
        g.session.score = 777
        st.player.hurt(99)
        run(g, 200)
        g.scene.sel = 1
        press_once(g, "confirm", 40)
        type_keys(g, key=pygame.K_DELETE)
        run(g, 30)
        type_keys(g, text="   ")
        type_keys(g, key=pygame.K_RETURN, frames=5)
        self.assertIsInstance(g.scene, scenes.NameEntryScene, "blank name is not accepted")
        self.assertGreater(g.scene.warn, 0)
        long_name = "아주아주긴이름의해골기사" * 8 + " the Brave Skull Knight of the Cursed Lands"
        type_keys(g, key=pygame.K_DELETE)
        type_keys(g, text=long_name)
        surf = pygame.Surface((480, 270))
        g.scene.draw(surf)                       # box scrolls instead of overflowing
        type_keys(g, key=pygame.K_RETURN, frames=40)
        self.assertIsInstance(g.scene, scenes.RankingScene)
        self.assertEqual(g.ranking.entries[0]["name"], long_name)
        self.assertEqual(Ranking(g.ranking.path).entries[0]["name"], long_name, "saved in full (UTF-8)")
        for _ in range(4):
            run(g, 40)
            g.scene.draw(surf)                   # long name scrolls inside its column

    def test_game_font_switches_to_korean_glyphs(self):
        from fivebit import font
        from fivebit.stages.prison import PrisonStage
        self.assertFalse(font.is_wide("SCORE 000100"))
        self.assertTrue(font.is_wide(PrisonStage.goal), "stage goals are written in Korean")
        ko = font.render("목표: 열쇠", (255, 255, 255), 1, (0, 0, 0))
        self.assertGreaterEqual(ko.get_height(), 9)
        self.assertEqual(font.text_width("가나", 2), 2 * font.text_width("가나"))
        lines = font.wrap(PrisonStage.tip, 30)
        self.assertGreater(len(lines), 1, "Korean text wraps by pixel width")
        for ln in lines:
            self.assertLessEqual(font.text_width(ln), 30 * 6)
        self.assertEqual(" ".join(lines), " ".join(PrisonStage.tip.split()))

    def test_korean_font_renders_hangul(self):
        from fivebit import textfont
        self.assertTrue(os.path.exists(textfont.FONT_PATH))
        img = textfont.render("해골기사", (255, 255, 255))
        self.assertGreater(img.get_width(), 30)
        lit = sum(1 for x in range(img.get_width()) for y in range(img.get_height())
                  if img.get_at((x, y))[:3] == (255, 255, 255))
        self.assertGreater(lit, 40, "Hangul glyphs must not be blank boxes")
        a = pygame.image.tobytes(textfont.render("해", (255, 255, 255)), "RGB")
        b = pygame.image.tobytes(textfont.render("골", (255, 255, 255)), "RGB")
        self.assertNotEqual(a, b, "different syllables need different glyphs")

    def test_eleventh_place_enters_and_the_table_scrolls(self):
        g, st = start_stage(0)
        for i in range(25):
            g.ranking.add("TOP", 90000 + i, 5, True, 100)
        g.session.score = 10
        st.player.hurt(99)
        run(g, 200)
        g.scene.sel = 1
        press_once(g, "confirm", 40)
        self.assertIsInstance(g.scene, scenes.NameEntryScene, "a full table still takes new names")
        type_keys(g, key=pygame.K_RETURN, frames=40)
        self.assertIsInstance(g.scene, scenes.RankingScene)
        self.assertEqual(g.scene.highlight, 26)
        self.assertEqual(g.scene.top, 16, "the view starts on the new record")
        press_once(g, "up", 2)
        self.assertEqual(g.scene.top, 15)
        press_once(g, "left", 2)
        self.assertEqual(g.scene.top, 5)
        press_once(g, "left", 2)
        self.assertEqual(g.scene.top, 0)
        press_once(g, "right", 2)
        press_once(g, "right", 2)
        self.assertEqual(g.scene.top, 16, "stops at the last page")
        g.scene.draw(pygame.Surface((480, 270)))

    def test_zero_score_skips_name_entry(self):
        g, st = start_stage(0)
        for i in range(10):
            g.ranking.add("TOP", 90000 + i, 5, True, 100)
        g.session.score = 0
        st.player.hurt(99)
        run(g, 200)
        g.scene.sel = 1
        press_once(g, "confirm", 40)
        self.assertIsInstance(g.scene, scenes.RankingScene)
        self.assertIsNone(g.scene.highlight)


class TestScenes(unittest.TestCase):
    def test_title_menu_and_screens_render(self):
        g = make_game()
        run(g, 40)
        self.assertIsInstance(g.scene, scenes.TitleScene)
        # ranking (empty) and back
        press_once(g, "down", 1)
        press_once(g, "confirm", 30)
        self.assertIsInstance(g.scene, scenes.RankingScene)
        press_once(g, "back", 30)
        self.assertIsInstance(g.scene, scenes.TitleScene)
        # how to play: page through all pages and back to title
        press_once(g, "down", 1)
        press_once(g, "confirm", 30)
        self.assertIsInstance(g.scene, scenes.HowToScene)
        for _ in range(len(scenes.HowToScene.PAGES)):
            press_once(g, "confirm", 30)
        self.assertIsInstance(g.scene, scenes.TitleScene)
        # options
        press_once(g, "down", 1)
        press_once(g, "confirm", 30)
        self.assertIsInstance(g.scene, scenes.OptionsScene)
        press_once(g, "confirm", 2)  # toggle music
        self.assertFalse(g.options["music"])
        press_once(g, "back", 30)
        self.assertIsInstance(g.scene, scenes.TitleScene)
        # start the game
        g.scene.sel = 0
        press_once(g, "confirm", 30)
        self.assertIsInstance(g.scene, scenes.OpeningScene)    # the rib-bone opening
        run(g, 60 * 7)
        self.assertIsInstance(g.scene, scenes.OpeningScene)    # waits for the player
        self.assertTrue(g.scene.slammed)
        press_once(g, "confirm", 30)
        self.assertIsInstance(g.scene, scenes.GameplayScene)
        self.assertEqual(g.scene.index, 0)

    def test_every_stage_runs_and_pauses(self):
        for i in range(5):
            g, st = start_stage(i)
            run(g, 120)
            press_once(g, "pause")
            self.assertEqual(g.scene.mode, "paused")
            t = st.time
            run(g, 30)
            self.assertEqual(st.time, t, "stage must freeze while paused")
            press_once(g, "pause")
            self.assertEqual(g.scene.mode, "play")

    def test_game_over_and_retry_restores_score(self):
        g, st = start_stage(0)
        g.session.score = 0
        st.add_score(500)
        st.player.hurt(99)
        run(g, 200)
        self.assertIsInstance(g.scene, scenes.GameOverScene)
        g.scene.sel = 0
        press_once(g, "confirm", 40)
        self.assertIsInstance(g.scene, scenes.GameplayScene)
        self.assertEqual(g.session.score, 0)
        self.assertEqual(g.session.continues, 1)

    def test_full_progression_to_ending(self):
        g, st = start_stage(0)
        for i in range(5):
            sc = g.scene
            self.assertIsInstance(sc, scenes.GameplayScene)
            self.assertEqual(sc.index, i)
            if sc.mode == "intro":
                run(g, 60)
                press_once(g, "confirm")
            sc.stage.complete()
            run(g, 80)
            if i < 4:
                self.assertIsInstance(g.scene, scenes.StageClearScene)
                run(g, 60)
                press_once(g, "confirm", 40)
        self.assertIsInstance(g.scene, scenes.EndingScene)
        s = g.session
        self.assertEqual(len(s.results), 5)
        self.assertTrue(s.finished)
        self.assertGreaterEqual(s.score, 5000 + 3000, "ALL CLEAR + NO CONTINUE bonuses")
        run(g, 400)
        press_once(g, "confirm", 40)
        # the first press only skips to the end of the ending (both lines, crown and score shown)
        self.assertIsInstance(g.scene, scenes.EndingScene)
        self.assertTrue(g.scene.crown_landed)
        press_once(g, "confirm", 40)
        # an empty table means any score ranks: enter a name
        self.assertIsInstance(g.scene, scenes.NameEntryScene)
        type_keys(g, key=pygame.K_DELETE)
        # Korean IME: composing shows but isn't committed until the IME commits it
        type_keys(g, compose="해")
        self.assertEqual((g.scene.name, g.scene.composition), ("", "해"))
        type_keys(g, compose="해고")
        type_keys(g, text="해", compose="고")       # IME moved on to the next syllable
        type_keys(g, key=pygame.K_RETURN)          # Enter while composing doesn't submit
        self.assertIsInstance(g.scene, scenes.NameEntryScene)
        type_keys(g, text="골")
        type_keys(g, text=" 기사 Knight")
        run(g, 20)
        type_keys(g, key=pygame.K_RETURN, frames=40)
        self.assertIsInstance(g.scene, scenes.RankingScene)
        self.assertEqual(g.scene.highlight, 1)
        e = g.ranking.entries[0]
        self.assertEqual((e["score"], e["clear"], e["stage"]), (s.score, True, 5))
        self.assertEqual(e["name"], "해골 기사 Knight")
        run(g, 30)
        press_once(g, "confirm", 40)
        self.assertIsInstance(g.scene, scenes.TitleScene)
        self.assertEqual(g.scene.__class__.ITEMS[1], "RANKING")

    def test_stages_are_different_game_types(self):
        """Each stage must use its own mechanics, not a reskin."""
        g = make_game()
        s = g.session
        a = g.audio
        castle = CastleStage(s, a, g.options)
        forest = ForestStage(s, a, g.options)
        prison = PrisonStage(s, a, g.options)
        lava = LavaStage(s, a, g.options)
        boss = BossStage(s, a, g.options)
        self.assertGreaterEqual(castle.total, 6)                       # combat: several enemy types
        self.assertIsNone(forest.tmap)                                  # endless generated runner
        self.assertGreater(forest.speed, 0)
        self.assertTrue(any(t.kind == "lever" for t in prison.things))  # interaction puzzle
        self.assertTrue(any(LADDER in row for row in prison.tmap.grid))
        self.assertGreaterEqual(len(lava.platforms), 3)                 # moving platforms
        self.assertTrue(lava.crumbles)                                  # crumbling bridge
        self.assertTrue(any(LAVA in row for row in lava.tmap.grid))
        self.assertEqual(boss.boss.hp, MAX_HP)                          # boss fight


class TestPhysics(unittest.TestCase):
    def tmap(self):
        rows = ["#........#",
                "#........#",
                "#...--...#",
                "#.....H..#",
                "#.....H..#",
                "##########"]
        return TileMap(rows, {"#": SOLID, "-": ONEWAY, "H": LADDER})

    def test_no_tunnelling_at_max_fall_speed(self):
        tm = self.tmap()
        b = Body(20, 0, 10, 16)
        for _ in range(240):
            move_body(b, DT, tm)
        self.assertTrue(b.on_ground)
        self.assertAlmostEqual(b.bottom, 5 * TILE, places=3)

    def test_rect_solids_ground_is_stable(self):
        b = Body(0, 0, 10, 16)
        ground = [pygame.Rect(-100, 100, 400, 50)]
        flags = []
        for _ in range(120):
            move_body(b, DT, None, ground)
            flags.append(b.on_ground)
        self.assertTrue(all(flags[-60:]), "standing on rect solids must not flicker")

    def test_one_way_platform(self):
        tm = self.tmap()
        b = Body(4 * TILE + 2, 0, 10, 16)       # fall onto the ledge from above
        for _ in range(120):
            move_body(b, DT, tm)
        self.assertEqual(round(b.bottom), 2 * TILE)
        b2 = Body(4 * TILE + 2, 4 * TILE, 10, 16)  # jump up through it from below
        b2.vy = -330
        for _ in range(12):
            move_body(b2, DT, tm)
        self.assertLess(b2.y, 2 * TILE)

    def test_player_climbs_ladder_and_stands_on_top(self):
        g, st = start_stage(2)
        st.enemies.clear()
        p = st.player
        # ladder at column 8 between the upper hall (floor row 8) and the lower hall
        p.body.x = 8 * TILE + 3
        p.body.y = 16 * TILE - 16
        for _ in range(140):
            g.input.begin_frame()
            g.input.press("up")
            g.step(DT)
        g.input.release("up")
        run(g, 30)
        self.assertLessEqual(p.body.bottom, 8 * TILE + 0.5)
        self.assertTrue(p.body.on_ground)
        self.assertFalse(p.climbing)


class TestStage1Castle(unittest.TestCase):
    def test_sleeping_bats_wake_under_the_knight_or_when_last(self):
        from fivebit.enemies import Bat
        g, st = start_stage(0)
        run(g, 30)
        bats = [e for e in st.enemies if isinstance(e, Bat)]
        st.player.body.x = bats[-1].body.cx - 8      # standing on the floor right below it
        run(g, 5)
        self.assertEqual(bats[-1].state, "fly")
        g, st = start_stage(0)
        run(g, 30)
        for e in st.enemies:
            if not isinstance(e, Bat):
                e.alive = False
        run(g, 2)
        self.assertTrue(all(e.state == "fly" for e in st.enemies if isinstance(e, Bat)))

    def test_melee_monsters_take_half_a_heart(self):
        g, st = start_stage(0)
        kinds = {e.kind: e.contact_dmg for e in st.enemies}
        self.assertEqual(kinds.get("cultist"), 1, "the mage still hits for a whole heart")
        for kind, dmg in kinds.items():
            if kind != "cultist":
                self.assertEqual(dmg, 0.5, kind)
        # a ghoul touching the knight leaves four and a half hearts
        p = st.player
        ghoul = next(e for e in st.enemies if e.kind == "ghoul")
        p.body.x, p.body.y = 3 * TILE, 14 * TILE - 16
        ghoul.body.x, ghoul.body.y = p.body.x, p.body.bottom - ghoul.body.h
        run(g, 3)
        self.assertEqual(p.hp, 4.5)
        surf = pygame.Surface((100, 20))
        from fivebit import hud
        hud.hearts(surf, p.hp, p.max_hp)       # draws a half heart without error

    def test_all_enemies_reachable(self):
        g, st = start_stage(0)
        for e in st.enemies:
            if e.kind == "bat":
                continue  # bats wake up and fly down to the knight
            target = e.rect.inflate(30, 24)
            self.assertTrue(bfs_reach(st, st.player, target, st.solids), f"{e.kind} at {e.rect} unreachable")

    def test_defeating_every_monster_clears_the_stage(self):
        g, st = start_stage(0)
        p = st.player
        guard = 0
        while st.remaining and guard < 6000:
            target = next(e for e in st.enemies if e.alive and e.counted)
            # bring the monster to the knight standing in the first hall
            p.body.x, p.body.y = 3 * TILE, 14 * TILE - 16
            p.body.vx = p.body.vy = 0
            p.facing = 1
            p.invuln = 999
            target.body.x = p.body.x + 16
            target.body.y = p.body.bottom - target.body.h
            if target.kind == "bat":
                target.state = "fly"
            g.input.begin_frame()
            if guard % 6 == 0:
                g.input.press("attack")
            else:
                g.input.release("attack")
            g.step(DT)
            guard += 1
        self.assertEqual(st.remaining, 0)
        run(g, 200)
        self.assertTrue(st.cleared)
        self.assertIsInstance(g.scene, scenes.StageClearScene)

    def test_combo_third_hit_is_stronger(self):
        g, st = start_stage(0)
        p = st.player
        dmg = []
        for k in range(3):
            g.input.begin_frame()
            g.input.press("attack")
            g.step(DT)
            g.input.release("attack")
            for _ in range(40):
                g.input.begin_frame()
                g.step(DT)
                if p.attack_box() is not None:
                    dmg.append((p.combo, p.damage()))
                    break
            g.input.begin_frame()
            g.input.press("attack")
            g.step(DT)
            g.input.release("attack")
            run(g, 3)
        self.assertIn((2, 2), dmg + [(p.combo, p.damage())])


class TestStage2Forest(unittest.TestCase):
    def test_reactive_bot_reaches_the_end(self):
        g, st = start_stage(1)
        bot = runner_bot(st)
        frames = 0
        speeds = []
        while not st.cleared and not st.player.dead and frames < 60 * 120:
            run(g, 30, bot)
            frames += 30
            speeds.append(st.speed)
        self.assertTrue(st.cleared, f"bot died at scroll {st.scroll:.0f}")
        self.assertGreater(max(speeds), speeds[0] * 1.6, "forest must speed up over time")

    def test_sliding_avoids_fallen_tree(self):
        g, st = start_stage(1)
        st.obstacles.clear()
        st.pits.clear()
        st.next_x = 10 ** 6
        b = st.player.body
        st.add("log", b.x + 90)
        g.input.begin_frame()
        g.input.press("down")
        for _ in range(60):
            g.step(DT)
            g.input.begin_frame()
        self.assertEqual(st.player.hp, st.player.max_hp)
        g.input.release("down")
        st.add("log", b.x + 90)
        run(g, 60)
        self.assertLess(st.player.hp, st.player.max_hp, "running into a log upright must hurt")


class TestStage3Prison(unittest.TestCase):
    def thing(self, st, kind, item=None):
        return next(t for t in st.things if t.kind == kind and (item is None or getattr(t, "item", None) == item))

    def test_climbing_a_ladder_creaks_on_each_rung(self):
        g, st = start_stage(2)
        played = []
        st.player.audio = type("A", (), {"play": lambda self, n: played.append(n)})()
        tm = st.tmap
        # the lowest rung of a ladder with floor beside it
        col, row = next((x, y) for y in range(tm.h - 1, 0, -1) for x in range(tm.w)
                        if tm.kind(x, y) == LADDER and tm.kind(x, y - 1) == LADDER)
        p = st.player
        p.body.x = col * TILE + TILE / 2 - p.body.w / 2
        p.body.y = (row + 1) * TILE - p.body.h - 1
        p.body.vx = p.body.vy = 0
        g.input.press("up")
        run(g, 40)
        g.input.release("up")
        self.assertTrue(p.climbing or p.body.y < row * TILE)
        self.assertGreaterEqual(played.count("ladder"), 2, played)

    def test_puzzle_cannot_be_skipped_and_can_be_solved(self):
        g, st = start_stage(2)
        st.update_solids()
        rusty = self.thing(st, "chest", "rusty_key").rect.inflate(12, 4)
        great = self.thing(st, "chest", "great_key").rect.inflate(12, 4)
        lever = self.thing(st, "lever").rect.inflate(16, 4)
        self.assertTrue(bfs_reach(st, st.player, lever, st.solids))
        self.assertFalse(bfs_reach(st, st.player, rusty, st.solids), "gate must block the rusty key")
        self.assertFalse(bfs_reach(st, st.player, great, st.solids), "cell must block the great key")
        self.assertFalse(bfs_reach(st, st.player, st.exit.rect, st.solids), "cell must block the exit")

        def use(thing):
            r = thing.rect
            st.player.body.x = r.centerx - 5
            st.player.body.y = r.bottom - 16
            st.player.body.vx = st.player.body.vy = 0
            run(g, 2)
            press_once(g, "interact", 2)

        use(self.thing(st, "exit"))
        self.assertFalse(st.exit.done, "great door must stay locked without the key")
        use(st.cell)
        self.assertFalse(st.cell.done, "cell must stay locked without the rusty key")
        use(self.thing(st, "lever"))
        run(g, 180)
        self.assertGreaterEqual(st.gate.lift, 34)
        st.update_solids()
        self.assertTrue(bfs_reach(st, st.player, rusty, st.solids))
        use(self.thing(st, "chest", "rusty_key"))
        self.assertIn("key", st.inventory)
        use(st.cell)
        self.assertTrue(st.cell.done)
        st.update_solids()
        self.assertTrue(bfs_reach(st, st.player, great, st.solids))
        self.assertTrue(bfs_reach(st, st.player, st.exit.rect, st.solids))
        use(self.thing(st, "chest", "great_key"))
        self.assertIn("gkey", st.inventory)
        run(g, 140)
        use(self.thing(st, "exit"))
        self.assertTrue(st.exit.done)
        run(g, 220)
        self.assertTrue(st.cleared)


class TestStage4Lava(unittest.TestCase):
    def test_portal_reachable_with_real_physics(self):
        g, st = start_stage(3)
        px, py = st.portal
        ok, layers = beam_reach(st, pygame.Rect(px - 10, py - 16, 20, 34), beam=60, chunk=8)
        self.assertTrue(ok, f"planner stuck after {layers} steps")

    def test_lava_respawns_at_checkpoint(self):
        g, st = start_stage(3)
        cp = st.checkpoints[0]
        p = st.player
        p.body.x, p.body.y = cp[0], cp[1]
        run(g, 5)
        self.assertTrue(cp[2])
        hp = p.hp
        p.body.x, p.body.y = 21 * TILE, 14 * TILE + 8   # into the lava
        run(g, 3)
        self.assertEqual(p.hp, hp - 1)
        self.assertAlmostEqual(p.body.x, cp[0], delta=2)

    def test_crumbling_block_falls_and_returns(self):
        g, st = start_stage(3)
        c = st.crumbles[0]
        p = st.player
        p.body.x, p.body.y = c.x + 2, c.y - 16
        p.invuln = 99
        run(g, 40)
        self.assertIn(c.state, ("fall", "gone"))
        p.body.x, p.body.y = 62 * TILE, 4 * TILE - 0
        run(g, 60 * 5)
        self.assertEqual(c.state, "solid")


class TestStage5Boss(unittest.TestCase):
    """The boss is a behind-the-knight duel: dodge each attack, strike when he kneels."""

    def _calm(self, st):
        st.orbs.clear(); st.waves.clear(); st.breaths.clear()
        st.pillars.clear(); st.meteors.clear()

    def _strike(self, g, st):
        st.player.invuln = 99
        st.knight.x = st.boss.x
        press_once(g, "attack", 14)

    def test_view_is_different_from_the_side_stages(self):
        g, st = start_stage(4)
        self.assertIsNone(getattr(st, "tmap", None), "no side-view tile map")
        self.assertTrue(hasattr(st, "knight") and hasattr(st.knight, "ducking"))
        self.assertLess(boss_mod.project(boss_mod.W / 2 + 100, 0)[0] - boss_mod.W / 2,
                        boss_mod.project(boss_mod.W / 2 + 100, 1)[0] - boss_mod.W / 2,
                        "things far away are drawn closer to the centre")

    def test_shield_phases_hearts_and_defeat(self):
        g, st = start_stage(4)
        b = st.boss
        run(g, 200)  # intro
        self.assertNotEqual(b.state, "intro")
        st.begin_attack("orbs")
        hp = b.hp
        self._strike(g, st)
        self.assertEqual(b.hp, hp, "boss must be shielded while attacking")
        phases, guard = set(), 0
        while b.state != "dying" and guard < 400:
            self._calm(st)
            if b.state != "roar":
                st.start("tired")
            self._strike(g, st)
            phases.add(b.phase)
            guard += 1
        self.assertEqual(phases, {1, 2, 3})
        run(g, 60 * 5)
        self.assertIsInstance(g.scene, scenes.EndingScene)

    def test_phase_change_drops_a_heart(self):
        g, st = start_stage(4)
        run(g, 200)
        st.player.hp = 3
        st.phase_up(2)
        self.assertEqual(len(st.hearts), 1)
        st.knight.x = st.hearts[0].px
        run(g, 90)
        self.assertEqual(st.player.hp, 4)

    def test_each_attack_has_its_own_escape(self):
        def trial(attack, act=None, move_to=None):
            g, st = start_stage(4)
            run(g, 200)
            st.start("idle")
            st.player.hp = 5
            st.knight.x = boss_mod.W / 2 + 40
            st.begin_attack(attack)
            hits = 0
            for f in range(60 * 6):
                inp = g.input
                inp.begin_frame()
                if move_to is not None:
                    tx = move_to(st)
                    if tx is not None and abs(tx - st.knight.x) > 4:
                        inp.press("right" if tx > st.knight.x else "left")
                    else:
                        inp.release("right"); inp.release("left")
                if act:
                    act(st, inp)
                before = st.player.hp
                g.step(DT)
                hits += before - st.player.hp
                st.player.invuln = 0          # count every hit
                if st.boss.state == "tired":
                    break
            self.assertEqual(st.boss.state, "tired", attack)
            return hits

        W = boss_mod.W
        # standing still gets hit
        self.assertGreater(trial("slam"), 0)
        self.assertGreater(trial("breath"), 0)
        self.assertGreater(trial("charge"), 0)

        def jump(st, inp):
            for wv in st.waves:
                if wv.t >= 0 and 0.12 < (1 - wv.z) * wv.dur < 0.2 and st.knight.on_ground:
                    inp.press("up"); return
            inp.release("up")

        def duck(st, inp):
            b = st.boss
            if st.breaths or (b.state == "breath_prep" and b.t > 0.8):
                inp.press("down")
            else:
                inp.release("down")

        def other_side(st):
            b = st.boss
            if b.state in ("charge_prep", "charge"):
                return W / 2 - b.side * 120
            return None

        self.assertEqual(trial("slam", act=jump), 0, "jump clears the shockwave")
        self.assertEqual(trial("breath", act=duck), 0, "ducking avoids the flame breath")
        self.assertEqual(trial("charge", move_to=other_side), 0, "the other side avoids the charge")

    def test_boss_speeds_up_with_phase(self):
        g, st = start_stage(4)
        b = st.boss
        m1 = b.speed_mult
        b.phase = 3
        self.assertGreater(b.speed_mult, m1)

    def test_every_attack_pattern_finishes(self):
        g, st = start_stage(4)
        b = st.boss
        run(g, 200)
        b.phase = 3
        for a in boss_mod.ATTACKS:
            st.begin_attack(a)
            for _ in range(60 * 8):
                st.player.invuln = 99
                run(g, 1)
                if b.state == "tired":
                    break
            self.assertEqual(b.state, "tired", f"attack {a} never finished")
            st.start("idle")

    def test_bot_beats_the_boss(self):
        """A bot that uses the intended dodge for each attack wins on several seeds."""
        for seed in range(4):
            g, st = start_stage(4)
            st.rng.seed(seed)
            won = False
            for f in range(60 * 150):
                g.input.begin_frame()
                boss_bot(st, g.input)
                g.step(DT)
                if st.player.dead:
                    break
                if st.cleared:
                    won = True
                    break
            self.assertTrue(won, f"seed {seed}: bot lost (hp {st.player.hp}, boss {st.boss.hp})")


def boss_bot(st, inp):
    """Plays the boss duel the way the hints say."""
    W = boss_mod.W
    k, b = st.knight, st.boss
    for a in ("left", "right", "up", "down", "attack"):
        inp.release(a)
    danger = [o.px for o in st.orbs if o.z > 0.35]
    danger += [p.px for p in st.pillars]
    danger += [m.px for m in st.meteors]
    target = None
    if b.state in ("charge_prep", "charge"):
        target = W / 2 - b.side * 120
    elif b.vulnerable:
        target = b.x
    elif any(abs(x - k.x) < 34 for x in danger):
        cands = [x for x in range(boss_mod.KX_MIN, boss_mod.KX_MAX + 1, 8)
                 if all(abs(x - d) > 40 for d in danger)]
        if cands:
            target = min(cands, key=lambda x: abs(x - k.x))
    elif st.hearts:
        target = st.hearts[0].px
    if target is not None and abs(target - k.x) > 4:
        inp.press("right" if target > k.x else "left")
    for wv in st.waves:
        if wv.t >= 0 and 0.12 < (1 - wv.z) * wv.dur < 0.2 and k.on_ground:
            inp.press("up")
    if st.breaths or (b.state == "breath_prep" and b.t > 0.8):
        inp.press("down")
    if b.vulnerable and abs(b.x - k.x) < boss_mod.REACH - 10 and not k.slashing:
        inp.press("attack")


def runner_bot(st):
    """Reactive bot: jumps over ground hazards, slides under trees, slashes bats."""
    state = {"hold": 0}

    def script(f, game):
        inp = game.input
        b = st.player.body
        ahead = []
        for o in st.obstacles:
            if o.alive and o.x + o.w > b.x - 2:
                ahead.append((o.x - (b.x + b.w), o.kind))
        for a, bb in st.pits:
            if bb > b.x:
                ahead.append((a - (b.x + b.w), "pit"))
        ahead.sort()
        sp = st.speed
        want_down = want_attack = False
        if ahead:
            d, k = ahead[0]
            if k == "log":
                want_down = d < sp * 0.25
            elif k == "bat":
                want_attack = d < 30
            elif d < sp * 0.17 + 6 and b.on_ground and state["hold"] == 0:
                state["hold"] = 20
        if state["hold"] > 0:
            inp.press("up")
            state["hold"] -= 1
        else:
            inp.release("up")
        if want_down:
            inp.press("down")
        else:
            inp.release("down")
        if want_attack and "attack" not in inp.held:
            inp.press("attack")
        else:
            inp.release("attack")
    return script


if __name__ == "__main__":
    unittest.main()
