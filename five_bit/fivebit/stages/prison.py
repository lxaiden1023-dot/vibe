"""STAGE 3 - Underground Prison: explore a dark dungeon and solve a key chain.

Lever -> raises the east gate -> chest with the RUSTY KEY -> opens CELL 3
-> chest with the GREAT KEY -> opens the GREAT DOOR (exit).
"""
import math
import pygame

from ..settings import (W, H, TILE, CREAM, WHITE, GOLD, LAVENDER, OUTLINE, ORANGE, GREY, LGREY)
from ..core import TileMap, SOLID, ONEWAY, SPIKE, LADDER, Camera
from ..player import Player
from ..enemies import ENEMY_TYPES, Pickup
from ..gfx import Background, render_tilemap, light_texture
from .. import art, hud, font
from .base import Stage
from .mapgen import Grid

LEGEND = {"#": SOLID, "-": ONEWAY, "^": SPIKE, "H": LADDER}

CHESTS = {
    (52, 31): "rusty_key",
    (55, 15): "great_key",
    (20, 23): "heart",
    (34, 3): "treasure",
    (54, 20): "heart",
    (26, 31): "treasure",
}
SIGNS = {
    (4, 7): ["WELCOME TO THE DUNGEON, PRISONER.", "THE GREAT DOOR TO THE EAST IS THE ONLY WAY OUT.",
             "IT OPENS ONLY WITH THE WARDEN'S GREAT KEY."],
    (46, 15): ["CELL 3 - THE WARDEN'S VAULT.", "ITS LOCK IS OLD AND RUSTY..."],
    (11, 31): ["THIS LEVER RAISES THE GATE", "OF THE EASTERN STOREROOM."],
    (34, 23): ["BEWARE THE WARDENS' GHOSTS.", "YOUR BLADE BANISHES THEM... BUT ONLY FOR A WHILE."],
}
OBJECTIVES = [
    ("rusty", "FIND THE RUSTY KEY"),
    ("cell", "OPEN CELL 3 WITH THE RUSTY KEY"),
    ("great", "TAKE THE GREAT KEY FROM CELL 3"),
    ("exit", "OPEN THE GREAT DOOR TO ESCAPE"),
]


def build_map():
    g = Grid(60, 34)
    g.rect(0, 0, 59, 0)
    g.rect(0, 0, 0, 33)
    g.rect(59, 0, 59, 33)
    g.rect(0, 32, 59, 33)
    for row in (8, 16, 24):
        g.rect(1, row, 58, row)
    # ladders
    g.vline(10, 8, 15)
    g.vline(44, 8, 15)
    g.vline(38, 16, 23)
    g.vline(6, 24, 31)
    # level A: spike pit, pillar, ledge with treasure
    g.hline(20, 23, 7, "^")
    g.rect(36, 5, 37, 7)
    g.hline(31, 35, 4)
    # level B: crates and the cell wall
    g.rect(20, 14, 21, 15)
    g.rect(28, 13, 29, 15)
    g.hline(24, 27, 12)
    g.rect(49, 9, 49, 13)
    # level C
    g.rect(14, 22, 15, 23)
    g.hline(24, 26, 23, "^")
    g.rect(30, 21, 32, 23)
    g.hline(52, 56, 21)
    # level D: spikes, the east gate wall
    g.hline(17, 20, 31, "^")
    g.rect(30, 25, 30, 28)
    g.hline(40, 43, 29)
    marks = [("P", 2, 7), ("G", 30, 29), ("D", 49, 14), ("X", 57, 6), ("L", 3, 31)]
    marks += [("C", x, y) for (x, y) in CHESTS]
    marks += [("S", x, y) for (x, y) in SIGNS]
    marks += [("T", x, y) for (x, y) in [(8, 4), (27, 4), (52, 4), (16, 12), (34, 11), (56, 12),
                                         (26, 20), (48, 19), (3, 20), (14, 28), (36, 28), (54, 28)]]
    marks += [("h", x, y) for (x, y) in [(29, 4), (24, 13), (46, 21), (45, 28)]]
    for ch, x, y in marks:
        g.put(x, y, ch)
    return g.rows()


class Thing:
    """An interactable object (lever, chest, sign, door, gate)."""

    def __init__(self, kind, x, y, w=16, h=16, **kw):
        self.kind, self.x, self.y, self.w, self.h = kind, x, y, w, h
        self.done = False
        self.__dict__.update(kw)

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y, self.w, self.h)


class PrisonStage(Stage):
    number = 3
    name = "UNDERGROUND PRISON"
    goal = "FIND THE KEYS AND ESCAPE THE PRISON"
    music = "prison"
    tip = "E: INTERACT - W/S: CLIMB LADDERS - S ON A LEDGE: DROP DOWN"

    def __init__(self, session, audio, options):
        super().__init__(session, audio, options)
        self.tmap = TileMap(build_map(), LEGEND)
        self.static = render_tilemap(self.tmap, "prison", 11)
        self.bg = Background("prison")
        self.things = []
        self.torches = []
        self.inventory = set()
        self.flags = set()
        for ch, x, y in self.tmap.markers:
            px, py = x * TILE, y * TILE
            if ch == "P":
                self.player = Player(px + 3, py + TILE - 16, audio)
            elif ch in ENEMY_TYPES:
                self.enemies.append(ENEMY_TYPES[ch](x, y))
            elif ch == "T":
                self.torches.append((px + 4, py + 2))
            elif ch == "C":
                self.things.append(Thing("chest", px + 1, py + 7, 14, 9, item=CHESTS[(x, y)]))
            elif ch == "S":
                self.things.append(Thing("sign", px + 2, py + 6, 12, 10, text=SIGNS[(x, y)]))
            elif ch == "L":
                self.things.append(Thing("lever", px + 3, py + 7, 10, 9))
            elif ch == "G":
                self.gate = Thing("gate", px, py, 16, 48, lift=0.0, opening=False)
                self.things.append(self.gate)
            elif ch == "D":
                self.cell = Thing("cell", px, py, 16, 32)
                self.things.append(self.cell)
            elif ch == "X":
                self.exit = Thing("exit", px - 4, py - 8, 20, 40)
                self.things.append(self.exit)
        self.camera = Camera(self.tmap.pw, self.tmap.ph)
        self.camera.snap(self.player.body.cx, self.player.body.cy)
        self.gate_img = art.gate_surface(3)
        self.focus = None
        self.near = None
        self.explored = set()
        self.reveal_t = 0.0
        self.exit_t = None
        self.safe = (self.player.body.x, self.player.body.y)
        self.light_big = light_texture(96)
        self.light_small = light_texture(44)
        self.light_tiny = light_texture(22)
        self.dark = pygame.Surface((W, H), pygame.SRCALPHA)
        self.mini = None
        self.show_message(["IT'S DARK DOWN HERE...", "EXPLORE, READ SIGNS AND PRESS E TO INTERACT."], "UNDERGROUND PRISON", 4.5)

    # -- solids --------------------------------------------------------------
    def update_solids(self):
        s = []
        if self.gate.lift < 34:
            s.append(pygame.Rect(self.gate.x, self.gate.y - int(self.gate.lift), 16, 48))
        if not self.cell.done:
            s.append(self.cell.rect)
        self.solids = s

    def objective_text(self):
        for key, text in OBJECTIVES:
            if key not in self.flags:
                return text
        return "ESCAPE!"

    # -- interaction ---------------------------------------------------------
    def interact(self, t):
        if t.kind == "sign":
            self.show_message(t.text, "SIGN", 4.0)
            self.audio.play("move")
        elif t.kind == "lever" and not t.done:
            t.done = True
            self.audio.play("lever")
            self.gate.opening = True
            self.focus = [self.gate.x + 8, self.gate.y + 24, 2.2]
            self.show_message(["*CLUNK*  SOMEWHERE, A GATE RUMBLES OPEN..."], None, 3.0)
            self.add_score(100, t.x + 5, t.y - 6)
        elif t.kind == "chest" and not t.done:
            t.done = True
            self.audio.play("door")
            item = t.item
            cx, cy = t.x + 7, t.y - 6
            self.fx.burst(cx, cy + 6, [GOLD, CREAM, WHITE], 14, 70, 0.6)
            if item == "rusty_key":
                self.inventory.add("key")
                self.flags.add("rusty")
                self.audio.play("key")
                self.show_banner("RUSTY KEY", "IT MIGHT OPEN AN OLD CELL...", 2.2)
                self.add_score(300, cx, cy)
            elif item == "great_key":
                self.inventory.discard("key")
                self.inventory.add("gkey")
                self.flags.add("great")
                self.audio.play("key")
                self.show_banner("GREAT KEY", "NOW FIND THE GREAT DOOR!", 2.2)
                self.add_score(500, cx, cy)
            elif item == "heart":
                self.pickups.append(Pickup(cx, cy, "heart"))
            else:
                for i in range(4):
                    pk = Pickup(cx - 6 + i * 4, cy, "soul")
                    pk.resting = False
                    pk.vy = -150 - i * 20
                    self.pickups.append(pk)
        elif t.kind == "cell" and not t.done:
            if "key" in self.inventory:
                t.done = True
                self.inventory.discard("key")
                self.flags.add("cell")
                self.audio.play("door")
                self.show_message(["THE RUSTY KEY TURNS... CELL 3 IS OPEN!"], None, 2.5)
                self.fx.burst(t.x + 8, t.y + 16, [GREY, LGREY, ORANGE], 16, 80, 0.5)
                self.add_score(200, t.x + 8, t.y - 6)
            else:
                self.audio.play("clank")
                self.show_message(["LOCKED. THE PADLOCK IS COVERED IN RUST.", "MAYBE A RUSTY KEY WOULD FIT..."], "CELL 3", 3.0)
        elif t.kind == "exit" and not t.done:
            if "gkey" in self.inventory:
                t.done = True
                self.flags.add("exit")
                self.audio.play("door")
                self.inventory.discard("gkey")
                self.show_banner("ESCAPED!", "LIGHT FLOODS IN FROM BEYOND", 2.5)
                self.add_score(1000)
                self.add_score(max(0, int(600 - self.time * 2)))
                self.exit_t = 2.2
                self.player.locked = True
            else:
                self.audio.play("clank")
                self.show_message(["THE GREAT DOOR. A HUGE GOLDEN LOCK BARS IT.", "ONLY THE WARDEN'S GREAT KEY CAN OPEN IT."], "GREAT DOOR", 3.5)

    # -- update --------------------------------------------------------------
    def step(self, dt, inp):
        p = self.player
        self.bg.update(dt)
        # gate animation
        if self.gate.opening and self.gate.lift < 48:
            self.gate.lift = min(48.0, self.gate.lift + 30 * dt)
            if int(self.time * 20) % 3 == 0:
                self.fx.dust(self.gate.x + 8, self.gate.y + 48 - self.gate.lift, (80, 74, 96), 1)
            self.shake(1)
        self.update_solids()
        if self.focus:
            self.focus[2] -= dt
            p.locked = True
            if self.focus[2] <= 0:
                self.focus = None
                p.locked = self.exit_t is not None
        p.update(dt, inp, self.tmap, self.solids)
        if p.landed:
            self.fx.dust(p.body.cx, p.body.bottom)
            self.audio.play("land")
        feet = pygame.Rect(p.body.rect.x + 2, p.body.rect.bottom - 6, p.body.w - 4, 6)
        if self.tmap.touching(feet, (SPIKE,)) and not p.dead:
            if p.hurt(1, p.body.cx - p.facing):
                self.on_player_hurt()
            p.body.vy = -300

        # nearest interactable
        self.near = None
        reach = p.body.rect.inflate(14, 6)
        best = 1e9
        for t in self.things:
            if t.kind == "gate" or t.done:
                continue
            r = t.rect if t.kind not in ("cell",) else t.rect.inflate(12, 0)
            if reach.colliderect(r):
                d = abs(r.centerx - p.body.cx)
                if d < best:
                    best, self.near = d, t
        if self.near and inp.hit("interact") and not p.locked:
            self.interact(self.near)

        self.update_objects(dt)
        self.resolve_combat()

        # exploration for the minimap
        self.reveal_t -= dt
        if self.reveal_t <= 0:
            self.reveal_t = 0.15
            pcx, pcy = int(p.body.cx // TILE), int(p.body.cy // TILE)
            for yy in range(pcy - 4, pcy + 5):
                for xx in range(pcx - 6, pcx + 7):
                    self.explored.add((xx, yy))

        if self.focus:
            self.camera.follow(self.focus[0], self.focus[1] + 16, dt, 0, 4)
        else:
            self.camera.follow(p.body.cx, p.body.cy, dt, p.facing * 20)
        if self.exit_t is not None:
            p.body.vx = 0
            self.exit_t -= dt
            if self.exit_t <= 0:
                self.complete()

    # -- drawing -------------------------------------------------------------
    def draw_world(self, surf):
        cx, cy = self.camera.ix, self.camera.iy
        self.bg.draw(surf, cx, cy)
        tf = art.torch_frames()
        for i, (x, y) in enumerate(self.torches):
            surf.blit(tf[int(self.time * 8 + i) % 4], (x - cx, y - cy))
        surf.blit(self.static, (-cx, -cy))
        for t in self.things:
            self.draw_thing(surf, t, cx, cy)
        self.draw_list(surf, self.pickups)
        self.draw_list(surf, self.enemies)
        self.player.draw(surf, cx, cy)
        self.draw_list(surf, self.projectiles)

    def draw_thing(self, surf, t, cx, cy):
        x, y = t.x - cx, t.y - cy
        if t.kind == "chest":
            surf.blit(art.sprite("chest_open" if t.done else "chest"), (x, y - 0))
        elif t.kind == "sign":
            surf.blit(art.sprite("sign"), (x, y))
        elif t.kind == "lever":
            surf.blit(art.sprite("lever_on" if t.done else "lever_off"), (x - 1, y))
        elif t.kind == "gate":
            old = surf.get_clip()
            surf.set_clip(pygame.Rect(x - 2, y, 20, 48))
            surf.blit(self.gate_img, (x, y - int(t.lift)))
            surf.set_clip(old)
        elif t.kind == "cell":
            surf.blit(art.door_surface("cell", t.done), (x, y))
        elif t.kind == "exit":
            surf.blit(art.door_surface("exit", t.done, 20, 40), (x, y))
            pygame.draw.rect(surf, OUTLINE, (x - 3, y - 3, 26, 3))
            pygame.draw.rect(surf, GOLD, (x - 2, y - 2, 24, 1))

    def draw_overlay(self, surf):
        cx, cy = self.camera.ix, self.camera.iy
        dark = self.dark
        dark.fill((4, 3, 8, 238))
        p = self.player.body
        fl = int(math.sin(self.time * 7) * 2)
        lb = self.light_big
        dark.blit(lb, (int(p.cx) - cx - 96 + fl // 2, int(p.cy) - cy - 96 + fl // 2), special_flags=pygame.BLEND_RGBA_MIN)
        for i, (x, y) in enumerate(self.torches):
            sx, sy = x - cx + 4, y - cy + 2
            if -60 < sx < W + 60 and -60 < sy < H + 60:
                f = int(math.sin(self.time * 9 + i) * 2)
                dark.blit(self.light_small, (sx - 44 + f, sy - 44 + f), special_flags=pygame.BLEND_RGBA_MIN)
        if self.gate.opening and self.gate.lift < 48 or self.focus:
            gx, gy = self.gate.x + 8 - cx, self.gate.y + 24 - cy
            dark.blit(self.light_big, (gx - 96, gy - 96), special_flags=pygame.BLEND_RGBA_MIN)
        exit_r = self.exit.rect
        if self.exit.done:
            dark.blit(self.light_big, (exit_r.centerx - cx - 96, exit_r.centery - cy - 96), special_flags=pygame.BLEND_RGBA_MIN)
        for pr in self.projectiles:
            dark.blit(self.light_tiny, (int(pr.x) - cx - 22, int(pr.y) - cy - 22), special_flags=pygame.BLEND_RGBA_MIN)
        surf.blit(dark, (0, 0))
        for t in self.things:
            if t.done or t.kind in ("gate",):
                continue
            # glints so interactables can be spotted in the dark
            if int(self.time * 2 + t.x) % 3 == 0:
                gx, gy = t.x - cx + t.w // 2, t.y - cy - 2
                surf.fill(CREAM, (gx, gy - 1, 1, 3))
                surf.fill(CREAM, (gx - 1, gy, 3, 1))
        # ghosts glow faintly in the dark
        for e in self.enemies:
            if e.alive and getattr(e, "kind", "") == "ghost":
                ex, ey = int(e.body.cx) - cx, int(e.body.cy) - cy
                if -20 < ex < W + 20 and -20 < ey < H + 20:
                    e.draw(surf, cx, cy)
                    surf.fill((255, 120, 140), (ex - 3, ey - 3, 2, 1))
                    surf.fill((255, 120, 140), (ex + 2, ey - 3, 2, 1))
        if self.near is not None and not self.player.locked:
            r = self.near.rect
            hud.prompt(surf, r.centerx - cx, r.y - cy - 14, "E", self.time)

    def draw_hud_extra(self, surf):
        hud.objective(surf, "GOAL: " + self.objective_text())
        x = 8
        font.draw(surf, "ITEMS", x, 39, LAVENDER, 1, OUTLINE)
        x += 34
        if "key" in self.inventory:
            surf.blit(art.sprite("key"), (x, 39))
            x += 14
        if "gkey" in self.inventory:
            surf.blit(art.sprite("gkey"), (x, 39))
            x += 16
        if x == 42:
            font.draw(surf, "-", x, 39, GREY, 1)
        self.draw_minimap(surf)

    def draw_minimap(self, surf):
        tm = self.tmap
        sc = 2
        mw, mh = tm.w * sc, tm.h * sc
        ox, oy = W - mw - 8, 24
        box = pygame.Surface((mw + 4, mh + 4), pygame.SRCALPHA)
        box.fill((8, 6, 14, 190))
        surf.blit(box, (ox - 2, oy - 2))
        pygame.draw.rect(surf, (120, 110, 150), (ox - 2, oy - 2, mw + 4, mh + 4), 1)
        for (x, y) in self.explored:
            if 0 <= x < tm.w and 0 <= y < tm.h:
                k = tm.grid[y][x]
                col = {SOLID: (96, 88, 120), LADDER: (140, 100, 80), ONEWAY: (120, 100, 110),
                       SPIKE: (200, 80, 100)}.get(k, (28, 24, 40))
                surf.fill(col, (ox + x * sc, oy + y * sc, sc, sc))
        for t in self.things:
            tx, ty = t.x // TILE, t.y // TILE
            if (tx, ty) not in self.explored:
                continue
            col = None
            if t.kind == "chest" and not t.done:
                col = GOLD
            elif t.kind in ("cell", "exit") and not t.done:
                col = CREAM
            elif t.kind == "lever" and not t.done:
                col = ORANGE
            elif t.kind == "gate" and t.lift < 34:
                col = LGREY
            if col:
                surf.fill(col, (ox + tx * sc, oy + ty * sc, sc, sc))
        if int(self.time * 4) % 2 == 0:
            p = self.player.body
            surf.fill(WHITE, (ox + int(p.cx // TILE) * sc - 1, oy + int(p.cy // TILE) * sc - 1, 3, 3))
