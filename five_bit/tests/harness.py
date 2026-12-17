"""Headless helpers used by the automated tests and screenshot capture."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
# never touch the player's real ranking file from tests
import tempfile  # noqa: E402
os.environ["FIVEBIT_DATA_DIR"] = tempfile.mkdtemp(prefix="fivebit-test-")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pygame  # noqa: E402

from fivebit.game import Game  # noqa: E402
from fivebit import scenes  # noqa: E402
from fivebit.ranking import Ranking  # noqa: E402

DT = 1 / 60


def make_game(stage=None, mute=True):
    g = Game(start_stage=stage, mute=mute)
    g.ranking = fresh_ranking()
    return g


def fresh_ranking():
    """An empty ranking stored in its own temporary folder."""
    return Ranking(os.path.join(tempfile.mkdtemp(prefix="fivebit-rank-"), "ranking.json"))


def run(game, frames, script=None):
    """Advance `frames` frames.  script(frame_index, game) may press/release."""
    for i in range(frames):
        game.input.begin_frame()
        if script:
            script(i, game)
        game.step(DT)


def tap(game, action):
    game.input.press(action)


def settle(game):
    """Finish any running fade."""
    run(game, 30)


def start_stage(index):
    g = make_game(index)
    run(g, 60)
    sc = g.scene
    assert isinstance(sc, scenes.GameplayScene)
    g.input.begin_frame()
    g.input.press("confirm")
    g.step(DT)
    g.input.release("confirm")
    run(g, 2)
    assert sc.mode == "play", sc.mode
    return g, sc.stage


def shot(game, path):
    game.render()
    pygame.image.save(game.window, path)
