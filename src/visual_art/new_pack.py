"""`visual-art new-pack NAME`: a ready-to-run folder for your own visuals."""
import re
from importlib.metadata import version
from pathlib import Path

REPO = "https://github.com/xezian/visual-art"

PYPROJECT = '''[project]
name = "{name}"
version = "0.1.0"
requires-python = ">=3.14"
dependencies = ["visual-art"]

# This is what makes visual-art find your visuals and effects.
[project.entry-points."visual_art.packs"]
{name} = "{module}"

[tool.uv.sources]
visual-art = {{ url = "{repo}/archive/refs/tags/v{version}.tar.gz" }}

[tool.uv.build-backend]
module-name = "{module}"

[build-system]
requires = ["uv_build>=0.12.10,<0.13.0"]
build-backend = "uv_build"
'''

README = '''# {name}

My visuals for [visual-art]({repo}).

```bash
uv run visual-art play hello --windowed   # try the starter visual
uv run visual-art shuffle                 # all of my visuals, fullscreen
```

Each file in `src/{module}/visuals/` is one visual, and the file name is its name.
Copy `hello.py` to make another. Effects (layers over every visual) go in
`src/{module}/effects/`. Pictures and videos for a visual go in `media/<visual name>/`.
'''

HELLO = '''"""A starter visual: a ring that swells with the bass and spins with the highs.
Change anything, save, and run `uv run visual-art play hello --windowed` again.

Audio values you can use in update():
  audio.volume  audio.bass  audio.mids  audio.highs   roughly 0 (silent) to 1 (loud)
  audio.spectrum   array of loudness per frequency, low -> high
  audio.samples    the raw waveform, floats -1..1
"""
import math

import pygame

from visual_art import palette
from visual_art.audio import AudioFrame
from visual_art.visual import Visual

COLORS = [(255, 60, 160), (255, 220, 40), (60, 220, 255)]  # pick your own!


class HelloVisual(Visual):
    def __init__(self, width: int, height: int) -> None:
        super().__init__(width, height)
        # Set up anything you need to remember between frames.
        self.size = 0.0
        self.turn = 0.0

    def update(self, audio: AudioFrame, dt: float) -> None:
        # React to the music. Multiply any movement by dt.
        target = self.height * (0.1 + 0.3 * audio.bass)
        self.size += (target - self.size) * min(1.0, dt * 6)
        self.turn += dt * (0.2 + 2 * audio.highs)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((0, 0, 0))  # always clear first
        cx, cy = self.width / 2, self.height / 2
        for i in range(12):
            angle = self.turn + i * math.pi / 6
            x = cx + math.cos(angle) * self.size
            y = cy + math.sin(angle) * self.size
            color = palette.cycle(COLORS, i / 12)
            pygame.draw.circle(surface, color, (int(x), int(y)), int(self.height * 0.03))
'''

GITIGNORE = '''.venv/
__pycache__/
renders/
media/
.DS_Store
'''


def new_pack(name: str, parent: Path) -> Path:
    """Make parent/name/ with a pyproject, a starter visual and room for effects.
    Returns the folder, whose name may be tidied up (lowercase, dashes)."""
    name = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")  # "My Visuals" -> my-visuals
    module = name.replace("-", "_")
    if not module or module[0].isdigit():
        raise ValueError("start the pack name with a letter, like my-visuals")
    folder = parent / name
    if folder.exists():
        raise ValueError(f"{folder} already exists")
    fields = {"name": name, "module": module, "repo": REPO, "version": version("visual-art")}
    files = {
        "pyproject.toml": PYPROJECT.format(**fields),
        "README.md": README.format(**fields),
        ".gitignore": GITIGNORE,
        f"src/{module}/__init__.py": "",
        f"src/{module}/visuals/__init__.py": "",
        f"src/{module}/visuals/hello.py": HELLO,
        f"src/{module}/effects/__init__.py": "",
    }
    for path, text in files.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text)
    (folder / "media").mkdir()
    return folder
