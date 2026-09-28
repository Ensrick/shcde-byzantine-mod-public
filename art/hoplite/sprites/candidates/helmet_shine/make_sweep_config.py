"""Build isolated helmet sheen test configs from the approved team-colour base.

The config is shared by the main, alert, rest and dig render wrappers. No
material, model or installed atlas is edited. The old 0.82/0.36 sample in this
folder was too subtle at native size because the Hoplite iron texture is dark.
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
SOURCE = ROOT / "art/hoplite/sprites/candidates/team_colour/sprite_config.candidate.json"
DEST = HERE / "out" / "configs"
DEST.mkdir(parents=True, exist_ok=True)
base = json.loads(SOURCE.read_text(encoding="utf-8"))
assert base["lighting"]["preset"] == "hoplite-b"
assert len(base["render_material_overrides"]) == 1

options = {
    "baseline": None,
    "steel_24": {"metallic": 0.90, "roughness": 0.30, "albedo_gain": 2.4},
    "steel_30": {"metallic": 0.90, "roughness": 0.30, "albedo_gain": 3.0},
    "steel_42": {"metallic": 0.90, "roughness": 0.30, "albedo_gain": 4.2},
}
for name, values in options.items():
    config = json.loads(json.dumps(base))
    if values:
        config["render"]["helmet_material_candidate"] = {
            "object": "Byzantine_Fitted_Helmet",
            "source_material": "helmet_iron",
            "slot": 0,
            **values,
        }
    path = DEST / f"sprite_config.{name}.json"
    path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print(path)
