"""Create two otherwise identical four-facing Hoplite helmet review configs."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "sprite_config.json"
config = json.loads(BASE.read_text(encoding="utf-8"))
config["lighting_test"]["frames"] = [["idle", 1, [1, 3, 5, 7]]]
config["lighting_test"]["presets"] = ["hoplite-b"]

(HERE / "sprite_config.baseline.json").write_text(
    json.dumps(config, indent=2) + "\n", encoding="utf-8"
)
candidate = json.loads(json.dumps(config))
candidate["render"]["helmet_material_candidate"] = {
    "object": "Byzantine_Fitted_Helmet",
    "source_material": "helmet_iron",
    "slot": 0,
    "metallic": 0.82,
    "roughness": 0.36,
    "purpose": "Conservative material-only step toward Vanguard helmet; preview only",
}
(HERE / "sprite_config.candidate.json").write_text(
    json.dumps(candidate, indent=2) + "\n", encoding="utf-8"
)
