"""The raw sound wave drawn across the screen, like an oscilloscope.
Old waves linger and fade, so loud passages leave a glowing smear."""
import numpy as np
import pygame

from visual_art.audio import AudioFrame
from visual_art.visual import Visual

POINTS = 200


class WaveformVisual(Visual):
    def __init__(self, width: int, height: int) -> None:
        super().__init__(width, height)
        self.wave = np.zeros(POINTS)
        self.loudness = 0.0
        # Waves draw onto this and it fades a little each frame, which leaves trails.
        self.trails = pygame.Surface((width, height))
        self.trails.fill((0, 0, 0))
        self.xs = np.linspace(0, width, POINTS)

    def update(self, audio: AudioFrame, dt: float) -> None:
        # Pick evenly spaced samples so the line has a fixed number of points.
        picks = np.linspace(0, len(audio.samples) - 1, POINTS).astype(int)
        self.wave = audio.samples[picks]
        self.loudness += (audio.volume - self.loudness) * min(1.0, dt * 5)

    def draw(self, surface: pygame.Surface) -> None:
        self.trails.fill((12, 12, 12), special_flags=pygame.BLEND_SUB)
        ys = self.height / 2 + np.clip(self.wave * 2.5, -1, 1) * self.height * 0.4
        color = (80 + int(175 * self.loudness), 255, 160)
        pygame.draw.lines(self.trails, color, False, list(zip(self.xs.tolist(), ys.tolist())), 3)
        surface.fill((0, 0, 0))
        surface.blit(self.trails, (0, 0))
