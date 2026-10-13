"""Disposable no-source, no-solve API/binding check for the R38 native recipe."""
from pathlib import Path
import bpy,sys,json,hashlib,time
import numpy as np

OWN=Path(__file__).resolve().parent
REPO=OWN.parents[4]
INPUT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/input.npz')
OUT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/native_review/API_BINDING.json')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
started=time.monotonic()
sys.path[:0]=[str(REPO/'art/reference_workflow/checks')]
import compare_preservation as cp
with np.load(INPUT,allow_pickle=False) as a:
    positions,faces,targets,pins,rest_flat=[a[k].copy() for k in ('positions','faces','targets','pins','rest_flat')]
mesh=bpy.data.meshes.new('Disposable R38 API fabric')
mesh.from_pydata(positions.tolist(),[],faces.tolist());mesh.update()
cape=bpy.data.objects.new('Disposable R38 API cape',mesh);bpy.context.scene.collection.objects.link(cape)
cape.shape_key_add(name='Loosely placed Basis')
rest=cape.shape_key_add(name='True planar textile rest');rest.data.foreach_set('co',rest_flat.ravel())
warmup,final=120,240
phase=lambda frame:0 if frame<=warmup else (frame-warmup)%120
for i in range(120):
    key=cape.shape_key_add(name=f'R38 binding phase{i}')
    for p,q in zip(pins,targets[i]):key.data[int(p)].co=q
    for frame in range(final+1):
        key.value=1 if phase(frame)==i else 0;key.keyframe_insert('value',frame=frame)
for curve in cp.action_curves(cape.data.shape_keys.animation_data.action):
    for key in curve.keyframe_points:key.interpolation='LINEAR'
errors=[];rest_values=[];sums=[]
nonpin=np.ones(len(positions),bool);nonpin[pins]=False
for frame in range(241):
    bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
    evaluated=cape.evaluated_get(bpy.context.evaluated_depsgraph_get());value=evaluated.to_mesh()
    try:
        actual=np.empty(len(positions)*3,np.float32);value.vertices.foreach_get('co',actual);actual=actual.reshape(-1,3)
        errors.append([float(np.max(np.abs(actual[pins]-targets[phase(frame)]))),float(np.max(np.abs(actual[nonpin]-positions[nonpin])))])
    finally:evaluated.to_mesh_clear()
    rest_values.append(rest.value)
    sums.append(sum(cape.data.shape_keys.key_blocks[f'R38 binding phase{i}'].value for i in range(120)))
assert np.max(errors)<2e-7,(np.max(errors),errors.index(max(errors)))
assert set(rest_values)=={0} and set(sums)=={1}
# Inspect native APIs only after the binding check. All physics modifiers remain
# disabled, and neither evaluation nor frame stepping follows their creation.
pin=cape.vertex_groups.new(name='pins');pin.add(pins.tolist(),1,'REPLACE')
cloth=cape.modifiers.new('Disabled API-only cloth','CLOTH');cloth.show_render=False;cloth.show_viewport=False
cs,c=cloth.settings,cloth.collision_settings
cs.rest_shape_key=rest;cs.use_dynamic_mesh=False;cs.vertex_group_mass=pin.name;cs.pin_stiffness=1
cs.bending_stiffness=.006;cs.bending_damping=.02;cs.mass=2.6825/len(positions);cs.air_damping=1554/len(positions)
coll=bpy.data.collections.new('API collision collection');bpy.context.scene.collection.children.link(coll);c.collection=coll
c.use_collision=True;c.collision_quality=10;c.distance_min=.004;c.use_self_collision=True;c.self_distance_min=.002;c.self_friction=1
fields=bpy.data.collections.new('API wind collection');bpy.context.scene.collection.children.link(fields);cs.effector_weights.collection=fields
tri=cape.modifiers.new('API fixed triangles','TRIANGULATE');tri.quad_method='FIXED';tri.ngon_method='CLIP';tri.keep_custom_normals=False
solid=cape.modifiers.new('API shell','SOLIDIFY');solid.thickness=.002;solid.offset=0
assert cs.rest_shape_key.as_pointer() == rest.as_pointer() and not cs.use_dynamic_mesh and not cloth.show_render and not cloth.show_viewport
OUT.parent.mkdir(parents=True,exist_ok=True)
record={'status':'PASS bounded API and all241 binding phases; no solve/source save',
        'blender':bpy.app.version_string,'recipe_sha256':sha(__file__),'input_sha256':sha(INPUT),
        'vertices':len(positions),'pins':pins.tolist(),'all_binding_phases':241,'maximum_pin_coordinate_error_m':float(np.max(np.asarray(errors)[:,0])),
        'maximum_unpinned_coordinate_error_m':float(np.max(np.asarray(errors)[:,1])),
        'flat_rest_key_influence_values':sorted(set(rest_values)),'sum_of_binding_key_weights':sorted(set(sums)),
        'native_cloth_rest_key_API':True,'dynamic_mesh_disabled':True,'cloth_disabled':True,
        'collision_collection_API':True,'self_collision_API':True,'wind_collection_API':True,
        'fixed_tri_and_2mm_solidify_API':True,'native_saves':0,'native_solves':0,'source_loaded':False,
        'elapsed_s':time.monotonic()-started,'limits':'Disposable actual input mesh only; not actor-clock preservation, contacts, native stability or naturality.'}
with OUT.open('x') as f:json.dump(record,f,indent=2);f.write('\n')
print(json.dumps(record))
