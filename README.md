# visual-art

Live visuals that react to music. Point a microphone (or a mixer, or an audio
interface) at a band, plug a laptop into a projector, and the room fills with
shapes and colour that move with the sound: one look per song, a shuffle that
runs all night with nobody touching it, or a video you render ahead of time.

It comes with a few simple example visuals. The fun part is making your own:
each visual is one short Python file, and you can start from a working one.

## Try it (about 5 minutes)

You need a Mac or Windows laptop with a microphone (built mostly on a Mac;
if something's off on Windows, open an issue). You don't need Python or
git: the first step installs a tool called [uv](https://docs.astral.sh/uv/)
that takes care of all of that.

**1. Install uv.** Open Terminal (Mac) or PowerShell (Windows), paste this and press Enter:

Mac:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows:
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then **close that window and open a new one**, so it can find uv.

**2. Run the visuals:**

```bash
uvx --from https://github.com/xezian/visual-art/archive/refs/tags/v0.1.0.tar.gz visual-art shuffle --windowed --seconds 15
```

The first time takes a minute or two while it downloads everything. A window
opens with visuals; play some music or clap and they react. Press **Space** for
the next one, **F** for fullscreen, **Q** to quit. On a Mac, say yes when it asks
to use the microphone. (Missed it? System Settings → Privacy & Security →
Microphone → turn on Terminal.)

**3. On a projector:** plug it in, then run the same line with `shuffle --display 1`
instead of `shuffle --windowed`. Leave out `--seconds 15` and each visual stays
up for 45 seconds.

## Make it yours

Want visuals that look like your band, your venue or your night? Make your own
pack: a folder of your own visuals that visual-art plays instead of the examples.

```bash
uvx --from https://github.com/xezian/visual-art/archive/refs/tags/v0.1.0.tar.gz visual-art new-pack my-visuals
cd my-visuals
uv run visual-art play hello --windowed
```

That makes a `my-visuals` folder with one starter visual,
`src/my_visuals/visuals/hello.py`: a ring of dots that swells with the bass.
Open it in any text editor, change a number or a colour, save, and run the
last line again. Copy the file to make a second visual; the file name is its
name. When you have a few, `uv run visual-art shuffle` plays them all.

No coding experience? Paste a visual's file into an AI chat assistant and
describe what you want to see: "make it a spiral", "flash white on the
drums". The rules a visual follows are short and listed under
[Writing a visual](#writing-a-visual) below.

Your pack is yours: keep it to yourself, share it, put any license on it.
If you make something cool, I'd love to see it. Open an issue and show it off.

## Commands

From a clone of this repo, or inside your pack's folder:

```bash
uv run visual-art packs        # installed packs of visuals
uv run visual-art list         # visuals in the packs that will play
uv run visual-art devices      # audio inputs
uv run visual-art displays     # screens; the projector is usually 1
uv run visual-art meter --device "USB Audio"   # live input levels, to check the mic and --gain
uv run visual-art play pulse                   # one visual
uv run visual-art shuffle --seconds 45         # all of them on a timer, with crossfades
uv run visual-art shuffle --total 60           # every visual once an hour, evenly spread
uv run visual-art set setlist.txt              # one visual per song; you press next
uv run visual-art set --remote                 # ...and move it on from your phone
uv run visual-art render song.wav --shuffle    # an MP4 that plays anywhere
```

Live options: `--device` (audio input), `--channel` (which input on the interface),
`--gain` (input loudness), `--display` (screen), `--windowed`, `--pack` (which packs),
`--fx` (effect strength: 0 = off, 1 = normal).

### At the venue

`set` plays one visual per song, in the order in [setlist.txt](setlist.txt), and
only moves on when you tell it to (with a 3-second crossfade; change it with `--fade`).
It opens on black: the first "next" fades the first song in, and "next" after the
last song fades back to black.

| To...            | In the window                       | In the terminal |
|------------------|-------------------------------------|-----------------|
| Next song        | Space, →, ↓, Page Down, N, Enter    | Enter (or `n`)  |
| Previous song    | ←, ↑, Page Up, Backspace            | `b`             |
| Jump to song 1-10| 1-9, 0                              | the number      |
| Quit             | Q or Esc                            | `q`             |

Bluetooth foot pedals and page-turner remotes send arrow or Page Up/Down keys,
so they work as long as the visuals window has focus.

**From your phone:** add `--remote` and the terminal prints an address like
`http://Your-Mac.local:8765`. Open it on a phone on the same network: a big NEXT
button, back, and the setlist (tap a song to jump to it). NEXT rests for 2 seconds
after each tap, so a double tap can't skip a song. Venue Wi-Fi is often flaky or
blocks devices from seeing each other, so the sure way is to turn on your phone's
hotspot and join it from the laptop. The first time, macOS asks whether Python may
accept incoming connections: say Allow. Anyone on the same network can open the
page, which is another reason to use your own hotspot.

For a show with nobody at the laptop, use `shuffle --total 60`: if a visual
ever crashes, the show skips to the next one instead of stopping. Use an
extended (not mirrored) display so notifications stay off the projector, and
turn on Do Not Disturb.

Backup plan: render the set to MP4 ahead of time and bring it on a USB stick
formatted exFAT.

## How packs work

`visual-art new-pack` (above) sets all of this up for you; this is what it makes.
A pack is a small Python package with a `visuals/` folder and, optionally, an
`effects/` folder. Each file in them is one visual or effect, and the file name
is its name. Once your pack is installed, visual-art plays your visuals instead
of the examples.

```
my-band-visuals/
├── pyproject.toml
├── setlist.txt
├── media/                  # your pictures and videos (see below)
└── src/my_band/
    ├── __init__.py
    ├── visuals/
    │   ├── __init__.py
    │   └── opener.py       # copy visual_art/examples/visuals/_template.py
    └── effects/
        ├── __init__.py
        └── haze.py         # copy visual_art/examples/effects/_template.py
```

```toml
# pyproject.toml
[project]
name = "my-band-visuals"
version = "0.1.0"
requires-python = ">=3.14"
dependencies = ["visual-art"]

[project.entry-points."visual_art.packs"]
my-band = "my_band"

[tool.uv.sources]
visual-art = { url = "https://github.com/xezian/visual-art/archive/refs/tags/v0.1.0.tar.gz" }

[tool.uv.build-backend]
module-name = "my_band"   # the folder under src/

[build-system]
requires = ["uv_build>=0.12.10,<0.13.0"]
build-backend = "uv_build"
```

Then, in your pack's folder, `uv sync` and `uv run visual-art list`.
Your pack's repo can be public or private, under any license you like.

While you work on visual-art and your pack together, point the source at your
local clone instead: `visual-art = { path = "../visual-art", editable = true }`.

### Writing a visual

Start from [examples/visuals/_template.py](src/visual_art/examples/visuals/_template.py).

- Set up in `__init__`, change state in `update(audio, dt)`, paint in `draw(surface)`.
- Multiply all movement by `dt`.
- Fill the whole background at the start of `draw`.
- One `Visual` class per file; files starting with `_` are ignored.
- `soften = 2` (or 3, 4) on the class draws it smaller and stretches it up, which softens every edge.
- [palette.py](src/visual_art/palette.py) has colour helpers: `mix`, `ramp`, `cycle`, `vertical_gradient`, `glow`, `dimmed`.

### Writing an effect

Effects are layers over every visual, applied after it paints: glow, trails,
colour shifts. Start from [examples/effects/_template.py](src/visual_art/examples/effects/_template.py)
and see [examples/effects/glow.py](src/visual_art/examples/effects/glow.py).

### Pictures and videos

A visual can show your own pictures or videos: make a `Media("my_thing", size)`
in `__init__`, call `self.media.update(dt)` in `update`, draw `self.media.frame()`
(None until something loads) in `draw`, and call `self.media.close()` in `close`.
Then drop files into `media/my_thing/` in the folder you run visual-art from.
Several files take turns with crossfades, videos loop, and `tint=` recolours
them to your palette. Files load on background threads, so they never stutter.

## Working on visual-art itself

```bash
git clone https://github.com/xezian/visual-art
cd visual-art
uv sync
uv run visual-art shuffle --windowed
```

Improvements to the engine are welcome: open an issue or a pull request. Keep
the code simple and obvious, one job per file. Visuals that show off something
new the engine can do are welcome as examples; keep them plain enough to learn from.

## License

[MIT](LICENSE). Packs you make are yours: they can use any license, or none.
