"""Reopen all ten scenes; exact body/kit preservation and bounded trim shaders."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import common as c
m=json.loads((H/'manifest.json').read_text())
def image_normalized(g,images):
 return {'nodes':{n:tuple(list(x[:-1])+[images[x[-1]] if x[-1] else None]) for n,x in g['nodes'].items()},'links':g['links']}
assert c.sha(m['kit_source'])==m['kit_source_sha256']
bpy.ops.wm.open_mainfile(filepath=m['kit_source']);bpy.context.view_layer.update();kit=c.snap()
results=[]
for v in m['variants']:
 assert c.sha(v['source'])==v['source_sha256'];bpy.ops.wm.open_mainfile(filepath=v['source']);bpy.context.view_layer.update();old=c.snap()
 assert c.sha(v['candidate'])==v['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=v['candidate']);bpy.context.view_layer.update();new=c.snap()
 assert set(new['objects'])==set(old['objects'])|set(m['kit_objects'])
 for key in ('geo','normals','objects','curves'):
  for name,x in old[key].items():
   if key=='objects':
    assert c.gk.matrix_error(bpy.data.objects[name].matrix_world,Matrix(x[0]))<1e-6,name
    assert new[key][name][1:]==x[1:],name
   else:assert new[key][name]==x,(key,name)
  for name in m['kit_objects']:
   if name in kit[key]:
    if key=='objects':
     assert c.gk.matrix_error(bpy.data.objects[name].matrix_world,Matrix(kit[key][name][0]))<1e-6,name
     assert new[key][name][1:]==kit[key][name][1:],name
    else:assert new[key][name]==kit[key][name],(key,name)
 assert old['pose']==new['pose'] and old['rest']==new['rest']
 for name,attrs in old['attrs'].items():
  actual=dict(new['attrs'][name])
  if name==c.SWORD:
   assert actual.pop(c.HILT)[:2]==('FACE','FLOAT')
  assert actual==attrs,name
 for name in m['kit_objects']:
  if name in kit['attrs']:assert new['attrs'][name]==kit['attrs'][name],name
 for name,h in old['images'].items():assert new['images'][name]==h,name
 for name,g in old['mats'].items():assert new['mats'][name]==g,name
 expected={x['object']:x['candidate_material'] for x in v['changes']}
 for name,b in old['bindings'].items():
  assert new['bindings'][name]==([expected[name]]+b[1:] if name in expected else b),name
 for name in m['kit_objects']:
  if name not in expected:
   assert len(new['bindings'][name])==len(kit['bindings'][name])
   for a,b in zip(new['bindings'][name],kit['bindings'][name]):
    # Appending gives colliding material/image names a suffix. Compare exact
    # shader settings/links and packed map bytes, not the namespace suffix.
    assert image_normalized(new['mats'][a],new['images'])==image_normalized(kit['mats'][b],kit['images']),name
 for change in v['changes']:
  name=change['object'];mat=bpy.data.materials[change['candidate_material']];g=c.graph(mat)
  source=old['mats'][change['original_material']] if name==c.SWORD else kit['mats'][kit['bindings'][name][0]]
  # Imported images may be deduplicated by bytes. Node image names must refer
  # to identically packed maps; all other original node settings are exact.
  for n,x in source['nodes'].items():
   actual=list(g['nodes'][n]);expected_node=list(x)
   if actual[-1]!=expected_node[-1] and actual[-1] and expected_node[-1]:
    assert new['images'][actual[-1]]==kit['images'][expected_node[-1]]
    actual[-1]=expected_node[-1]
   assert tuple(actual)==tuple(expected_node),(name,n)
  removed=source['links']-g['links'];assert all(l[2:] == ('Principled BSDF','Base Color') for l in removed)
  added=set(g['nodes'])-set(source['nodes']);assert all(n.endswith(' R41') for n in added)
  for l in g['links']-source['links']:assert l[0] in added or l[2] in added,l
  palette=mat.node_tree.nodes['Exact armor trim palette R41']
  assert np.allclose(list(palette.inputs[1].default_value),v['palette'][0],atol=1e-7)
  assert np.allclose(list(palette.inputs[2].default_value),v['palette'][1],atol=1e-7)
  if name==c.SWORD:
   mask=bpy.data.objects[name].data.attributes[c.HILT]
   actual=np.empty(len(mask.data),np.float32);mask.data.foreach_get('value',actual)
   assert np.array_equal(actual,c.hilt_faces(bpy.data.objects[name].data))
   assert 0<sum(actual)<len(actual)
   assert mat.node_tree.nodes['Native disconnected hilt region R41'].attribute_name==c.HILT
   assert abs(mat.node_tree.nodes['Original metal only R41'].inputs[1].default_value-.45)<1e-7
 assert 'gear_model' not in bpy.data.objects[m['bow_object']].data
 results.append({'finish':v['finish'],'trim':v['trim'],'candidate_sha256':v['candidate_sha256'],'source_mesh_uv_skin_normals_exact':len(old['geo']),'kit_meshes_curves_transforms_exact_R40':True,'original_rigs_pose_material_graphs_packed_maps_preserved':True,'only_hilt_and_kit_trim_shader_bindings_changed':True,'hilt_face_mask_excludes_entire_blade_component':True,'native_roughness_metallic_normal_maps_preserved':True})
 print('## R41 verified',v['finish'],v['trim'],flush=True)
(H/'verified.json').write_text(json.dumps({'all_ten_saved_scenes_reopened':True,'variants':results,'coverage':'Static source/approved kit preservation and trim-only shaders; approved R40 geometry/contact coverage inherited. No game deployment or animation clearance claim.'},indent=2)+'\n')
