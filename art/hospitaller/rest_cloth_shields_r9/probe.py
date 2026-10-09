"""Read-only inventory of the exact approved pose and its garment contacts."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
SOURCE = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-wrist-r8-20261009/candidate_f/rest_wrist_r8.blend')
ROOT = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-cloth-shields-r9-20261009')
HASH = '2abc5d3d38818ac426a5468c1a38800726245a2eb4f4829230f9b0f5be32c950'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fit = module('fit_r9', HERE.parent / 'mounted_posture_r14/fit.py')
audit = module('regions_r9', HERE.parent / 'rest_pose_r6/audit.py')


def main():
    assert hashlib.file_digest(SOURCE.open('rb'), 'sha256').hexdigest() == HASH
    ROOT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    bpy.context.scene.frame_set(270)
    body = bpy.data.objects['Foot R1 | body']
    result = {'source': str(SOURCE), 'sha256': HASH, 'objects': []}
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        pts, faces = fit.evaluated(obj)
        result['objects'].append(dict(name=obj.name, visible=not obj.hide_render,
            base_vertices=len(obj.data.vertices), evaluated_vertices=len(pts),
            bounds=[[min(p[i] for p in pts), max(p[i] for p in pts)] for i in range(3)],
            modifiers=[dict(name=m.name, type=m.type, viewport=m.show_viewport, render=m.show_render) for m in obj.modifiers],
            materials=[m.name for m in obj.data.materials], matrix=[list(row) for row in obj.matrix_world]))
    result['contacts'] = {}
    for side in ('Right', 'Left'):
        region = audit.selection(body, [side+'Arm', side+'ForeArm'], .35)
        mantle = fit.evaluated(bpy.data.objects['R6 | fitted static mantle'])
        result['contacts'][side] = {'region': region[2],
            'mantle_crossings': len(fit.crossings(*mantle, *region[:2]))}
    result['rig'] = {'pose': {b.name:[list(row) for row in b.matrix_basis] for b in bpy.data.objects['Templar'].pose.bones},
                     'actions': [a.name for a in bpy.data.actions]}
    (ROOT/'probe.json').write_text(json.dumps(result, indent=2)+'\n')
    print('PROBED', len(result['objects']), result['contacts'], flush=True)


if __name__ == '__main__':
    main()
