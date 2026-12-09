"""Read-only scene inventory: no simulation, source mutation or save."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    with a.source.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    assert digest == '8cdaa32ca45b73bde9d4396b5f4c804690b83897118c0c78cf6bdb504db3de54'
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    for o in s.objects:
        for m in o.modifiers:
            if m.type in ('CLOTH', 'COLLISION'):
                m.show_viewport = m.show_render = False
    s.frame_set(121)
    rows = []
    for o in s.objects:
        garment = any(w in o.name.lower() for w in ('cloak', 'cape', 'mantle'))
        if not garment and (o.type != 'MESH' or o.hide_render):
            continue
        row = dict(name=o.name, garment=garment, type=o.type, hidden=o.hide_render,
                   vertices=len(o.data.vertices) if o.type == 'MESH' else 0,
                   parent=o.parent.name if o.parent else None,
                   parent_bone=o.parent_bone, materials=[m.name if m else None for m in o.data.materials]
                   if o.type == 'MESH' else [],
                   keys=[k.name for k in o.data.shape_keys.key_blocks] if o.type == 'MESH' and o.data.shape_keys else [],
                   constraints=[dict(name=c.name, type=c.type, target=c.target.name if getattr(c, 'target', None) else None,
                                     bone=getattr(c, 'subtarget', None), mute=c.mute, influence=c.influence) for c in o.constraints],
                   modifiers=[dict(name=m.name, type=m.type) for m in o.modifiers])
        for m in o.modifiers:
            if m.type != 'CLOTH':
                continue
            cs, cc = m.settings, m.collision_settings
            row['cloth'] = {key: getattr(cs, key) for key in
                            ('quality', 'mass', 'pin_stiffness', 'vertex_group_mass', 'tension_stiffness',
                             'compression_stiffness', 'shear_stiffness', 'bending_stiffness', 'air_damping', 'goal_friction')}
            row['cloth']['collisions'] = {key: getattr(cc, key) for key in
                ('use_collision', 'use_self_collision', 'collision_quality', 'distance_min', 'self_distance_min')}
            row['cloth']['collection'] = cc.collection.name if cc.collection else None
            row['cloth']['effectors'] = cs.effector_weights.collection.name if cs.effector_weights.collection else None
            group = o.vertex_groups.get(cs.vertex_group_mass)
            row['pins'] = {str(v.index): g.weight for v in o.data.vertices for g in v.groups
                           if group and g.group == group.index and g.weight > 0}
        rows.append(row)
    rig = bpy.data.objects['Templar']
    result = dict(source=str(a.source), sha256=digest, blender=bpy.app.version_string,
                  action=rig.animation_data.action.name, fps=s.render.fps,
                  start=s.frame_start, end=s.frame_end, objects=rows,
                  wind=[dict(name=o.name, strength=o.field.strength, noise=o.field.noise,
                             direction=list(o.rotation_euler), hidden=o.hide_render)
                        for o in s.objects if o.field and o.field.type == 'WIND'],
                  scope='Read-only native scene inventory; no simulation or candidate.')
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('READ ONLY PROBE COMPLETE', len(rows), flush=True)


if __name__ == '__main__':
    main()
