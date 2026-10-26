"""Finds packs, and the visuals and effects inside them.

A pack is a Python package with a visuals/ folder and, optionally, an effects/
folder. Every .py file in those folders not starting with _ holds exactly one
Visual (or Effect) class, and the file name is its name.

visual-art comes with one pack, "examples". Other packs are installed Python
packages that list themselves under the "visual_art.packs" entry point group,
in their pyproject.toml:

    [project.entry-points."visual_art.packs"]
    my-band = "my_band"
"""
import importlib
import importlib.util
import inspect
import pkgutil
from importlib.metadata import entry_points

from visual_art.effect import Effect
from visual_art.visual import Visual

EXAMPLES = "examples"


def find_packs() -> dict[str, str]:
    """{"examples": "visual_art.examples", "my-band": "my_band", ...}"""
    packs = {EXAMPLES: "visual_art.examples"}
    for entry in entry_points(group="visual_art.packs"):
        packs[entry.name] = entry.value
    return packs


def default_packs(packs: dict[str, str]) -> list[str]:
    """Every installed pack except the examples; the examples only when there's nothing else."""
    return [name for name in packs if name != EXAMPLES] or [EXAMPLES]


def find_visuals(pack_names: list[str]) -> dict[str, type[Visual]]:
    """{"bars": BarsVisual, ...} for every visual in these packs."""
    found: dict[str, type[Visual]] = {}
    packs = find_packs()
    for pack in pack_names:
        for name, visual in _classes(f"{packs[pack]}.visuals", Visual).items():
            if name in found:
                raise ValueError(f"two packs have a visual named {name!r}; rename one of them")
            found[name] = visual
    return dict(sorted(found.items()))


def find_effects(pack_names: list[str]) -> list[type[Effect]]:
    """Every effect in these packs, in pack order, then file-name order."""
    packs = find_packs()
    return [effect for pack in pack_names for effect in _classes(f"{packs[pack]}.effects", Effect).values()]


def _classes(package_name: str, base: type) -> dict[str, type]:
    """{file name: class} for every module in package_name not starting with _."""
    if importlib.util.find_spec(package_name) is None:
        return {}  # a pack doesn't have to have effects
    package = importlib.import_module(package_name)
    found = {}
    for module_info in sorted(pkgutil.iter_modules(package.__path__), key=lambda m: m.name):
        name = module_info.name
        if name.startswith("_"):
            continue
        module = importlib.import_module(f"{package_name}.{name}")
        classes = [
            obj
            for obj in vars(module).values()
            if inspect.isclass(obj)
            and issubclass(obj, base)
            and obj is not base
            and obj.__module__ == module.__name__
        ]
        if len(classes) != 1:
            raise ValueError(
                f"{module.__file__} must define exactly one {base.__name__} subclass, found {len(classes)}"
            )
        found[name] = classes[0]
    return found
