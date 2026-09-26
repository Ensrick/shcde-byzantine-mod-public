"""Build an isolated Hoplite team-colour render config; never modify the approved config."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "sprite_config.json"
original = json.loads(BASE.read_text(encoding="utf-8"))
original["lighting_test"]["frames"] = [["idle", 1, list(range(8))]]
original["lighting_test"]["presets"] = ["hoplite-b"]
(HERE / "sprite_config.baseline.json").write_text(json.dumps(original, indent=2) + "\n", encoding="utf-8")
cfg = json.loads(json.dumps(original))
cfg["team_colour"] = {
    **cfg["team_colour"],
    "status": "CANDIDATE: shield face, longer underskirt, and both padded sleeves; not installed",
    "regions": [
        {"object": "Byzantine_Left_Forearm_Shield", "material": "team_colour"},
        {"object": "Male_Peasant_Body", "material": "MI_Peasant", "polygon_vertex_count": 4,
         "expected_faces": 52},
        {"object": "Male_Peasant_Arms", "material": "MI_Peasant"},
        {"object": "Male_Peasant_Body", "material": "Byzantine_Brown_Padded_Linen"},
        {"object": "Byzantine_Padded_Sleeve_L", "material": "Byzantine dark quilted padding"},
        {"object": "Byzantine_Padded_Sleeve_R", "material": "Byzantine dark quilted padding"},
    ],
    "neutral_albedo": 0.67,
    "neutral_albedo_by_material": {"team_colour": 0.61},
    "neutral_note": "The shield paint alone drops from 0.70 to 0.61; garment masks use 0.67. The shield value remains independently configurable.",
}
cfg["render_material_overrides"] = [
    {"object": "Male_Peasant_Body", "material": "MI_Peasant", "polygon_vertex_count": 3,
     "expected_faces": 1577, "to_material": "Byzantine_Brown_Padded_Linen"},
]
OUT = HERE / "sprite_config.candidate.json"
OUT.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
print(OUT)
muted = json.loads(json.dumps(cfg))
muted["team_colour"]["status"] = "CANDIDATE, muted shield: same cloth regions/materials; only shield neutral albedo 0.50"
muted["team_colour"]["neutral_albedo_by_material"]["team_colour"] = 0.50
(HERE / "sprite_config.muted_shield.json").write_text(json.dumps(muted, indent=2) + "\n", encoding="utf-8")
