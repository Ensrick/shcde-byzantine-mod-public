"""Reopen physical topology, all keys/groups/controller and exact UV corner mapping."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import anim_cookbook as ac
candidate=Path(bpy.data.filepath);folder=candidate.parent;root=folder.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def capture():
    cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];mesh=cloth.data;mesh.calc_loop_triangles()
    keys={key.name:np.array([tuple(p.co) for p in key.data],dtype=np.float32) for key in mesh.shape_keys.key_blocks}
    groups={g.name:{v.index:x.weight for v in mesh.vertices for x in v.groups if x.group==g.index} for g in cloth.vertex_groups}
    ad=mesh.shape_keys.animation_data
    controller=[dict(path=f.data_path,index=f.array_index,keys=[dict(co=list(k.co),interpolation=k.interpolation) for k in f.keyframe_points]) for f in ac.channelbag(ad.action).fcurves]
    return dict(vertices=len(mesh.vertices),faces=[list(p.vertices) for p in mesh.polygons],triangles=[list(t.vertices) for t in mesh.loop_triangles],
        materials=[m.name for m in mesh.materials],triangle_materials=[mesh.polygons[t.polygon_index].material_index for t in mesh.loop_triangles],
        triangle_uv={layer.name:[list(layer.data[i].uv) for t in mesh.loop_triangles for i in t.loops] for layer in mesh.uv_layers},
        keys=keys,groups=groups,controller=controller,slot=ad.action_slot.identifier if ad.action_slot else None,
        world=np.array(cloth.matrix_world))
B=capture();assert B['vertices']==2754 and len(B['faces'])==5215 and all(len(f)==3 for f in B['faces'])
baseline=root/'self_clear_rest_v2/Lord_Death_Unified_NATIVE_SETUP.blend'
bpy.ops.wm.open_mainfile(filepath=str(baseline));A=capture()
assert B['triangles']==A['triangles'] and B['triangle_materials']==A['triangle_materials'] and B['triangle_uv']==A['triangle_uv'] and B['materials']==A['materials']
assert B['keys'].keys()==A['keys'].keys() and all(np.array_equal(A['keys'][name],points) for name,points in B['keys'].items())
assert B['groups']==A['groups'] and B['controller']==A['controller'] and B['slot']==A['slot'] and B['slot'] is not None
assert np.array_equal(B['world'],A['world'])
record=dict(pass_setup=True,setup_sha256=sha(candidate),baseline_setup_sha256=sha(baseline),vertices=2754,triangles=5215,
    all_keys_bitwise_equal=True,all_groups_exact=True,controller_and_slot_exact=True,initial_triangle_indices_exact=True,uv_corners_material_mapping_exact=True,world_matrix_exact=True,
    scope='Saved generated-cloth topology changes from quads to their exact original initial triangles. All445+ key coordinates, complete vertex groups, active controller/slot, world matrix and mapped UV/material corners remain exact. Not physical motion or full visual acceptance.')
(folder/'explicit_triangle_setup_audit.json').write_text(json.dumps(record,indent=2));print('## Reopened explicit triangle layout/keys/groups/controller/slot/UV mapping PASS',flush=True)
