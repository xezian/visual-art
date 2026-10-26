"""Bloom: bright parts of the picture bleed soft light around them, more with the bass."""
import pygame

from visual_art.audio import AudioFrame
from visual_art.effect import Effect

SHRINK = 8  # the blurred copy is 1/8 the size of the screen


class GlowEffect(Effect):
    def __init__(self, width: int, height: int, strength: float = 1.0) -> None:
        super().__init__(width, height, strength)
        self.small = pygame.Surface((max(width // SHRINK, 1), max(height // SHRINK, 1)))
        self.blur = pygame.Surface((width, height))
        self.bass = 0.0

    def update(self, audio: AudioFrame, dt: float) -> None:
        self.bass += (audio.bass - self.bass) * min(1.0, dt * 6)

    def apply(self, surface: pygame.Surface) -> None:
        # Shrinking and stretching back up blurs the picture; adding it on top makes it glow.
        pygame.transform.smoothscale(surface, self.small.get_size(), self.small)
        amount = int(255 * min(1.0, (0.25 + 0.35 * self.bass) * self.strength))
        self.small.fill((amount, amount, amount), special_flags=pygame.BLEND_MULT)
        pygame.transform.smoothscale(self.small, surface.get_size(), self.blur)
        surface.blit(self.blur, (0, 0), special_flags=pygame.BLEND_ADD)
