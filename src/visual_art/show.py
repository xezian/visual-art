"""The current visual, the shuffle and the crossfade. No window, no clock."""
import traceback

import pygame

from visual_art.audio import AudioFrame
from visual_art.crossfade import Crossfade
from visual_art.effect import Effect
from visual_art.setlist import Setlist
from visual_art.shuffle import Shuffle
from visual_art.visual import Visual


class Show:
    def __init__(
        self,
        visuals: dict[str, type[Visual]],
        width: int,
        height: int,
        names: list[str],
        seconds: float | None = None,
        fade: float = 4.0,
        seed=None,
        setlist: Setlist | None = None,
        effects: list[Effect] | None = None,
    ) -> None:
        self.visuals = visuals
        self.width = width
        self.height = height
        self.seconds = seconds
        self.fade_seconds = fade
        # A setlist plays in order and only moves when told; otherwise shuffle.
        self.setlist = setlist
        self.order = setlist if setlist is not None else Shuffle(names, seed)
        self.current = self._make(self.order.next())
        self.fade: Crossfade | None = None
        self.time_on_screen = 0.0
        # Off-screen surfaces the crossfade draws each visual onto.
        self.old_surface = pygame.Surface((width, height))
        self.new_surface = pygame.Surface((width, height))
        # Layers drawn over every visual, in order (see effect.py).
        self.effects = effects or []

    def step(self, audio: AudioFrame, dt: float, surface: pygame.Surface) -> None:
        self.time_on_screen += dt
        if self.seconds is not None and self.fade is None and self.time_on_screen >= self.seconds:
            self.skip()

        try:
            if self.fade is not None:
                self.fade.update(audio, dt)
                self.fade.draw(surface, self.old_surface, self.new_surface)
                if self.fade.done:
                    self.fade.old.close()
                    self.current = self.fade.new
                    self.fade = None
            else:
                self.current.update(audio, dt)
                self.current.draw(surface)
        except Exception:
            # Nobody may be watching the laptop: never let one broken visual end the show.
            traceback.print_exc()
            self._recover()
            return
        for effect in self.effects:
            if effect.strength > 0:
                effect.update(audio, dt)
                effect.apply(surface)

    def skip(self) -> None:
        """Start a fade to the next visual now."""
        if len(self.order.names) > 1:
            self._fade_to(self.order.next())

    def back(self) -> None:
        """Fade back to the previous song's visual. Setlist only."""
        if self.setlist is not None and len(self.setlist.names) > 1:
            self._fade_to(self.setlist.previous())

    def jump(self, index: int) -> None:
        """Fade to song number index (0 = first). Setlist only."""
        if self.setlist is not None and index < len(self.setlist.names):
            self._fade_to(self.setlist.go_to(index))

    def _fade_to(self, name: str) -> None:
        if self.fade is not None:
            # Pressed again mid-fade: finish that fade at once and start the new one.
            self.fade.old.close()
            self.current = self.fade.new
        self.fade = Crossfade(self.current, self._make(name), self.fade_seconds)
        self.time_on_screen = 0.0

    def _recover(self) -> None:
        """A visual crashed: drop whatever was on screen and cut to the next one."""
        for visual in (self.current, self.fade.old if self.fade else None, self.fade.new if self.fade else None):
            if visual is not None:
                try:
                    visual.close()
                except Exception:
                    pass
        self.fade = None
        self.time_on_screen = 0.0
        name = self.order.next()
        print(f"  ! skipped to {name}", flush=True)
        self.current = self._make(name)

    def _make(self, name: str) -> Visual:
        # A fresh instance every time, so a visual always starts clean.
        visual = self.visuals[name]
        if visual.soften > 1:
            return Softened(visual, self.width, self.height)
        return visual(self.width, self.height)


class Softened(Visual):
    """Runs a visual at a fraction of the size and stretches it up, which blurs every edge."""

    def __init__(self, visual: type[Visual], width: int, height: int) -> None:
        super().__init__(width, height)
        self.inner = visual(width // visual.soften, height // visual.soften)
        self.canvas = pygame.Surface((self.inner.width, self.inner.height))

    def update(self, audio: AudioFrame, dt: float) -> None:
        self.inner.update(audio, dt)

    def draw(self, surface: pygame.Surface) -> None:
        self.inner.draw(self.canvas)
        pygame.transform.smoothscale(self.canvas, surface.get_size(), surface)

    def close(self) -> None:
        self.inner.close()
