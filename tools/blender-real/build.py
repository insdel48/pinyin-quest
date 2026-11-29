"""Build one guardian. From Blender, pass the guardian id after --."""
import argparse
from importlib import import_module
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specs import DIRECTORY, ROOT, guardian_spec
from common import ART, export, new_asset, studio
from haze import place_haze
from kit import markers
from render import render


def build(asset, render_studio=True, reference=None):
    spec = guardian_spec(asset)
    concept = ROOT / "art-work" / "concepts" / f"{asset}.png" if reference is None else reference.resolve(strict=True)
    beast = import_module(f"beasts.{asset}")
    root = new_asset(spec["root"])
    rig = beast.skeleton(root)
    atlas, baked, bake = beast.sculpt(rig)
    markers(rig, spec["sockets"])
    place_haze(rig, beast.HAZE)
    atlas.uv(obj for obj in root.children_recursive if obj not in baked)
    bake()
    beast.animate(rig)
    scale = getattr(beast, "SCALE", 1)
    root.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale

    # Export the contract directly to the runtime path.
    model = ROOT / "public" / spec["model"]
    export(root, model)
    studio(beast.STUDIO_SIZE, root, asset, beast.CAMERAS)
    directory = ART / "real" / asset
    if render_studio:
        render(directory, [label for label, *_ in beast.CAMERAS])
        if concept.is_file():
            subprocess.run(["uv", "run", "--no-project", "--with", "pillow", "python",
                            str(DIRECTORY.parent/"compare.py"), asset, "--reference", str(concept)],
                           cwd=ROOT, check=True)
        else:
            print(f"Concept pending: {concept}")
    return model


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", choices=sorted(path.stem for path in DIRECTORY.glob("*.json")))
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    build(args.id, not args.no_render, args.reference)
