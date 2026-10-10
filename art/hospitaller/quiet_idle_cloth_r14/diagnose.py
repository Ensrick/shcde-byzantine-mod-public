"""Read actual frozen surfaces; locate sword/cape crossings and temporal catch."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'sword_inspection_idle_r12'))
from common import fit, prior, sha, SWORD


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    cape = bpy.data.objects['R12 | frozen native cloak']
    body = bpy.data.objects['Foot R1 | body']
    records = []
    for frame in range(61, 302, 15):
        scene.frame_set(frame)
        vertices, faces = fit.evaluated(cape)
        parts = {}
        for name in SWORD + ['Foot R1 | short sheath']:
            obj = bpy.data.objects.get(name)
            if not obj:
                continue
            points, triangles = fit.evaluated(obj)
            pairs = fit.crossings(vertices, faces, points, triangles)
            cape_ids = sorted({v for a, b in pairs for v in faces[a]})
            touched = np.array([list(vertices[v]) for v in cape_ids])
            parts[name] = dict(pairs=len(pairs), cape_vertices=len(cape_ids),
                bounds=[touched.min(axis=0).tolist(), touched.max(axis=0).tolist()] if len(touched) else None,
                cape_ids=cape_ids)
        hand = prior.regions.selection(body, ['RightHand', 'RightHandThumb', 'RightHandIndex',
            'RightHandMiddle', 'RightHandRing', 'RightHandPinky'], .35)
        parts['right glove'] = dict(pairs=len(fit.crossings(vertices, faces, *hand[:2])), selection=hand[2])
        row = dict(frame=frame, seconds=(frame-61)/30, contacts=parts,
            cape_bounds=[np.min(vertices,axis=0).tolist(),np.max(vertices,axis=0).tolist()])
        records.append(row)
        print('CONTACT LOCATION', frame, {n:p['pairs'] for n,p in parts.items()}, flush=True)
    settings = {}
    for name in SWORD + ['Foot R1 | short sheath', 'Foot R1 | body']:
        obj = bpy.data.objects[name]
        settings[name] = dict(visible=not obj.hide_render,
            modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in obj.modifiers],
            collision={n:getattr(obj.collision,n) for n in ('thickness_outer','thickness_inner','cloth_friction','use_culling','use_normal')} if obj.collision else None)
    result = dict(source=str(args.source), source_sha256=sha(args.source),
        samples=records, equipment=settings,
        limits='Read-only sampled surface intersections; not full containment or causal physics test.')
    (args.out/'diagnosis.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    main()
