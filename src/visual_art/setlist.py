"""Plays visuals in a fixed order, one per song. It only moves when told to.

The set starts and ends on black: index -1 is black before the first song, and
len(songs) is black after the last. Next from the start fades the first song in;
next after the last song fades to black.
"""
from pathlib import Path


class Setlist:
    def __init__(self, songs: list[tuple[str, str]]) -> None:
        self.songs = songs  # [(visual name, song title), ...]
        self.names = [name for name, _ in songs]
        self.index = -1  # black, before the first song

    @property
    def dark(self) -> bool:
        """True before the first song and after the last."""
        return not 0 <= self.index < len(self.songs)

    def go_to(self, index: int) -> None:
        """Move to song number index (0 = first), or to black just past either end."""
        self.index = max(-1, min(index, len(self.songs)))

    def label(self) -> str:
        """What's on screen, for the terminal, e.g. '3/10  rings  Song Three'."""
        if self.index < 0:
            return f"black  (next: {self.songs[0][1] or self.names[0]})"
        if self.index >= len(self.songs):
            return "black  (end of the set)"
        name, title = self.songs[self.index]
        return f"{self.index + 1}/{len(self.songs)}  {name:10s}  {title}"


def read_setlist(path: Path) -> list[tuple[str, str]]:
    """Read a setlist file: one song per line, the visual name then an optional title.
    Blank lines and lines starting with # are skipped."""
    songs = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, title = line.partition(" ")
        songs.append((name, title.strip()))
    return songs
