"""Command line: visual-art new-pack | packs | list | devices | displays | meter | play | shuffle | set | render"""
import argparse
import os
import time
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")  # before pygame is imported

import pygame
import sounddevice as sd

from visual_art import media
from visual_art.audio import AudioInput
from visual_art.new_pack import new_pack
from visual_art.player import Player
from visual_art.registry import default_packs, find_effects, find_packs, find_visuals
from visual_art.remote import RemoteInput
from visual_art.render import render
from visual_art.setlist import Setlist, read_setlist
from visual_art.show import Show

def main() -> None:
    parser = argparse.ArgumentParser(prog="visual-art", description="Live audio visuals.")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("packs", help="show installed packs of visuals")
    new_cmd = commands.add_parser("new-pack", help="make a folder for your own visuals, ready to run")
    new_cmd.add_argument("name", help="folder name, e.g. my-visuals")
    list_cmd = commands.add_parser("list", help="show available visuals")
    add_pack_option(list_cmd)
    commands.add_parser("devices", help="show audio inputs")
    commands.add_parser("displays", help="show screens, to pick one with --display")

    meter = commands.add_parser("meter", help="show input levels live, to check the mic, channel and gain")
    meter.add_argument("--device", help="audio input, by name or number from `devices`")
    meter.add_argument("--channel", type=int, default=1, help="which input on the interface (default: 1)")
    meter.add_argument("--gain", type=float, default=1.0, help="input loudness multiplier")

    play = commands.add_parser("play", help="play one visual")
    play.add_argument("name")
    add_live_options(play)

    shuffle = commands.add_parser("shuffle", help="rotate through all visuals (live set mode)")
    add_shuffle_options(shuffle)
    shuffle.add_argument("--total", type=float, metavar="MINUTES",
                         help="spread every visual evenly over this many minutes (overrides --seconds), then keep going")
    add_live_options(shuffle)

    set_cmd = commands.add_parser("set", help="one visual per song, in setlist order; you press next")
    set_cmd.add_argument("setlist", type=Path, nargs="?", default=Path("setlist.txt"),
                         help="setlist file (default: setlist.txt)")
    set_cmd.add_argument("--fade", type=float, default=3, help="crossfade and fade-to-black length in seconds")
    set_cmd.add_argument("--remote", type=int, nargs="?", const=8765, metavar="PORT",
                         help="control the set from a phone on the same Wi-Fi: serve a remote page (port 8765 unless given)")
    add_live_options(set_cmd)

    render_cmd = commands.add_parser("render", help="render an audio file to MP4")
    render_cmd.add_argument("audio", type=Path)
    render_cmd.add_argument("--out", type=Path, help="output file (default: renders/<song>.mp4)")
    which = render_cmd.add_mutually_exclusive_group(required=True)
    which.add_argument("--visual", metavar="NAME", help="render one visual for the whole song")
    which.add_argument("--shuffle", action="store_true", help="rotate through all visuals")
    add_shuffle_options(render_cmd)
    render_cmd.add_argument("--seed", type=int, help="fix the shuffle order so re-renders match")
    render_cmd.add_argument("--size", default="1920x1080", help="video size, WIDTHxHEIGHT")
    render_cmd.add_argument("--fps", type=int, default=30)
    render_cmd.add_argument("--silent", action="store_true", help="leave the audio track out")
    add_pack_option(render_cmd)
    add_fx_option(render_cmd)

    args = parser.parse_args()
    if args.command == "new-pack":
        try:
            folder = new_pack(args.name, Path.cwd())
        except ValueError as error:
            parser.error(str(error))
        print(f"  Made {folder}. Try your first visual:")
        print(f"    cd {folder.name}")
        print("    uv run visual-art play hello --windowed")
        return
    packs = find_packs()
    chosen = default_packs(packs)
    if getattr(args, "pack", None):
        for name in args.pack:
            if name not in packs:
                parser.error(f"no pack named {name!r}. Installed: {', '.join(packs)}")
        chosen = args.pack
    visuals = find_visuals(chosen)

    if args.command == "packs":
        for name, package in packs.items():
            print(f"{name:16s}  {package}" + ("  (plays by default)" if name in chosen else ""))

    elif args.command == "list":
        for name, visual in visuals.items():
            if visual.media_use is None:
                print(name)
            else:
                count = len(media.files_for(name))
                print(f"{name:10s}  media/{name}/ ({count} file{'' if count == 1 else 's'}): {visual.media_use}")

    elif args.command == "devices":
        print(sd.query_devices())

    elif args.command == "displays":
        pygame.init()
        for i, (width, height) in enumerate(pygame.display.get_desktop_sizes()):
            print(f"{i}  {width}x{height}" + ("  (main)" if i == 0 else ""))

    elif args.command == "meter":
        audio = AudioInput(parse_device(args.device), args.gain, channel=args.channel)
        audio.start()
        print("  Loud songs should reach the right-hand side now and then. Ctrl-C to stop.")
        print("  All zeros? Allow Terminal in System Settings > Privacy & Security > Microphone.")
        try:
            while True:
                frame = audio.read()
                bars = " ".join(f"{label} {'#' * int(value * 12):12s}" for label, value in
                                 (("vol", frame.volume), ("bass", frame.bass), ("mids", frame.mids), ("highs", frame.highs)))
                print(f"\r  {bars}", end="", flush=True)
                time.sleep(0.05)
        except KeyboardInterrupt:
            print()
        finally:
            audio.stop()

    elif args.command in ("play", "shuffle", "set"):
        pygame.init()
        check_display(args.display, parser)
        width, height = parse_size(args.size, parser)
        if args.command == "play":
            check_name(args.name, visuals, parser)
            show = Show(visuals, width, height, names=[args.name], effects=make_effects(args, chosen, width, height))
        elif args.command == "set":
            if not args.setlist.exists():
                parser.error(f"no setlist file at {args.setlist}")
            songs = read_setlist(args.setlist)
            if not songs:
                parser.error(f"{args.setlist} has no songs in it")
            for name, _ in songs:
                check_name(name, visuals, parser)
            setlist = Setlist(songs)
            show = Show(visuals, width, height, names=setlist.names, fade=args.fade, setlist=setlist,
                        effects=make_effects(args, chosen, width, height))
        else:
            seconds = args.seconds if args.total is None else args.total * 60 / len(visuals)
            print(f"  {len(visuals)} visuals, {seconds / 60:.1f} minutes each, shuffled; loops forever")
            show = Show(visuals, width, height, names=list(visuals), seconds=seconds, fade=args.fade,
                        effects=make_effects(args, chosen, width, height))
        remote = None
        if getattr(args, "remote", None):
            remote = RemoteInput(args.remote)
            try:
                remote.start()
            except OSError as error:
                parser.error(f"can't serve the remote on port {args.remote} ({error}); try --remote 8766")
        audio = AudioInput(parse_device(args.device), args.gain, channel=args.channel)
        Player(show, audio, fullscreen=not args.windowed, display=args.display, remote=remote).run()

    elif args.command == "render":
        width, height = parse_size(args.size, parser)
        if args.visual:
            check_name(args.visual, visuals, parser)
            show = Show(visuals, width, height, names=[args.visual], effects=make_effects(args, chosen, width, height))
        else:
            show = Show(visuals, width, height, names=list(visuals),
                        seconds=args.seconds, fade=args.fade, seed=args.seed,
                        effects=make_effects(args, chosen, width, height))
        out = args.out or Path("renders") / f"{args.audio.stem}.mp4"
        pygame.init()
        media.realtime = False  # wait for every picture and video frame, so the video is exact
        render(args.audio, out, show, width, height, args.fps, include_audio=not args.silent)
        print(f"  wrote {out}")


def add_live_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--device", help="audio input, by name or number from `devices`")
    parser.add_argument("--gain", type=float, default=1.0, help="input loudness multiplier")
    parser.add_argument("--channel", type=int, default=1, help="which input on the interface the mic is plugged into (default: 1)")
    parser.add_argument("--display", type=int, default=0, help="screen number from `displays` (default: main)")
    parser.add_argument("--windowed", action="store_true", help="open in a window instead of fullscreen")
    parser.add_argument("--size", default="1920x1080", help="drawing size, WIDTHxHEIGHT, stretched to fit the screen")
    add_pack_option(parser)
    add_fx_option(parser)


def add_pack_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--pack", action="append", metavar="NAME",
                        help="play this pack (repeat for several); default: every installed pack, see `packs`")


def add_fx_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--fx", type=float, default=1.0,
                        help="strength of the packs' effects over every visual: 0 = off, 1 = normal, 1.5 = more")


def make_effects(args, pack_names: list[str], width: int, height: int) -> list:
    return [effect(width, height, args.fx) for effect in find_effects(pack_names)]


def add_shuffle_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--seconds", type=float, default=45, help="time on each visual")
    parser.add_argument("--fade", type=float, default=4, help="crossfade length in seconds")


def check_name(name: str, visuals: dict, parser: argparse.ArgumentParser) -> None:
    if name not in visuals:
        parser.error(f"no visual named {name!r}. Try: {', '.join(visuals)}")


def check_display(display: int, parser: argparse.ArgumentParser) -> None:
    count = pygame.display.get_num_displays()
    if not 0 <= display < count:
        parser.error(f"no display {display}. There are {count}; see `visual-art displays`")


def parse_device(device: str | None):
    """sounddevice takes a number or a (partial) name."""
    return int(device) if device is not None and device.isdigit() else device


def parse_size(size: str, parser: argparse.ArgumentParser) -> tuple[int, int]:
    try:
        width, height = (int(n) for n in size.lower().split("x"))
    except ValueError:
        parser.error(f"--size must look like 1920x1080, got {size!r}")
    if width % 2 or height % 2:
        parser.error("--size needs even numbers (H.264 requires it)")
    return width, height
