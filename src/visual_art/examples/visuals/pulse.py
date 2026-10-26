"""A circle that swells with the bass and slowly changes colour with the highs."""
import pygame

from visual_art import palette
from visual_art.audio import AudioFrame
from visual_art.visual import Visual


class PulseVisual(Visual):
    def __init__(self, width: int, height: int) -> None:
        super().__init__(width, height)
        self.radius = 0.0
        self.hue = 0.0
        self.halo = palette.glow(int(height * 0.5), (90, 120, 255), 0.6)

    def update(self, audio: AudioFrame, dt: float) -> None:
        target = self.height * (0.08 + 0.3 * audio.bass)
        # Ease toward the target so the pulse is smooth, not jittery.
        self.radius += (target - self.radius) * min(1.0, dt * 6)
        self.hue = (self.hue + dt * (10 + 80 * audio.highs)) % 360

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((8, 8, 16))
        center = (self.width // 2, self.height // 2)
        surface.blit(self.halo, self.halo.get_rect(center=center), special_flags=pygame.BLEND_ADD)
        color = pygame.Color(0)
        color.hsva = (self.hue, 60, 100, 100)
        pygame.draw.circle(surface, color, center, int(self.radius))
