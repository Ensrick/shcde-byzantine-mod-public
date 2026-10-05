"""Independent reopened checks against each R35 scene, allow only recorded RGB edits."""
import bpy, json, hashlib, sys, numpy as np
from pathlib import Path
H = Path(__file__).resolve().parent
R = H.parents[2]
sys.path[:0] = [str(H.parent/'design_r15'), str(R/'art/tools')]
import preservation as pv, gear_kit as gk
exec(compile((H.parent/'design_r23/verify.py').read_text().split("src=Path(m['source'])")[0], str(H.parent/'design_r23/verify.py'), 'exec'))
def snapshot():
    bpy.context.view_layer.update()
    attributes = {}
    for name, tag in [('Mameluke_Lower_Helmet_R14','Mameluke_Crown_Finish_R33'),
                      ('Mameluke_Seljuk_Eagle_Shield_R28','Seljuk_Shield_Eagles_R33'),
                      ('Mameluke_Dark_Metal_Lamellar_R8','Mameluke_Trouser_Regions_R20')]:
        data = bpy.data.objects[name].data.attributes[tag].data
        values = np.empty(len(data), np.float32)
        data.foreach_get('value', values)
        attributes[tag] = hashlib.sha256(values.tobytes()).hexdigest()
    return {'geometry': pv.geometry_snapshot(), 'normals': normals(), 'pose': pv.poses(),
            'rest': {o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'},
            'objects': {o.name:(list(map(list,o.matrix_world)), o.hide_render, o.hide_viewport, o.hide_get()) for o in bpy.context.scene.objects},
            'bindings': {o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'},
            'images': {im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file},
            'masks': attributes, 'materials': {x.name:graph(x) for x in bpy.data.materials if x.use_nodes}}
results = []
for v in m['variants']:
    src, dst = Path(v['source']), Path(v['candidate'])
    assert sha(src)==v['source_sha256'] and sha(dst)==v['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(src))
    before = snapshot()
    bpy.ops.wm.open_mainfile(filepath=str(dst))
    after = snapshot()
    for e in v['edits']:
        node = bpy.data.materials[e['material']].node_tree.nodes[e['node']]
        assert max(abs(a-b) for a,b in zip(node.inputs[e['input']].default_value, e['after'])) < 1e-7
        assert max(abs(a*.78-b) for a,b in zip(e['before'][:3], e['after'][:3])) < 1e-7
        node.inputs[e['input']].default_value = e['before']
    after['materials'] = {x.name:graph(x) for x in bpy.data.materials if x.use_nodes}
    assert before == after, v['finish']
    results.append({'finish':v['finish'],'candidate_sha256':v['candidate_sha256'],
                    'reopened_exact_except_11_recorded_red_palette_inputs':True,
                    'mesh_count':len(before['geometry']),'packed_images':len(before['images']),
                    'trims_cloth_roughness_normals_masks_and_pose_preserved':True})
(H/'verified.json').write_text(json.dumps({'variants':results,'installed':False},indent=2))
print('## R37 both darker red scenes independently verified', flush=True)
