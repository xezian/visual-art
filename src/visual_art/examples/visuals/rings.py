"""Rings flowing outward from the centre. The bass pushes them faster, the mids
spread them apart, and their colours drift around the colour wheel."""
import pygame

from visual_art.audio import AudioFrame
from visual_art.visual import Visual

RINGS = 24


class RingsVisual(Visual):
    soften = 2  # drawn at half size and stretched, so the rings are soft

    def __init__(self, width: int, height: int) -> None:
        super().__init__(width, height)
        self.offset = 0.0  # how far the rings have flowed outward
        self.space = 20.0
        self.hue = 0.0

    def update(self, audio: AudioFrame, dt: float) -> None:
        target = self.height * (0.03 + 0.05 * audio.mids)
        self.space += (target - self.space) * min(1.0, dt * 3)
        self.offset = (self.offset + dt * self.height * (0.02 + 0.08 * audio.bass)) % self.space
        self.hue = (self.hue + dt * 15) % 360

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((0, 0, 0))
        center = (self.width // 2, self.height // 2)
        for i in range(RINGS):
            color = pygame.Color(0)
            # Rings fade into the dark as they spread out.
            color.hsva = ((self.hue + i * 9) % 360, 70, 100 * (1 - i / RINGS), 100)
            pygame.draw.circle(surface, color, center, int(self.offset + i * self.space), width=2)
