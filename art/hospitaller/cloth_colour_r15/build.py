"""Copy actual R14 action scenes; change four scoped material assignments only."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import recipe


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,default=str).encode()).hexdigest()


def array_hash(data,attribute,size):
    x=np.empty(len(data)*size,np.float32)
    data.foreach_get(attribute,x)
    return hashlib.sha256(x.tobytes()).hexdigest()


def snapshot():
    meshes={}
    for mesh in bpy.data.meshes:
        meshes[mesh.name]=dict(co=array_hash(mesh.vertices,'co',3),
            faces=digest([(list(p.vertices),p.material_index,p.use_smooth) for p in mesh.polygons]),
            weights=digest([[(g.group,g.weight) for g in v.groups] for v in mesh.vertices]),
            uv={u.name:array_hash(u.data,'uv',2) for u in mesh.uv_layers},
            keys=[] if not mesh.shape_keys else [(k.name,k.frame,k.interpolation,array_hash(k.data,'co',3))
                for k in mesh.shape_keys.key_blocks])
    actions={}
    for action in bpy.data.actions:
        curves=[]
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for c in bag.fcurves:
                        curves.append((c.data_path,c.array_index,c.extrapolation,
                            [(tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.interpolation)
                                for p in c.keyframe_points]))
        actions[action.name]=digest(curves)
    objects={o.name:digest(dict(parent=o.parent.name if o.parent else None,
        parent_bone=o.parent_bone,local=[list(r) for r in o.matrix_basis],
        render=o.hide_render,viewport=o.hide_viewport,
        modifiers=[(m.name,m.type,m.show_render,m.show_viewport) for m in o.modifiers])) for o in bpy.data.objects}
    drivers={}
    for key in bpy.data.shape_keys:
        drivers[key.name]=[] if not key.animation_data else [(c.data_path,c.array_index,c.driver.expression,
            [(v.name,v.type,[(t.data_path,t.id.name if t.id else None) for t in v.targets]) for v in c.driver.variables])
                for c in key.animation_data.drivers]
    images={im.name:dict(size=list(im.size),space=im.colorspace_settings.name,
        packed=None if not im.packed_file else hashlib.sha256(im.packed_file.data).hexdigest())
        for im in bpy.data.images}
    materials={}
    for mat in bpy.data.materials:
        if mat.name.startswith('Foot R15 |'):
            continue
        nodes=[]
        for n in mat.node_tree.nodes if mat.use_nodes else []:
            values=[]
            for s in n.inputs:
                if hasattr(s,'default_value'):
                    v=s.default_value
                    try: v=list(v)
                    except TypeError: pass
                    values.append((s.identifier,v))
            nodes.append(dict(name=n.name,type=n.type,values=values,
                settings={k:getattr(n,k) for k in ('operation','blend_type','uv_map','attribute_name','interpolation','extension') if hasattr(n,k)},
                image=n.image.name if hasattr(n,'image') and n.image else None))
        materials[mat.name]=digest(dict(nodes=nodes,
            links=[] if not mat.use_nodes else [(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in mat.node_tree.links]))
    return dict(meshes=meshes,actions=actions,objects=objects,drivers=drivers,images=images,materials=materials)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    old=json.loads(a.source.with_name('bake.json').read_text())
    assert sha(a.source)==old['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    before=snapshot()
    print('SOURCE PROTECTED SNAPSHOT', {n:len(v) for n,v in before.items()},flush=True)
    selected=recipe.targets(scene)
    for name,r in selected.items():
        original=bpy.data.materials[r['original']]
        original.use_fake_user=True
        mat=recipe.layer(original,r['role'])
        bpy.data.objects[name].material_slots[r['slot']].material=mat
        r['candidate']=mat.name
    assert snapshot()==before,'Protected geometry/action/driver/object drift'
    print('PRE-SAVE PROTECTION EXACT',flush=True)
    scene['r15_material_delta']=json.dumps(selected)
    scene['r15_colour_scope']='Native red dye1.25 linear; cloak/mantle balance1.12; masks unchanged'
    candidate=a.out/'cloth_colour_r15.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False,use_scripts=False)
    assert snapshot()==before,'Saved protected source drift'
    print('FRESH-OPEN PROTECTION EXACT',flush=True)
    for name,r in selected.items():
        mat=bpy.data.objects[name].material_slots[r['slot']].material
        assert mat.name==r['candidate'] and mat['r15_original_material']==r['original']
        assert mat['r11_team_mask_node']==bpy.data.materials[r['original']]['r11_team_mask_node']
    assert not [(o.name,m.name) for o in bpy.data.objects for m in o.modifiers
        if m.type in ('CLOTH','COLLISION') and (m.show_render or m.show_viewport)]
    record=dict(state='PROPOSED material-only',source=str(a.source),source_sha256=sha(a.source),
        candidate=str(candidate),candidate_sha256=sha(candidate),targets=selected,
        preserved_counts={n:len(v) for n,v in before.items()},protected_digest=digest(before),
        saved_protection_exact=True,palette_sha256=sha(recipe.PALETTE),
        red_linear_gain=recipe.RED_GAIN,outer_linear_gain=recipe.OUTER_GAIN,
        white_cross_native_mask_original_materials_preserved=True,live_physics=0)
    (a.out/'material.json').write_text(json.dumps(record,indent=2)+'\n')
    old['candidate']=str(candidate)
    old['candidate_sha256']=record['candidate_sha256']
    old['r15_material_receipt']=str(a.out/'material.json')
    (a.out/'bake.json').write_text(json.dumps(old,indent=2)+'\n')
    print('SAVED EXACT MATERIAL-ONLY CANDIDATE',record['preserved_counts'],flush=True)


if __name__=='__main__':
    main()
