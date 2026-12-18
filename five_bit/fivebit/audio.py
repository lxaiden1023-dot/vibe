"""Procedurally synthesised chiptune sound effects and music loops.

Everything is generated at runtime so the project has no binary assets.
If the audio device is unavailable the game silently runs without sound.
"""
import os
import random
from array import array

import pygame

RATE = 22050
SFX_DIR = os.path.join(os.path.dirname(__file__), "assets", "sfx")
# looping background sounds that play under a stage's music: music name -> file in SFX_DIR (no extension)
AMBIENT = {"lava": "lava_ambient"}
AMBIENT_VOLUME = 0.5


class Audio:
    def __init__(self):
        self.enabled = False
        self.sfx_on = True
        self.music_on = True
        self.sounds = {}
        self.tracks = {}
        self.current = None
        self.channels = 1
        self.ambient = None          # (name, Sound) of the loop that is playing
        self.ambient_paused = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.pre_init(RATE, -16, 1, 512)
                pygame.mixer.init()
            freq, fmt, ch = pygame.mixer.get_init()
            self.rate, self.channels = freq, ch
            pygame.mixer.set_num_channels(16)
            self.enabled = True
        except Exception:
            self.enabled = False
            return
        self._build_sfx()

    # -- synthesis helpers ---------------------------------------------------
    def _to_sound(self, samples, vol=0.5):
        buf = array("h")
        for s in samples:
            v = int(max(-1.0, min(1.0, s * vol)) * 32000)
            for _ in range(self.channels):
                buf.append(v)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _tone(self, f0, f1, dur, wave="square", vol=0.5, decay=True, noise_mix=0.0, duty=0.5):
        n = int(self.rate * dur)
        out = []
        ph = 0.0
        for i in range(n):
            t = i / n
            f = f0 + (f1 - f0) * t
            ph += f / self.rate
            p = ph % 1.0
            if wave == "square":
                v = 1.0 if p < duty else -1.0
            elif wave == "tri":
                v = 4 * abs(p - 0.5) - 1
            elif wave == "saw":
                v = 2 * p - 1
            else:
                v = random.uniform(-1, 1)
            if noise_mix:
                v = v * (1 - noise_mix) + random.uniform(-1, 1) * noise_mix
            env = (1 - t) ** 1.5 if decay else 1.0
            if i < 40:
                env *= i / 40
            out.append(v * env)
        return out

    def _seq(self, parts):
        out = []
        for p in parts:
            out.extend(p)
        return out

    def _build_sfx(self):
        T = self._tone
        self.sounds = {
            "jump": self._to_sound(T(300, 620, 0.12, "square", duty=0.25), 0.25),
            "land": self._to_sound(T(120, 60, 0.06, "noise"), 0.15),
            "slash": self._to_sound(T(900, 200, 0.10, "noise", noise_mix=0.0), 0.22),
            "slash3": self._to_sound(T(1200, 150, 0.16, "noise"), 0.28),
            "hit": self._to_sound(T(220, 80, 0.10, "square", noise_mix=0.4), 0.35),
            "kill": self._to_sound(self._seq([T(400, 200, 0.06, "square"), T(200, 60, 0.16, "noise")]), 0.32),
            "hurt": self._to_sound(T(400, 90, 0.25, "saw", noise_mix=0.2), 0.32),
            "pickup": self._to_sound(self._seq([T(880, 880, 0.05), T(1320, 1320, 0.09)]), 0.22),
            "key": self._to_sound(self._seq([T(660, 660, 0.07), T(880, 880, 0.07), T(1320, 1320, 0.18)]), 0.25),
            "door": self._to_sound(T(90, 50, 0.45, "saw", noise_mix=0.5), 0.35),
            "lever": self._to_sound(self._seq([T(300, 300, 0.04), T(150, 150, 0.08, "noise")]), 0.3),
            "move": self._to_sound(T(520, 520, 0.04, duty=0.25), 0.18),
            "select": self._to_sound(self._seq([T(520, 520, 0.05), T(1040, 1040, 0.1)]), 0.22),
            "slide": self._to_sound(T(400, 150, 0.2, "noise"), 0.15),
            "shoot": self._to_sound(T(700, 250, 0.18, "tri"), 0.3),
            "clank": self._to_sound(T(1800, 1500, 0.12, "square", duty=0.1), 0.18),
            "boom": self._to_sound(T(140, 30, 0.6, "noise"), 0.45),
            "roar": self._to_sound(T(110, 55, 0.9, "saw", noise_mix=0.35, decay=False), 0.35),
            "checkpoint": self._to_sound(self._seq([T(523, 523, 0.07), T(659, 659, 0.07), T(784, 784, 0.15)]), 0.22),
            "sizzle": self._to_sound(T(300, 100, 0.4, "noise"), 0.3),
            "warn": self._to_sound(self._seq([T(880, 880, 0.06, duty=0.25), T(0.1, 0.1, 0.04), T(880, 880, 0.06, duty=0.25)]), 0.2),
            "clear": self._to_sound(self._seq([T(523, 523, 0.1), T(659, 659, 0.1), T(784, 784, 0.1), T(1046, 1046, 0.35)]), 0.25),
            "speed": self._to_sound(T(300, 900, 0.3, "square", duty=0.25), 0.18),
            "ladder": self._to_sound(T(260, 180, 0.05, "tri", noise_mix=0.3), 0.15),
        }
        self.variants = {}   # name -> several takes, played in random order (e.g. ladder1..ladder5)
        self.last_variant = {}
        self._load_custom_sfx()

    def _load_custom_sfx(self):
        """A file assets/sfx/<name>.wav (or .ogg) replaces the built-in sound of that name."""
        if not os.path.isdir(SFX_DIR):
            return
        for fn in sorted(os.listdir(SFX_DIR)):
            name, ext = os.path.splitext(fn)
            if ext.lower() not in (".wav", ".ogg"):
                continue
            base = name.rstrip("0123456789")      # ladder3.wav is one take of "ladder"
            if name not in self.sounds and base not in self.sounds:
                continue
            try:
                snd = pygame.mixer.Sound(os.path.join(SFX_DIR, fn))
            except Exception:
                continue      # a broken file keeps the built-in sound
            snd.set_volume(0.6)
            if name in self.sounds:
                self.sounds[name] = snd
            else:
                self.variants.setdefault(base, []).append(snd)

    def play(self, name):
        if not (self.enabled and self.sfx_on):
            return
        takes = self.variants.get(name)
        if takes:
            # a different take each time, never the same one twice in a row
            i = random.randrange(len(takes))
            if len(takes) > 1 and i == self.last_variant.get(name):
                i = (i + 1) % len(takes)
            self.last_variant[name] = i
            takes[i].play()
            return
        s = self.sounds.get(name)
        if s:
            s.play()

    # -- music --------------------------------------------------------------
    SONGS = {
        # (bpm, lead notes (semitones from A3, None = rest), bass roots, lead wave)
        "title": (96, [12, None, 15, 19, 17, 15, 12, None, 10, 12, 15, None, 14, 12, 10, 7], [0, 0, -4, -2], 0.5),
        "castle": (120, [12, 15, 19, 15, 20, 19, 15, 12, 10, 12, 15, 17, 15, 14, 12, None], [0, -4, -2, -5], 0.5),
        "forest": (150, [12, 12, 19, 12, 17, 15, 12, 15, 10, 10, 17, 10, 15, 14, 10, 14], [0, 0, -2, -4], 0.25),
        "prison": (84, [12, None, None, 13, None, 12, None, None, 8, None, 7, None, 8, None, None, None], [0, -1, -4, -5], 0.5),
        "lava": (132, [12, 15, 12, 18, 12, 15, 17, 18, 19, 18, 15, 12, 11, 12, 15, None], [0, 0, 1, -1], 0.25),
        "boss": (156, [12, 13, 12, 13, 19, 18, 13, 12, 12, 13, 12, 13, 21, 20, 18, 13], [0, 1, 0, -2], 0.25),
        "ending": (88, [19, 17, 15, 17, 19, None, 22, 24, 22, 19, 17, 15, 17, None, None, None], [0, -4, -7, -5], 0.5),
    }

    def _make_track(self, name):
        bpm, lead, bass, duty = self.SONGS[name]
        step = 60.0 / bpm / 2  # eighth notes
        bars = 2
        n_steps = len(lead) * bars
        total = int(self.rate * step * n_steps)
        out = [0.0] * total
        base = 220.0
        spn = int(self.rate * step)
        for i in range(n_steps):
            note = lead[i % len(lead)]
            if i >= len(lead) and note is not None and i % 4 == 3:
                note += 12  # small variation on the second pass
            start = i * spn
            if note is not None:
                f = base * 2 ** (note / 12)
                ph = 0.0
                for j in range(spn):
                    ph += f / self.rate
                    env = max(0.0, 1 - j / spn * 0.9)
                    out[start + j] += (0.16 if (ph % 1) < duty else -0.16) * env
            root = bass[(i // 8) % len(bass)]
            fb = base / 2 * 2 ** (root / 12) * (2 if i % 2 else 1)
            ph = 0.0
            for j in range(spn):
                ph += fb / self.rate
                env = 1 - j / spn * 0.5
                out[start + j] += (4 * abs((ph % 1) - 0.5) - 1) * 0.22 * env
            if i % 4 == 0 or (name in ("boss", "forest", "lava") and i % 2 == 0):
                for j in range(min(spn, int(self.rate * 0.03))):
                    out[start + j] += random.uniform(-0.12, 0.12) * (1 - j / (self.rate * 0.03))
        return self._to_sound(out, 0.9)

    def music(self, name):
        if not self.enabled:
            return
        if self.current == name:
            return
        self.stop_music()
        self.current = name
        self._start_ambient()
        if not self.music_on or name is None:
            return
        if name not in self.tracks:
            self.tracks[name] = self._make_track(name)
        self.tracks[name].set_volume(0.55)
        self.tracks[name].play(loops=-1)

    def stop_music(self):
        if not self.enabled:
            return
        for t in self.tracks.values():
            t.stop()
        self.current = None
        self._stop_ambient()

    # -- ambient loops (e.g. bubbling lava) ---------------------------------
    def _start_ambient(self):
        self._stop_ambient()
        fname = AMBIENT.get(self.current)
        if not (fname and self.sfx_on):
            return
        for ext in (".ogg", ".wav"):
            path = os.path.join(SFX_DIR, fname + ext)
            if os.path.exists(path):
                try:
                    snd = pygame.mixer.Sound(path)
                except Exception:
                    return
                snd.set_volume(AMBIENT_VOLUME)
                snd.play(loops=-1)
                self.ambient = snd
                self.ambient_paused = False
                return

    def _stop_ambient(self):
        if self.ambient is not None:
            self.ambient.stop()
            self.ambient = None

    def pause_ambient(self, paused):
        """Quiet the ambient loop while the game is paused."""
        if self.ambient is None or paused == self.ambient_paused:
            return
        self.ambient_paused = paused
        self.ambient.set_volume(0 if paused else AMBIENT_VOLUME)

    def set_sfx(self, on):
        self.sfx_on = on
        if not self.enabled:
            return
        if on:
            self._start_ambient()
        else:
            self._stop_ambient()

    def set_music(self, on):
        self.music_on = on
        name = self.current
        self.stop_music()
        if name:
            self.music(name)  # remembers the track even when muted


class SilentAudio(Audio):
    def __init__(self):
        self.enabled = False
        self.sfx_on = self.music_on = True
        self.current = None
        self.tracks = {}
        self.sounds = {}
        self.ambient = None
        self.ambient_paused = False
        self.variants = {}
        self.last_variant = {}
