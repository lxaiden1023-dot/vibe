"""The Demon King, drawn front-on for the boss duel.

A floating, hooded wraith-king: a glowing pale-blue horned skull crowned with
spirit flames, a tattered black cloak with no legs beneath it, huge red bat
wings, and a chain with a golden skull weight hanging from each bony hand.
Everything is drawn with pixel primitives at 1x and scaled up by the stage, so
it keeps the chunky pixel look of the rest of the game.
"""
import math
import pygame

from .settings import OUTLINE, RED, GOLD, YELLOW, CREAM, LGREY, GREY

W, H = 132, 90            # sprite canvas; the cloak hem touches the bottom row
CX = W // 2
HEAD_Y = 28               # top of the skull (standing poses); room above for wings and flames

# spirit-fire blues
CY1 = (214, 250, 255)
CY2 = (128, 222, 250)
CY3 = (56, 164, 222)
CY4 = (26, 82, 134)
# cloak
CL1 = (14, 10, 22)
CL2 = (26, 18, 38)
CL3 = (42, 30, 60)
# wings
WG1 = (70, 12, 26)
WG2 = (112, 24, 40)
WG3 = (150, 40, 54)
BONE = (186, 72, 80)

_cache = {}

POSES = ("idle", "cast", "crouch", "slam", "tired", "roar", "breath")


def frame(pose="idle", t=0.0, eye=RED):
    """pose: idle | cast | crouch | slam | tired | roar | breath.  8 animation steps."""
    k = int(t * 8) % 8
    key = (pose, k, eye)
    s = _cache.get(key)
    if s is None:
        s = _draw(pose, k, eye)
        _cache[key] = s
    return s


def hand_points(pose):
    """Where the two hands are (left, right) in sprite pixels."""
    return {
        "idle": ((CX - 26, 62), (CX + 26, 62)),
        "cast": ((CX - 30, 38), (CX + 30, 38)),
        "crouch": ((CX - 22, 72), (CX + 22, 72)),
        "slam": ((CX - 15, 22), (CX + 15, 22)),
        "tired": ((CX - 22, 78), (CX + 22, 78)),
        "roar": ((CX - 34, 46), (CX + 34, 46)),
        "breath": ((CX - 24, 60), (CX + 24, 60)),
    }[pose]


def mouth_point(pose):
    return CX, _head_y(pose) + 14


def _head_y(pose):
    return HEAD_Y + {"crouch": 8, "tired": 12, "slam": -2}.get(pose, 0)


def _draw(pose, k, eye):
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    flap = math.sin(k / 8 * math.tau)
    bob = 1 if k in (2, 3, 4) else 0
    hy = _head_y(pose) + bob
    raise_ = {"idle": 0.55 + 0.14 * flap, "cast": 0.75 + 0.06 * flap, "crouch": 0.22,
              "slam": 1.05, "tired": -0.15 + 0.04 * flap, "roar": 0.95 + 0.05 * flap,
              "breath": 0.6 + 0.08 * flap}[pose]
    for side in (-1, 1):
        _wing(s, side, raise_, HEAD_Y + 20 + bob + (6 if pose in ("crouch", "tired") else 0))
    _cloak(s, pose, k, hy)
    hands = hand_points(pose)
    for side, (hx, hy2) in zip((-1, 1), hands):
        _sleeve(s, side, (CX + side * 13, hy + 18), (hx, hy2 + bob))
    for side, (hx, hy2) in zip((-1, 1), hands):
        _chain(s, side, hx, hy2 + bob, k, pose)
    _skull(s, pose, k, hy, eye)
    if pose == "cast":
        for hx, hy2 in hands:
            r = 4 + (k % 2)
            pygame.draw.circle(s, CY4, (hx, hy2 + bob - 3), r + 1)
            pygame.draw.circle(s, CY2, (hx, hy2 + bob - 3), r)
            pygame.draw.circle(s, CY1, (hx, hy2 + bob - 3), max(1, r - 2))
    return s


def _wing(s, side, r, jy):
    """Bat wing: arm bone up to an elbow, four finger bones fanning out, scalloped membrane."""
    jx = CX + side * 11
    ex = jx + side * 17 * math.cos(r)
    ey = jy - 17 * math.sin(r) - 4
    fingers = []
    for ang, ln in ((r + 0.95, 26), (r + 0.4, 34), (r - 0.2, 32), (r - 0.8, 24)):
        fingers.append((ex + side * ln * math.cos(ang), ey - ln * math.sin(ang)))
    body_pt = (CX + side * 14, jy + 26)
    chain = [(jx, jy), (ex, ey)] + fingers + [body_pt]
    # membrane panels: elbow + two neighbouring finger tips, edge pulled in for scallops
    panels = [(ex, ey)] + fingers + [body_pt]
    for i in range(1, len(panels) - 1):
        a, b = panels[i], panels[i + 1]
        mid = ((a[0] + b[0]) / 2 * 0.72 + ex * 0.28, (a[1] + b[1]) / 2 * 0.72 + ey * 0.28)
        pygame.draw.polygon(s, OUTLINE, [(ex, ey), a, mid, b])
        pygame.draw.polygon(s, WG2 if i % 2 else WG1, [(ex, ey), a, mid, b])
    pygame.draw.polygon(s, WG1, [(jx, jy), (ex, ey), body_pt])
    # bones on top
    pygame.draw.line(s, OUTLINE, chain[0], chain[1], 3)
    pygame.draw.line(s, WG3, chain[0], chain[1], 1)
    for f in fingers:
        pygame.draw.line(s, BONE, (ex, ey), f, 1)
    # claw at the elbow and tips
    pygame.draw.polygon(s, OUTLINE, [(ex - 2, ey + 1), (ex + 2, ey + 1), (ex + side * 2, ey - 5)])
    pygame.draw.polygon(s, LGREY, [(ex - 1, ey), (ex + 1, ey), (ex + side * 2, ey - 3)])
    for f in fingers[:3]:
        s.set_at((int(f[0]), int(f[1])), CREAM)


def _cloak(s, pose, k, hy):
    top = hy + 16
    low = {"crouch": 3, "tired": 4}.get(pose, 0)
    wide = 34 if pose in ("roar", "slam") else 31
    hem = []
    n = 11
    for i in range(n + 1):
        x = CX - wide + i * (2 * wide) / n
        wave = math.sin(k / 8 * math.tau + i * 1.3) * 2
        y = H - 1 - (6 if i % 2 else 0) + wave - low
        hem.append((x, min(H - 1, y)))
    body = ([(CX - 12, top), (CX + 12, top), (CX + 19, top + 4), (CX + 22, top + 14)] + list(reversed(hem))
            + [(CX - 22, top + 14), (CX - 19, top + 4)])
    pygame.draw.polygon(s, OUTLINE, [(x, y) for x, y in body])
    inner = [(x * 0.96 + CX * 0.04, y - (1 if y > top + 2 else -1)) for x, y in body]
    pygame.draw.polygon(s, CL2, inner)
    # dark left half and folds
    shade = [(CX - 12, top + 1), (CX - 2, top + 1), (CX - 8, H - 8), (CX - wide + 3, H - 8), (CX - 21, top + 14)]
    pygame.draw.polygon(s, CL1, shade)
    for fx in (-20, -11, -4, 6, 13, 21):
        pygame.draw.line(s, CL3, (CX + fx * 0.6, top + 12), (CX + fx, H - 6))
    # open chest: ribcage glowing red
    pygame.draw.polygon(s, CL1, [(CX - 6, top + 2), (CX + 6, top + 2), (CX, top + 22)])
    glow = RED if pose != "tired" else (120, 30, 40)
    for i, w in enumerate((4, 3, 2)):
        y = top + 5 + i * 4
        pygame.draw.line(s, glow, (CX - w, y), (CX + w, y))
    s.set_at((CX, top + 4), (255, 190, 190))
    # hood behind the skull
    pygame.draw.ellipse(s, OUTLINE, (CX - 13, hy - 4, 26, 26))
    pygame.draw.ellipse(s, CL2, (CX - 12, hy - 3, 24, 24))
    pygame.draw.ellipse(s, CL1, (CX - 9, hy, 18, 20))


def _sleeve(s, side, a, b):
    pygame.draw.line(s, OUTLINE, a, b, 8)
    pygame.draw.line(s, CL2, a, b, 6)
    pygame.draw.line(s, CL3, a, (a[0] + (b[0] - a[0]) * 0.6, a[1] + (b[1] - a[1]) * 0.6), 1)
    hx, hy = b
    pygame.draw.rect(s, OUTLINE, (hx - 3, hy - 2, 7, 6))
    pygame.draw.rect(s, LGREY, (hx - 2, hy - 1, 5, 4))
    for dx in (-2, 0, 2):                      # bony fingers
        s.set_at((hx + dx, hy + 3), GREY)


def _chain(s, side, hx, hy, k, pose):
    swing = math.sin(k / 8 * math.tau + (0 if side < 0 else 1.6)) * (0.45 if pose != "tired" else 0.15)
    if pose in ("slam", "cast", "roar"):
        swing += side * 0.5
    ln = 18 if pose not in ("slam",) else 14
    pts = []
    for i in range(0, ln + 1, 2):
        a = swing * (i / ln)
        pts.append((hx + math.sin(a) * i, hy + 3 + math.cos(a) * i))
    for i, (x, y) in enumerate(pts):
        s.set_at((int(x), int(y)), GREY if i % 2 else LGREY)
        if i % 2 == 0:
            s.set_at((int(x) + 1, int(y)), OUTLINE)
    # golden skull weight
    x, y = int(pts[-1][0]), int(pts[-1][1]) + 2
    pygame.draw.rect(s, OUTLINE, (x - 3, y - 2, 7, 6))
    pygame.draw.rect(s, GOLD, (x - 2, y - 1, 5, 4))
    s.set_at((x - 1, y), OUTLINE)
    s.set_at((x + 1, y), OUTLINE)
    s.set_at((x, y + 2), YELLOW)


def _skull(s, pose, k, hy, eye):
    dim = pose == "tired"
    c1, c2, c3 = (CY2, CY3, CY4) if dim else (CY1, CY2, CY3)
    # spirit flames on the crown
    if not dim:
        for i, dx in enumerate((-5, 0, 5)):
            h = 5 + ((k + i * 3) % 4) + (4 if pose == "roar" else 0)
            pts = [(CX + dx - 3, hy + 2), (CX + dx + 3, hy + 2), (CX + dx + (1 if (k + i) % 2 else -1), hy - h)]
            pygame.draw.polygon(s, CY3, pts)
            pygame.draw.polygon(s, CY1, [(CX + dx - 1, hy + 2), (CX + dx + 1, hy + 2), (CX + dx, hy - h + 3)])
    # horns curling out and up
    for side in (-1, 1):
        pts = [(CX + side * 7, hy + 6), (CX + side * 13, hy + 6), (CX + side * 17, hy + 3),
               (CX + side * 19, hy - 2), (CX + side * 17, hy - 6), (CX + side * 16, hy - 1),
               (CX + side * 13, hy + 2), (CX + side * 6, hy + 2)]
        pygame.draw.polygon(s, OUTLINE, pts)
        inner = [(CX + side * 6, hy + 5), (CX + side * 12, hy + 5), (CX + side * 16, hy + 2),
                 (CX + side * 18, hy - 2), (CX + side * 17, hy - 4), (CX + side * 15, hy),
                 (CX + side * 12, hy + 3), (CX + side * 6, hy + 3)]
        pygame.draw.polygon(s, c2, inner)
        pygame.draw.line(s, c1, (CX + side * 8, hy + 4), (CX + side * 14, hy + 3))
        s.set_at((CX + side * 17, hy - 5), c1)
    # cranium, cheekbones and jaw
    hole = (8, 16, 34)
    jaw_open = 3 if pose in ("roar", "breath") else 0
    pygame.draw.ellipse(s, OUTLINE, (CX - 10, hy - 2, 20, 17))
    pygame.draw.ellipse(s, c1, (CX - 9, hy - 1, 18, 15))
    pygame.draw.line(s, c2, (CX - 8, hy + 10), (CX + 8, hy + 10))          # cheekbones
    jy = hy + 12 + jaw_open
    pygame.draw.rect(s, OUTLINE, (CX - 6, jy - 1, 12, 6))
    pygame.draw.rect(s, c2, (CX - 5, jy, 10, 4))
    pygame.draw.line(s, c3, (CX - 5, jy + 3), (CX + 4, jy + 3))
    if jaw_open:
        pygame.draw.rect(s, hole, (CX - 5, hy + 12, 10, jaw_open + 1))
        if pose == "breath":
            pygame.draw.circle(s, CY2, (CX, hy + 13 + jaw_open // 2), 3)
            pygame.draw.circle(s, CY1, (CX, hy + 13 + jaw_open // 2), 1)
    for dx in (-4, -2, 0, 2, 4):                                            # teeth
        s.set_at((CX + dx, hy + 12), CREAM if not dim else c1)
        s.set_at((CX + dx, jy), CREAM if not dim else c1)
    # deep eye sockets with a burning pupil
    for side in (-1, 1):
        ex = CX + (3 if side > 0 else -7)
        pygame.draw.rect(s, hole, (ex, hy + 4, 4, 4))
        s.set_at((ex + (0 if side < 0 else 3), hy + 4), c1)                # rounded corner
        if dim:
            pygame.draw.line(s, eye, (ex, hy + 7), (ex + 3, hy + 7))
        else:
            pygame.draw.rect(s, eye, (ex + 1, hy + 5, 2, 2))
            s.set_at((ex + 1, hy + 5), (255, 230, 220) if eye == RED else CREAM)
    pygame.draw.polygon(s, hole, [(CX - 1, hy + 9), (CX + 1, hy + 9), (CX, hy + 7)])   # nose
