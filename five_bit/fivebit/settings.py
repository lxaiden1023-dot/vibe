"""Global constants: resolution, physics tuning and the 5-BIT colour palette."""

TITLE = "5-BIT"

# The game renders to a low-resolution canvas and is scaled 2x to the
# 960x540 window, which keeps every pixel crisp and the art consistent.
WINDOW_W, WINDOW_H = 960, 540
W, H = 480, 270
SCALE = WINDOW_W // W
FPS = 60
TILE = 16

# Player tuning -------------------------------------------------------------
GRAVITY = 1000.0
MAX_FALL = 520.0
RUN_SPEED = 118.0
RUN_ACCEL = 1100.0
RUN_DECEL = 1400.0
AIR_ACCEL = 800.0
JUMP_SPEED = 340.0
JUMP_CUT = 0.45          # vertical speed multiplier when W is released early
COYOTE_TIME = 0.10
JUMP_BUFFER = 0.12
SLIDE_SPEED = 250.0
SLIDE_TIME = 0.34
INVULN_TIME = 1.1
PLAYER_MAX_HP = 5

# Palette (taken from the reference title art: black / deep purple base,
# cream & white highlights) ----------------------------------------------------
BLACK = (8, 6, 14)
NIGHT = (14, 10, 24)
DEEP = (26, 19, 42)
DPURPLE = (40, 30, 64)
PURPLE = (64, 48, 100)
MPURPLE = (92, 72, 136)
LAVENDER = (146, 126, 196)
LILAC = (192, 178, 226)
CREAM = (246, 234, 196)
GOLD = (242, 214, 138)
WHITE = (250, 248, 240)
LGREY = (206, 200, 218)
GREY = (148, 140, 170)
OUTLINE = (18, 12, 28)
RED = (214, 58, 78)
DRED = (122, 26, 50)
ORANGE = (244, 134, 52)
YELLOW = (255, 206, 96)
TEAL = (64, 110, 112)
DTEAL = (30, 56, 62)
MOSS = (78, 116, 90)
BROWN = (88, 62, 64)
DBROWN = (54, 38, 46)

# Characters used by sprite maps --------------------------------------------
PAL = {
    "K": OUTLINE,
    "W": WHITE,
    "w": LGREY,
    "g": GREY,
    "C": CREAM,
    "Y": GOLD,
    "P": PURPLE,
    "p": DPURPLE,
    "d": DEEP,
    "M": MPURPLE,
    "L": LAVENDER,
    "l": LILAC,
    "R": RED,
    "r": DRED,
    "O": ORANGE,
    "o": YELLOW,
    "G": MOSS,
    "T": TEAL,
    "t": DTEAL,
    "B": BROWN,
    "b": DBROWN,
    "N": NIGHT,
    "X": BLACK,
}
