"""Read current cloth geometry and attachment without running its native solver."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def properties(value):
    result = {}
    for prop in value.bl_rna.properties:
        if prop.identifier == 'rna_type' or prop.type in ('POINTER', 'COLLECTION'):
            continue
        item = getattr(value, prop.identifier)
        result[prop.identifier] = list(item) if getattr(prop, 'is_array', False) else item
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scene', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.scene), load_ui=False, use_scripts=False)
    report = dict(source=str(args.scene), source_sha256=sha(args.scene), blender=bpy.app.version_string,
                  objects={}, rig={}, scope='Read-only geometry; all Cloth disabled before sampling')
    original_states = {}
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            original_states[(obj.name,mod.name)] = dict(viewport=mod.show_viewport, render=mod.show_render)
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    bpy.context.scene.frame_set(1)
    rig = bpy.data.objects['Templar']
    report['rig'] = dict(action=rig.animation_data.action.name,
                        bones={b.name:dict(head=list(rig.matrix_world @ b.head),
                                          tail=list(rig.matrix_world @ b.tail))
                               for b in rig.pose.bones if any(term in b.name for term in
                                   ('Spine', 'Shoulder', 'Arm', 'Hand', 'Head', 'Hips'))})
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or not any(word in obj.name.lower() for word in ('cape', 'cloak', 'mantle')):
            continue
        world = np.array([list(obj.matrix_world @ v.co) for v in obj.data.vertices])
        coords = np.array([list(v.co) for v in obj.data.vertices])
        cloth = next((mod for mod in obj.modifiers if mod.type == 'CLOTH'), None)
        record = dict(vertices=len(world), faces=len(obj.data.polygons), hidden_render=obj.hide_render,
                      hidden_viewport=obj.hide_viewport, hidden_set=obj.hide_get(),
                      local_range=[coords.min(axis=0).tolist(), coords.max(axis=0).tolist()],
                      world_range=[world.min(axis=0).tolist(), world.max(axis=0).tolist()],
                      matrix=[list(row) for row in obj.matrix_world],
                      parent=obj.parent.name if obj.parent else None, parent_bone=obj.parent_bone,
                      constraints=[dict(name=c.name, type=c.type, influence=c.influence,
                                        target=c.target.name if hasattr(c,'target') and c.target else None,
                                        subtarget=getattr(c,'subtarget',None),
                                        inverse=[list(row) for row in c.inverse_matrix] if c.type=='CHILD_OF' else None)
                                   for c in obj.constraints],
                      modifiers=[dict(name=m.name, type=m.type, **original_states[(obj.name,m.name)])
                                 for m in obj.modifiers],
                      keys=len(obj.data.shape_keys.key_blocks) if obj.data.shape_keys else 0,
                      groups=[group.name for group in obj.vertex_groups],
                      materials=[slot.material.name if slot.material else None for slot in obj.material_slots])
        weights = np.array([[next((item.weight for item in v.groups if item.group==group.index),0.)
                             for group in obj.vertex_groups] for v in obj.data.vertices])
        if cloth:
            record.update(settings=properties(cloth.settings), collisions=properties(cloth.collision_settings))
            group = obj.vertex_groups.get(cloth.settings.vertex_group_mass)
            if group:
                pin = weights[:,group.index]
                record['pin_bins'] = dict(hard=int((pin>.99).sum()), graded=int(((pin>0)&(pin<=.99)).sum()),
                                          free=int((pin==0).sum()))
        report['objects'][obj.name] = record
        name = obj.name.replace('|','_').replace('/','_')
        np.savez_compressed(args.out/(name+'.npz'), local=coords, world=world, weights=weights,
                            faces=np.array([list(p.vertices) for p in obj.data.polygons],dtype=object))
    (args.out/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')
    print('R26 INVENTORY',len(report['objects']),flush=True)


if __name__ == '__main__':
    main()
