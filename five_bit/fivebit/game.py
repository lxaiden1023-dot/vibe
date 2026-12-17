"""Main loop, scene switching with fades, and pixel-perfect 2x scaling."""
import pygame

from .settings import W, H, WINDOW_W, WINDOW_H, FPS, TITLE
from .core import Input
from .audio import Audio, SilentAudio
from .ranking import Ranking
from . import scenes


class Game:
    def __init__(self, start_stage=None, mute=False):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.options = {"music": True, "sfx": True, "shake": True, "fullscreen": False}
        self.window = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        self.canvas = pygame.Surface((W, H))
        self.clock = pygame.time.Clock()
        self.input = Input()
        self.audio = SilentAudio() if mute else Audio()
        self.session = scenes.Session()
        self.ranking = Ranking()
        self.running = True
        self.scene = None
        self.next_scene = None
        self.fade = 0.0
        self.fade_dir = 0
        self.fade_color = (0, 0, 0)
        if start_stage is not None:
            self.session = scenes.Session()
            self.scene = scenes.GameplayScene(self, start_stage)
        else:
            self.scene = scenes.TitleScene(self)
        self.fade, self.fade_dir = 1.0, -1

    # -- scene management ----------------------------------------------------
    def switch(self, scene, fade_color=(0, 0, 0)):
        if self.fade_dir == 1:
            return
        self.next_scene = scene
        self.fade_dir = 1
        self.fade_color = fade_color

    def new_game(self):
        self.session = scenes.Session()
        self.switch(scenes.GameplayScene(self, 0))

    def to_title(self):
        self.switch(scenes.TitleScene(self))

    def quit(self):
        self.running = False

    def toggle_fullscreen(self):
        self.options["fullscreen"] = not self.options["fullscreen"]
        flags = pygame.FULLSCREEN | pygame.SCALED if self.options["fullscreen"] else 0
        try:
            self.window = pygame.display.set_mode((WINDOW_W, WINDOW_H), flags)
        except pygame.error:
            self.options["fullscreen"] = False
            self.window = pygame.display.set_mode((WINDOW_W, WINDOW_H))

    # -- loop ----------------------------------------------------------------
    def step(self, dt):
        """Advance one frame (also used by the automated tests)."""
        dt = min(dt, 1 / 30)
        if self.fade_dir == 0 or self.fade_dir == -1:
            self.scene.update(dt, self.input)
        if self.fade_dir == 1:
            self.fade += dt * 4
            if self.fade >= 1:
                self.fade = 1
                if self.next_scene is not None:
                    self.scene = self.next_scene
                    self.next_scene = None
                self.fade_dir = -1
        elif self.fade_dir == -1:
            self.fade -= dt * 3
            if self.fade <= 0:
                self.fade = 0
                self.fade_dir = 0
        self.render()

    def render(self):
        self.scene.draw(self.canvas)
        if self.fade > 0:
            f = pygame.Surface((W, H), pygame.SRCALPHA)
            f.fill((*self.fade_color, int(255 * self.fade)))
            self.canvas.blit(f, (0, 0))
        pygame.transform.scale(self.canvas, (WINDOW_W, WINDOW_H), self.window)

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self.input.begin_frame()
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.running = False
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    self.toggle_fullscreen()
                else:
                    self.input.handle_event(e)
            self.step(dt)
            pygame.display.flip()
        pygame.quit()
