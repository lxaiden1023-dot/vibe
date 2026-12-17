"""Tiny helper to author tile maps with code instead of fragile ASCII art."""


class Grid:
    def __init__(self, w, h, fill="."):
        self.w, self.h = w, h
        self.g = [[fill] * w for _ in range(h)]

    def rect(self, x0, y0, x1, y1, ch="#"):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for x in range(min(x0, x1), max(x0, x1) + 1):
                if 0 <= x < self.w and 0 <= y < self.h:
                    self.g[y][x] = ch

    def hline(self, x0, x1, y, ch="-"):
        self.rect(x0, y, x1, y, ch)

    def vline(self, x, y0, y1, ch="H"):
        self.rect(x, y0, x, y1, ch)

    def put(self, x, y, ch):
        self.g[y][x] = ch

    def clear(self, x0, y0, x1, y1):
        self.rect(x0, y0, x1, y1, ".")

    def rows(self):
        return ["".join(r) for r in self.g]
