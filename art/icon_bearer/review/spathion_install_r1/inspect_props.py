"""Read-only inventory of original held, sheathed and dropped gear datablocks."""
import ast
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
TOOLS = REPO / 'runtime/preview/tools'
sys.path.insert(0, str(TOOLS))
import unit_icon_bearer_final as base
import unit_icon_bearer_attacks as attacks
import unit_icon_bearer_victory as victory
tree = ast.parse((HERE.parent / 'spathion_fit_r1/build_review_r2.py').read_text(encoding='utf-8'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'data_signature'], type_ignores=[]), '<gear signature>', 'exec'))
sources = {k: (base.ROOT / stem / (stem + '_LOCAL.blend'), digest) for k, (stem, digest, _blocks) in base.SCENES.items()}
sources.update({k: (base.ROOT / stem / (stem + '_LOCAL.blend'), digest) for k, (stem, digest, _a, _b) in attacks.SCENES.items()})
sources['victory'] = (victory.BLEND, victory.SHA)
report = {}
for key, (path, digest) in sources.items():
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, key
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        names = [n for n in src.objects if any(s in n.lower() for s in ['spathion', 'scabbard', 'sword'])]
        dst.objects = names
    rows = []
    for o in dst.objects:
        row = dict(name=o.name, type=o.type, parent=o.parent.name if o.parent else None,
            parent_type=o.parent_type, parent_bone=o.parent_bone, basis=[list(r) for r in o.matrix_basis],
            modifiers=[(m.name, m.type) for m in o.modifiers], visibility=o.hide_render,
            materials=[(s.material.name if s.material else None, s.link) for s in o.material_slots],
            action=o.animation_data.action.name if o.animation_data and o.animation_data.action else None)
        if o.type == 'MESH':
            row.update(mesh=o.data.name, signature=data_signature(o.data), vertices=len(o.data.vertices),
                vertex_groups=[g.name for g in o.vertex_groups],
                bounds=[list(c) for c in o.bound_box])
        rows.append(row)
    report[key] = dict(scene=path.relative_to(REPO).as_posix(), sha256=digest, objects=rows)
    print(key, [(r['name'], r.get('mesh'), r.get('vertices'), r['modifiers']) for r in rows], flush=True)
(HERE / 'original_props.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
