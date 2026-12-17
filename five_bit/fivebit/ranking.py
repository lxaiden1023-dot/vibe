"""Local high-score table (top 10) saved as JSON on the player's PC.

Location:
  Windows  %APPDATA%\\5-BIT\\ranking.json
  macOS    ~/Library/Application Support/5-BIT/ranking.json
  Linux    ~/.local/share/5-bit/ranking.json
Set FIVEBIT_DATA_DIR to use another folder (the tests do this).
A missing or damaged file simply starts an empty table.
Names may be any length and in any script (Korean included); the file is UTF-8.
"""
import json
import os
import sys
import time

MAX_ENTRIES = 10
DEFAULT_NAME = "KNIGHT"


def clean_name(text):
    """Printable characters only, outer spaces removed. Any language, any length."""
    return "".join(ch for ch in str(text) if ch.isprintable()).strip()


def data_dir():
    override = os.environ.get("FIVEBIT_DATA_DIR")
    if override:
        return override
    if sys.platform.startswith("win"):
        return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "5-BIT")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/5-BIT")
    return os.path.join(os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")), "5-bit")


def _clean(e):
    """Validate one loaded entry; returns None if it is unusable."""
    try:
        name = clean_name(e["name"])
        if not name:
            return None
        return {
            "name": name,
            "score": int(e["score"]),
            "stage": max(1, min(5, int(e.get("stage", 1)))),
            "clear": bool(e.get("clear", False)),
            "time": float(e.get("time", 0.0)),
            "date": str(e.get("date", ""))[:10],
        }
    except (KeyError, TypeError, ValueError):
        return None


class Ranking:
    def __init__(self, path=None):
        self.path = path or os.path.join(data_dir(), "ranking.json")
        self.entries = []
        self.last_name = DEFAULT_NAME
        self.load()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        if not isinstance(data, dict):
            return
        rows = [_clean(e) for e in data.get("entries", []) if isinstance(e, dict)]
        self.entries = sorted([r for r in rows if r], key=lambda r: -r["score"])[:MAX_ENTRIES]
        name = clean_name(data.get("last_name", ""))
        if name:
            self.last_name = name

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"entries": self.entries, "last_name": self.last_name}, f,
                          indent=1, ensure_ascii=False)
            os.replace(tmp, self.path)
            return True
        except OSError:
            return False  # keep playing; the table just won't persist

    @property
    def high(self):
        return self.entries[0]["score"] if self.entries else 0

    def rank_for(self, score):
        """1-based rank the score would get, or None if it doesn't make the table."""
        if score <= 0:
            return None
        pos = sum(1 for e in self.entries if e["score"] >= score)
        return pos + 1 if pos < MAX_ENTRIES else None

    def add(self, name, score, stage, clear, play_time):
        entry = {"name": clean_name(name) or DEFAULT_NAME, "score": int(score), "stage": stage,
                 "clear": bool(clear), "time": round(float(play_time), 1),
                 "date": time.strftime("%Y-%m-%d")}
        rank = self.rank_for(score)
        if rank is None:
            return None
        self.entries.insert(rank - 1, entry)
        del self.entries[MAX_ENTRIES:]
        self.last_name = entry["name"]
        self.save()
        return rank
