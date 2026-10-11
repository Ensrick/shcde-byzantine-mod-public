"""Fixed-source / fixed-light 3D team-material correction proof, no export."""
import importlib.util
from pathlib import Path

H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('_r140_materials', H / 'materials.py')
materials = importlib.util.module_from_spec(spec)
spec.loader.exec_module(materials)
path = H.parent / 'team_review_r133/render.py'
code = path.read_text(encoding='utf8')
anchor = 'paint.set_pattern(pattern);paint.set_team(None)'
assert code.count(anchor) == 1
code = code.replace(anchor, anchor + '\noriginal_materials={m.name:checks.material_hash(m) for m in bpy.data.materials}\nbrightness_changes=materials.apply()')
anchor = "assert checks.sha(p)==row['sha256']\nout="
assert code.count(anchor) == 1
code = code.replace(anchor, "assert all(checks.material_hash(bpy.data.materials[n])==h for n,h in original_materials.items())\n" + anchor)
code = code.replace("'state':'PROPOSED palette brightness review; unchanged neutral brightness, no export/install'", "'state':'PROPOSED R140 darker 3D team materials; author review pending; no sprite export/install','brightness_changes':brightness_changes,'original_materials_preserved':True")
code = code.replace('R133 NEUTRAL AND MASK REVIEW COMPLETE', 'R140 DARKER TEAM MATERIAL REVIEW COMPLETE')
exec(compile(code, str(path), 'exec'), {'__file__': str(path), '__name__': '__main__', 'materials': materials})
