"""The base class every effect extends.

An effect is a layer over the whole show: after the visual (or a crossfade
between two) has painted the screen, each effect gets to change the picture,
e.g. add glow, trails or colour shifts. Effects live in a pack's effects/ folder,
and every effect in the packs that are playing is applied, in file-name order.
"""
import pygame

from visual_art.audio import AudioFrame


class Effect:
    def __init__(self, width: int, height: int, strength: float = 1.0) -> None:
        """strength comes from --fx: 0 = off, 1 = normal, more = stronger."""
        self.width = width
        self.height = height
        self.strength = strength

    def update(self, audio: AudioFrame, dt: float) -> None:
        """Change state. dt = seconds since last frame."""

    def apply(self, surface: pygame.Surface) -> None:
        """Change the finished picture on surface in place."""
        raise NotImplementedError
