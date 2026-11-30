"""Blender-independent guardian contracts shared by the builder and GLB checker."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACTIONS = {
    "Idle": (3, .55, 2.25),
    "Roar": (1.6, .40, 1.05),
    "Attack": (1, .25, .50),
    "Hit": (.5, .15, .35),
    "Defeat": (1.8, .45, 1.8),
}
STORY = {enemy["id"]: dict(enemy, chapter=chapter["id"])
         for chapter in json.loads((ROOT / "src/data/story.json").read_text())["chapters"]
         for enemy in chapter["enemies"]}
DIRECTORY = Path(__file__).resolve().parent / "beasts"


def guardian_spec(asset):
    enemy = STORY[asset]
    data = json.loads((DIRECTORY / f"{asset}.json").read_text())
    armor_count = data.get("armor_count", 5 if enemy["boss"] else 3)
    assert len(data["armor"]) == armor_count, f"{asset} requires {armor_count} armor plates"
    sockets = data["sockets"]
    assert sockets.keys() == {"Core", "Mouth"}
    return dict(data, model=f"models/foes/{asset}.glb", root="Foe",
                triangles=60_000, byte_limit=3_000_000, boss=enemy["boss"], chapter=enemy["chapter"],
                attachments={**{name: value[0] for name, value in sockets.items()},
                             **{f"Armor{i}": bone for i, bone in enumerate(data["armor"], 1)}},
                action_frames={name: (duration, *data.get("frames", {}).get(name, (a, b)))
                               for name, (duration, a, b) in ACTIONS.items()})
