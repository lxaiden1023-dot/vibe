"""Search-based reachability checks that use the game's real player physics.

They answer questions like "can the knight actually get from the start to the
rusty-key chest with the gate closed?" by simulating inputs, so map or physics
changes that make a stage impossible are caught automatically.
"""
import copy

from fivebit.core import LAVA

DT = 1 / 60


class FakeInput:
    def __init__(self, held, pressed=(), released=()):
        self.held = set(held)
        self.pressed = set(pressed)
        self.released = set(released)

    def down(self, a):
        return a in self.held

    def hit(self, a):
        return a in self.pressed

    def up(self, a):
        return a in self.released

    def axis(self):
        return (1 if "right" in self.held else 0) - (1 if "left" in self.held else 0)


def clone_player(p):
    q = copy.copy(p)
    q.body = copy.copy(p.body)
    q.audio = None
    return q


ACTIONS = [(), ("right",), ("left",), ("right", "up"), ("left", "up"), ("up",), ("down",)]


def _simulate(cands, frames, tmap, solids, platforms, before_frame=None):
    for f in range(frames):
        if before_frame:
            before_frame(f)
        for c in cands:
            p, prev, act = c[0], c[2], c[3]
            pressed = [a for a in act if a not in prev] if f == 0 else []
            released = [a for a in prev if a not in act] if f == 0 else []
            p.update(DT, FakeInput(act, pressed, released), tmap, solids, platforms)


def bfs_reach(stage, start_player, goal_rect, solids, actions=ACTIONS, chunk=10, max_states=60000, cell=8):
    """Breadth-first search over (position cell, grounded, climbing)."""
    tmap = stage.tmap
    frontier = [(clone_player(start_player), ())]
    seen = set()
    expanded = 0
    while frontier and expanded < max_states:
        cands = []
        for p, prev in frontier:
            for a in actions:
                cands.append([clone_player(p), None, prev, a])
        _simulate(cands, chunk, tmap, solids, ())
        nxt = []
        for c in cands:
            p = c[0]
            if p.hp <= 0 or p.dead:
                continue
            if p.body.rect.colliderect(goal_rect):
                return True
            key = (int(p.body.x // cell), int(p.body.y // cell), p.body.on_ground, p.climbing)
            if key in seen:
                continue
            seen.add(key)
            nxt.append((p, c[3]))
        expanded += len(nxt)
        frontier = nxt
    return False


def beam_reach(stage, goal_rect, beam=160, chunk=8, max_layers=900):
    """Time-aware beam search for the lava cavern (moving platforms)."""
    tmap = stage.tmap
    t0 = stage.time
    layer = [(clone_player(stage.player), ())]
    actions = [("right",), ("right", "up"), (), ("up",), ("left",), ("left", "up")]
    solids = [c.rect for c in stage.crumbles]
    for L in range(max_layers):
        cands = []
        for p, prev in layer:
            for a in actions:
                cands.append([clone_player(p), None, prev, a])

        def before(f, L=L):
            stage.time = t0 + (L * chunk + f) * DT
            stage.update_platforms(DT)

        _simulate(cands, chunk, tmap, solids, stage.platforms, before)
        nxt, seen = [], set()
        for c in cands:
            p = c[0]
            b = p.body
            if tmap.touching(b.rect, (LAVA,)) or b.y > tmap.ph:
                continue
            if b.rect.colliderect(goal_rect):
                return True, L
            key = (int(b.x // 6), int(b.y // 6), b.on_ground)
            if key in seen:
                continue
            seen.add(key)
            nxt.append((p, c[3]))
        if not nxt:
            return False, L
        # favour progress, but keep some height diversity for the vertical lifts
        nxt.sort(key=lambda s: -(s[0].body.x - 0.35 * s[0].body.y))
        layer = nxt[:beam]
    return False, max_layers
