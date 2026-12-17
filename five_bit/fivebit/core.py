"""Engine core: input, tile maps, collision physics, camera and effects."""
import math
import random
import pygame

from .settings import TILE, W, H, GRAVITY, MAX_FALL
from . import font

# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------
KEYMAP = {
    "left": (pygame.K_a, pygame.K_LEFT),
    "right": (pygame.K_d, pygame.K_RIGHT),
    "up": (pygame.K_w, pygame.K_UP),
    "down": (pygame.K_s, pygame.K_DOWN),
    "attack": (pygame.K_SPACE, pygame.K_j),
    "interact": (pygame.K_e, pygame.K_k),
    "pause": (pygame.K_ESCAPE, pygame.K_p),
    "confirm": (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER, pygame.K_e),
    "back": (pygame.K_ESCAPE, pygame.K_BACKSPACE),
}


class Input:
    """Action-based input.  Tests can drive it with press()/release()."""

    def __init__(self):
        self.held = set()
        self.pressed = set()
        self.released = set()
        # free text typing (name entry): committed text, raw key presses and the
        # IME composition (e.g. a Hangul syllable still being built)
        self.text = []
        self.keys = []          # (key, composing_at_that_moment)
        self.composition = ""

    def begin_frame(self):
        self.pressed.clear()
        self.released.clear()
        self.text.clear()
        self.keys.clear()

    def type_text(self, s):
        self.text.append(s)
        self.composition = ""

    def compose(self, s):
        self.composition = s

    def key(self, k):
        self.keys.append((k, bool(self.composition)))

    def key_hit(self, k, allow_composing=False):
        return any(key == k and (allow_composing or not c) for key, c in self.keys)

    def handle_event(self, e):
        if e.type == pygame.TEXTINPUT:
            self.type_text(e.text)
        elif e.type == pygame.TEXTEDITING:
            self.compose(e.text)
        if e.type == pygame.KEYDOWN:
            self.key(e.key)
            for act, keys in KEYMAP.items():
                if e.key in keys:
                    self.press(act)
        elif e.type == pygame.KEYUP:
            for act, keys in KEYMAP.items():
                if e.key in keys:
                    self.release(act)

    def press(self, act):
        if act not in self.held:
            self.pressed.add(act)
        self.held.add(act)

    def release(self, act):
        if act in self.held:
            self.released.add(act)
        self.held.discard(act)

    def release_all(self):
        for a in list(self.held):
            self.release(a)

    def down(self, act):
        return act in self.held

    def hit(self, act):
        return act in self.pressed

    def up(self, act):
        return act in self.released

    def axis(self):
        return (1 if "right" in self.held else 0) - (1 if "left" in self.held else 0)


# ---------------------------------------------------------------------------
# Tile maps
# ---------------------------------------------------------------------------
EMPTY, SOLID, ONEWAY, SPIKE, LAVA, LADDER = range(6)


class TileMap:
    """Grid built from strings.  `legend` maps chars -> tile kinds; any
    other character is stored in `markers` for the stage to spawn objects."""

    def __init__(self, rows, legend):
        self.h = len(rows)
        self.w = max(len(r) for r in rows)
        self.rows = [r.ljust(self.w, ".") for r in rows]
        self.grid = [[EMPTY] * self.w for _ in range(self.h)]
        self.markers = []
        for y, row in enumerate(self.rows):
            for x, ch in enumerate(row):
                kind = legend.get(ch)
                if kind is None:
                    if ch not in ". ":
                        self.markers.append((ch, x, y))
                else:
                    self.grid[y][x] = kind
        self.pw, self.ph = self.w * TILE, self.h * TILE

    def kind(self, cx, cy):
        if cx < 0 or cx >= self.w:
            return SOLID
        if cy < 0:
            return EMPTY
        if cy >= self.h:
            return EMPTY
        return self.grid[cy][cx]

    def char(self, cx, cy):
        if 0 <= cx < self.w and 0 <= cy < self.h:
            return self.rows[cy][cx]
        return "#"

    def cells(self, x, y, w, h):
        x0, y0 = int(math.floor(x / TILE)), int(math.floor(y / TILE))
        x1, y1 = int(math.floor((x + w - 0.001) / TILE)), int(math.floor((y + h - 0.001) / TILE))
        for cy in range(y0, y1 + 1):
            for cx in range(x0, x1 + 1):
                yield cx, cy, self.kind(cx, cy)

    def touching(self, rect, kinds):
        for cx, cy, k in self.cells(rect.x, rect.y, rect.w, rect.h):
            if k in kinds:
                return (cx, cy)
        return None

    def solid_at(self, px, py):
        return self.kind(int(px // TILE), int(py // TILE)) == SOLID


# ---------------------------------------------------------------------------
# Physics bodies
# ---------------------------------------------------------------------------
class Body:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = float(x), float(y), w, h
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.hit_wall = 0
        self.hit_ceiling = False
        self.ground_plat = None
        self.drop_timer = 0.0
        self.gravity = True

    @property
    def rect(self):
        return pygame.Rect(int(math.floor(self.x)), int(math.floor(self.y)), self.w, self.h)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    @property
    def bottom(self):
        return self.y + self.h

    def set_height(self, h):
        """Change height keeping feet on the same spot."""
        self.y += self.h - h
        self.h = h


class Platform:
    """A moving one-way platform (stage 4) or any rect riders can stand on."""

    def __init__(self, x, y, w, h=8):
        self.x, self.y, self.w, self.h = float(x), float(y), w, h
        self.dx = self.dy = 0.0
        self.prev_y = self.y
        self.active = True
        self.solid_sides = False

    @property
    def rect(self):
        return pygame.Rect(int(round(self.x)), int(round(self.y)), self.w, self.h)

    @property
    def top(self):
        return self.y


def _overlap_solid(body, tmap, solids):
    r = (body.x, body.y, body.w, body.h)
    if tmap is not None:
        for cx, cy, k in tmap.cells(*r):
            if k == SOLID:
                return pygame.Rect(cx * TILE, cy * TILE, TILE, TILE)
    x0, y0 = body.x, body.y
    x1, y1 = x0 + body.w, y0 + body.h
    for s in solids:
        if x0 < s.right and x1 > s.left and y0 < s.bottom and y1 > s.top:
            return s
    return None


def move_body(body, dt, tmap, solids=(), platforms=(), apply_gravity=True):
    """Axis-separated movement with solid tiles, solid rects, one-way tiles
    and moving platforms."""
    if apply_gravity and body.gravity:
        body.vy = min(body.vy + GRAVITY * dt, MAX_FALL)
    if body.drop_timer > 0:
        body.drop_timer -= dt

    carry_x = 0.0
    gp = body.ground_plat
    if gp is not None and gp.active:
        if body.x + body.w > gp.x and body.x < gp.x + gp.w:
            carry_x = gp.dx
            body.y = gp.top - body.h
        else:
            body.ground_plat = None
    elif gp is not None:
        body.ground_plat = None

    # --- X axis --------------------------------------------------------
    body.hit_wall = 0
    dx = body.vx * dt + carry_x
    body.x += dx
    for _ in range(3):
        hit = _overlap_solid(body, tmap, solids)
        if not hit:
            break
        if dx > 0:
            body.x = hit.left - body.w
            body.hit_wall = 1
        elif dx < 0:
            body.x = hit.right
            body.hit_wall = -1
        else:
            # pushed into a wall by something else: eject to nearest side
            if body.cx < hit.centerx:
                body.x = hit.left - body.w
            else:
                body.x = hit.right
        if body.hit_wall:
            body.vx = 0

    # --- Y axis --------------------------------------------------------
    prev_bottom = body.y + body.h
    body.y += body.vy * dt
    was_ground = body.on_ground
    body.on_ground = False
    body.hit_ceiling = False
    for _ in range(3):
        hit = _overlap_solid(body, tmap, solids)
        if not hit:
            break
        if body.vy >= 0:
            body.y = hit.top - body.h
            body.on_ground = True
        else:
            body.y = hit.bottom
            body.hit_ceiling = True
        body.vy = 0

    if body.vy >= 0 and body.drop_timer <= 0:
        # one-way tiles
        if tmap is not None and not body.on_ground:
            bottom = body.y + body.h
            cy = int(math.floor((bottom - 0.001) / TILE))
            top = cy * TILE
            if prev_bottom <= top + 0.5 and bottom >= top:
                x0 = int(math.floor(body.x / TILE))
                x1 = int(math.floor((body.x + body.w - 0.001) / TILE))
                for cx in range(x0, x1 + 1):
                    k = tmap.kind(cx, cy)
                    if k == ONEWAY or (k == LADDER and tmap.kind(cx, cy - 1) != LADDER):
                        body.y = top - body.h
                        body.vy = 0
                        body.on_ground = True
                        break
        # moving platforms
        if not body.on_ground:
            bottom = body.y + body.h
            for p in platforms:
                if not p.active:
                    continue
                if body.x + body.w <= p.x + 1 or body.x >= p.x + p.w - 1:
                    continue
                ptop_prev = p.prev_y
                if prev_bottom <= max(p.top, ptop_prev) + 2 and bottom >= p.top:
                    body.y = p.top - body.h
                    body.vy = 0
                    body.on_ground = True
                    body.ground_plat = p
                    break
    if not body.on_ground:
        body.ground_plat = None
    elif body.ground_plat is not None and body.ground_plat not in platforms:
        body.ground_plat = None
    return was_ground


# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------
class Camera:
    def __init__(self, world_w, world_h):
        self.x = self.y = 0.0
        self.world_w, self.world_h = world_w, world_h
        self.shake = 0.0
        self.ox = self.oy = 0

    def snap(self, tx, ty):
        self.x, self.y = tx - W / 2, ty - H / 2
        self.clamp()

    def follow(self, tx, ty, dt, lead=0.0, speed=7.0):
        gx = tx - W / 2 + lead
        gy = ty - H / 2 - 16
        k = 1 - math.exp(-speed * dt)
        self.x += (gx - self.x) * k
        self.y += (gy - self.y) * k
        self.clamp()

    def clamp(self):
        self.x = max(0, min(self.x, self.world_w - W))
        self.y = max(0, min(self.y, self.world_h - H))

    def update_shake(self, dt, enabled=True):
        self.shake = max(0.0, self.shake - dt * 20)
        if self.shake > 0 and enabled:
            self.ox = int(random.uniform(-self.shake, self.shake))
            self.oy = int(random.uniform(-self.shake, self.shake))
        else:
            self.ox = self.oy = 0

    def add_shake(self, amount):
        self.shake = min(8.0, max(self.shake, amount))

    @property
    def ix(self):
        return int(round(self.x)) - self.ox

    @property
    def iy(self):
        return int(round(self.y)) - self.oy


# ---------------------------------------------------------------------------
# Effects
# ---------------------------------------------------------------------------
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "grav", "drag")

    def __init__(self, x, y, vx, vy, life, color, size=1, grav=0.0, drag=0.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color, self.size, self.grav, self.drag = color, size, grav, drag


class FX:
    def __init__(self):
        self.parts = []
        self.texts = []
        self.rings = []

    def burst(self, x, y, colors, n=10, speed=90, life=0.5, grav=200, size=(1, 2), up=0.0):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            sp = random.uniform(speed * 0.3, speed)
            self.parts.append(Particle(x, y, math.cos(a) * sp, math.sin(a) * sp - up,
                                       random.uniform(life * 0.5, life), random.choice(colors),
                                       random.randint(*size), grav, 1.5))

    def spray(self, x, y, colors, n, vx_range, vy_range, life=0.6, grav=300, size=(1, 2)):
        for _ in range(n):
            self.parts.append(Particle(x, y, random.uniform(*vx_range), random.uniform(*vy_range),
                                       random.uniform(life * 0.5, life), random.choice(colors),
                                       random.randint(*size), grav, 0.5))

    def dust(self, x, y, color=(120, 110, 140), n=4, dirx=0):
        self.spray(x, y, [color], n, (-30 + dirx * 40, 30 + dirx * 40), (-30, -5), 0.35, 60, (1, 2))

    def text(self, x, y, s, color, life=0.9):
        self.texts.append([x, y, s, color, life, life])

    def ring(self, x, y, color, r0=2, r1=24, life=0.3):
        self.rings.append([x, y, color, r0, r1, life, life])

    def update(self, dt):
        alive = []
        for p in self.parts:
            p.life -= dt
            if p.life <= 0:
                continue
            p.vy += p.grav * dt
            p.vx -= p.vx * p.drag * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            alive.append(p)
        self.parts = alive[-700:]
        for t in self.texts:
            t[1] -= 22 * dt
            t[4] -= dt
        self.texts = [t for t in self.texts if t[4] > 0]
        for r in self.rings:
            r[5] -= dt
        self.rings = [r for r in self.rings if r[5] > 0]

    def draw(self, surf, cx, cy):
        for p in self.parts:
            s = p.size if p.life > p.max_life * 0.3 else max(1, p.size - 1)
            surf.fill(p.color, (int(p.x - cx), int(p.y - cy), s, s))
        for x, y, color, r0, r1, life, ml in self.rings:
            t = 1 - life / ml
            r = int(r0 + (r1 - r0) * t)
            if r > 0:
                pygame.draw.circle(surf, color, (int(x - cx), int(y - cy)), r, 1)
        for x, y, s, color, life, ml in self.texts:
            if life > 0.15 or int(life * 30) % 2 == 0:
                font.draw(surf, s, x - cx, y - cy, color, 1, (18, 12, 28), align="center")


def rect_dist(a, b):
    return math.hypot(a.centerx - b.centerx, a.centery - b.centery)


def approach(v, target, step):
    if v < target:
        return min(v + step, target)
    return max(v - step, target)
