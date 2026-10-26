"""
HOW TO MAKE A NEW EFFECT
  1. Copy this file into your pack's effects/ folder: cp _template.py my_effect.py
  2. Rename the class: TemplateEffect -> MyEffect
  3. Try it: uv run visual-art play <any visual>
Every effect in the packs that are playing runs over every visual, in file-name
order. --fx sets self.strength for all of them (0 turns them off).
"""
import pygame

from visual_art.audio import AudioFrame
from visual_art.effect import Effect


class TemplateEffect(Effect):
    def __init__(self, width: int, height: int, strength: float = 1.0) -> None:
        super().__init__(width, height, strength)
        # Make any surfaces you need once, here, not every frame.
        self.tint = pygame.Surface((width, height))
        self.level = 0.0

    def update(self, audio: AudioFrame, dt: float) -> None:
        self.level += (audio.bass - self.level) * min(1.0, dt * 5)

    def apply(self, surface: pygame.Surface) -> None:
        # The finished picture is already on surface: change it in place.
        # Here: wash a little red over everything on the bass.
        self.tint.fill((int(80 * self.level * self.strength), 0, 0))
        surface.blit(self.tint, (0, 0), special_flags=pygame.BLEND_ADD)
