"""Score rules: kill chains, stage clear bonuses, grades and final bonuses.

Points during play
  monster kill       its base value x CHAIN multiplier (x1..x5)
  soul / treasure    flat points
  boss hit           50 per damage point, 5000 for the defeat

Stage clear bonuses (see clear_bonuses)
  TIME     faster than the stage's par time pays out
  HEARTS   200 per heart left
  NO DAMAGE  +2000 when the knight was never hit
  GRADE    S / A / B / C from hits taken and time

Final bonuses after the Demon King (see final_bonuses)
  ALL CLEAR +5000, NO CONTINUE +3000
"""

CHAIN_WINDOW = 2.5        # seconds between kills to keep a chain going
CHAIN_MAX = 5

# par times (seconds) used for the time bonus and the grade
PAR_TIME = {1: 35, 2: 30, 3: 40, 4: 40, 5: 50}

GRADE_BONUS = {"S": 3000, "A": 1500, "B": 500, "C": 0}


class Chain:
    """Tracks consecutive kills; each kill within the window raises the multiplier."""

    def __init__(self):
        self.count = 0
        self.timer = 0.0
        self.best = 0
        self.kills = 0

    @property
    def mult(self):
        return max(1, min(self.count, CHAIN_MAX))

    def kill(self):
        self.count = self.count + 1 if self.timer > 0 else 1
        self.timer = CHAIN_WINDOW
        self.best = max(self.best, self.count)
        self.kills += 1
        return self.mult

    def update(self, dt):
        if self.timer > 0:
            self.timer -= dt
            if self.timer <= 0:
                self.count = 0

    def reset(self):
        self.count = 0
        self.timer = 0.0


def grade(number, time, hits):
    par = PAR_TIME[number]
    if hits == 0 and time <= par:
        return "S"
    if hits <= 1 and time <= par * 1.4:
        return "A"
    if hits <= 3 and time <= par * 2.2:
        return "B"
    return "C"


def clear_bonuses(number, time, hearts, hits):
    """Returns (list of (label, points), grade letter)."""
    par = PAR_TIME[number]
    g = grade(number, time, hits)
    rows = [
        ("TIME", max(0, int((par * 1.8 - time) * 25)) // 10 * 10),
        ("HEARTS", int(hearts * 200)),
        ("NO DAMAGE", 2000 if hits == 0 else 0),
        (f"GRADE {g}", GRADE_BONUS[g]),
    ]
    return rows, g


def final_bonuses(continues):
    return [("ALL CLEAR", 5000), ("NO CONTINUE", 3000 if continues == 0 else 0)]
