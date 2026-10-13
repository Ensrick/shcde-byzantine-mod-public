"""Fresh native Cloth; restore exact R34 actor before adding portable raw replay."""
import bpy, json, sys, hashlib, time, math
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OWN=Path(__file__).resolve().parent
sys.path[:0]=[str(OWN),str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks'),str(OWN/'material_review')]
import gear_kit as gk, compare_preservation as cp, inspect_cloth_shader
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
deps=json.loads((OWN/'NATIVE_DEPENDENCIES_V5.json').read_text())
for item in deps['files']:assert sha(item['path'])==item['sha256'],('Runtime dependency changed',item['path'])
source=Path(bpy.data.filepath);assert sha(source)=='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
inspect_cloth_shader.write_receipt(out/'SOURCE_CLOTH_SHADER.json')
scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update()
old=bpy.data.objects['Lord_R25_Native_Cape_Replay'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
visible=[o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get()]
# Exactly source-derived single sheet, not an old cached simulation.
old.hide_set(False);old.hide_viewport=False;old.hide_render=False
solid=old.modifiers[0];assert solid.type=='SOLIDIFY';solid.show_viewport=False
positions,triangles=gk.world_mesh(old);faces=[tuple(p.vertices) for p in old.data.polygons]
uv_data=[tuple(v.uv) for v in old.data.uv_layers.active.data]
solid.show_viewport=True;old.hide_render=True;old.hide_set(True)
assert positions.shape==(1073,3);pins=np.arange(37);rows=29;cols=37
excluded=['Ground','CC0_Eyes','CC0_Eyebrows','Lord_Helmet_Lips_Jan_27','Lord_Mace']
names=[n for n in visible if n not in excluded and len(gk.world_mesh(bpy.data.objects[n])[0])]
from fit_input_v5 import fit
positions=fit(positions,triangles,{n:gk.world_mesh(bpy.data.objects[n]) for n in names},out)
tree=BVHTree.FromPolygons(positions,triangles,all_triangles=True)
initial_contacts={n:len(tree.overlap(BVHTree.FromPolygons(*gk.world_mesh(bpy.data.objects[n]),all_triangles=True))) for n in names}
np.savez_compressed(out/'initial.npz',positions=positions,faces=np.asarray(faces),pins=pins,uv=np.asarray(uv_data))
(out/'INITIAL_CONTACTS.json').write_text(json.dumps({'contacts':initial_contacts,'excluded':excluded,'scope':'Exact source-derived unthickened input; covered neckline contacts measured separately from visible free-sheet intersections.'},indent=2))
print('## R35 exact input contacts',json.dumps(initial_contacts),flush=True)
# Snapshot entire visible equipped pose before changing the temporary clock.
def actor_hash():
    h=hashlib.sha256()
    for n in visible:
        v,t=gk.world_mesh(bpy.data.objects[n]);h.update(n.encode());h.update(v.tobytes());h.update(t.tobytes())
    for o in sorted([q for q in bpy.data.objects if q.type=='ARMATURE'],key=lambda q:q.name):
        h.update(o.name.encode());h.update(np.asarray(o.matrix_world).tobytes())
        for p in o.pose.bones:h.update(p.name.encode());h.update(np.asarray(p.matrix).tobytes())
    h.update(np.asarray(bpy.data.objects['Lord_Mace'].matrix_world).tobytes())
    return h.hexdigest()
expected={}
for i in range(121):
    scene.frame_set(240+i);bpy.context.view_layer.update();expected[i]=actor_hash()
clocks=[]
for ob in list(bpy.data.objects):
    if not ob.animation_data or not ob.animation_data.action:continue
    original=ob.animation_data.action;slot=ob.animation_data.action_slot
    duplicate=original.copy();duplicate.name='R35 temporary complete phase '+ob.name
    for original_fc,fc in zip(cp.action_curves(original),cp.action_curves(duplicate)):
        values=[original_fc.evaluate(240+f%120) for f in range(361)]
        for m in list(fc.modifiers):fc.modifiers.remove(m)
        fc.keyframe_points.clear();fc.keyframe_points.add(361)
        fc.keyframe_points.foreach_set('co',np.column_stack([np.arange(361),values]).ravel())
        for k in fc.keyframe_points:k.interpolation='LINEAR'
        fc.update()
    ob.animation_data.action=duplicate
    if slot:ob.animation_data.action_slot=next(s for s in duplicate.slots if s.identifier==slot.identifier)
    clocks.append({'object':ob.name,'source_action':original.name,'source_slot':slot.identifier if slot else None,'temporary_action':duplicate.name})
for i in range(121):
    scene.frame_set(i);bpy.context.view_layer.update();assert actor_hash()==expected[i%120],('Temporary actor clock differs',i)
(out/'CLOCK_QA.json').write_text(json.dumps({'status':'PASS','phases':121,'actual_surfaces':visible,'all_rigs':sorted(o.name for o in bpy.data.objects if o.type=='ARMATURE'),'mace_parent':bpy.data.objects['Lord_Mace'].parent.name,'copied_active_actions':clocks,'scope':'Temporary whole-action native warmup equals R34 at integer phases. Final source reopen discards these clocks.'},indent=2))
scene.frame_set(0);bpy.context.view_layer.update()
mesh=bpy.data.meshes.new('R35 current equipped native cloth input');mesh.from_pydata(positions.tolist(),[],faces);mesh.update();mesh.materials.append(old.data.materials[0]);uv=mesh.uv_layers.new(name=old.data.uv_layers.active.name)
for p in mesh.polygons:p.use_smooth=True
for d,q in zip(uv.data,uv_data):d.uv=q
cape=bpy.data.objects.new('Lord_R35_Native_Cloth_Solver',mesh);scene.collection.objects.link(cape)
pin=cape.vertex_groups.new(name='R35 original37 neckline pins only');pin.add(pins.tolist(),1,'REPLACE')
cape.shape_key_add(name='Source fitted Basis');flat=cape.shape_key_add(name='Measured flat cloth rest');grid=positions.reshape(rows,cols,3);z=0.
for r in range(rows):
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(grid[r],axis=0),axis=1))];arc-=arc[-1]/2
    if r:z-=float(np.linalg.norm(grid[r]-grid[r-1],axis=1).mean())
    for j in range(cols):flat.data[r*cols+j].co=(arc[j],0,z)
T0=rig.matrix_world@rig.pose.bones['spine_03'].matrix;bound=[T0.inverted()@Vector(positions[i]) for i in pins];targets=[]
for f in range(361):
    scene.frame_set(f);bpy.context.view_layer.update();T=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    key=cape.shape_key_add(name=f'R35 sewn targets {f}');target=np.asarray([T@p for p in bound]);targets.append(target)
    for i,p in zip(pins,target):key.data[int(i)].co=p
    for t,val in [(f-1,0),(f,1),(f+1,0)]:key.value=val;key.keyframe_insert('value',frame=t)
for fc in cp.action_curves(cape.data.shape_keys.animation_data.action):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
np.savez_compressed(out/'pin_targets.npz',targets=np.asarray(targets),pins=pins)
coll=bpy.data.collections.new('R35 actual current equipped collision collection');scene.collection.children.link(coll)
for n in names:
    src=bpy.data.objects[n];ob=src.copy();ob.name='R35 collider '+n;coll.objects.link(ob);ob.hide_render=True;ob.hide_viewport=False;ob.hide_set(False);ob.display_type='WIRE'
    for m in list(ob.modifiers):
        if m.type=='COLLISION':ob.modifiers.remove(m)
    ob.modifiers.new('R35 actual animated Collision','COLLISION');ob.collision.thickness_outer=.003;ob.collision.thickness_inner=.001;ob.collision.cloth_friction=.05;ob.collision.use_culling=False
cloth=cape.modifiers.new('R35 true current equipped whole-garment Cloth','CLOTH');s=cloth.settings
s.quality=20;s.mass=.035;s.air_damping=1;s.tension_stiffness=s.compression_stiffness=s.shear_stiffness=18;s.bending_stiffness=.006;s.tension_damping=s.compression_damping=s.shear_damping=3;s.bending_damping=.08;s.vertex_group_mass=pin.name;s.pin_stiffness=1;s.rest_shape_key=flat;s.use_dynamic_mesh=False
for prop in s.effector_weights.bl_rna.properties:
    if prop.type=='FLOAT' and not prop.is_readonly:setattr(s.effector_weights,prop.identifier,1 if prop.identifier in ['all','gravity'] else 0)
fields=bpy.data.collections.new('R35 isolated steady front-to-back headwind');scene.collection.children.link(fields)
bpy.ops.object.effector_add(type='WIND',location=(0,-2,1),rotation=(math.radians(-90),0,0));wind=bpy.context.object;wind.name='R35 steady headwind, no noise'
for collection in list(wind.users_collection):collection.objects.unlink(wind)
fields.objects.link(wind);wind.field.shape='PLANE';wind.field.strength=30;wind.field.noise=0;wind.field.flow=0;s.effector_weights.collection=fields;s.effector_weights.wind=1
c=cloth.collision_settings;c.collection=coll;c.use_collision=True;c.collision_quality=10;c.distance_min=.004;c.use_self_collision=True;c.self_distance_min=.002;c.self_friction=2
cloth.point_cache.frame_start=0;cloth.point_cache.frame_end=360;scene.gravity=(0,0,-9.81);scene.frame_start=0;scene.frame_end=360;scene.render.fps=60
setup={'source_sha256':sha(source),'pattern':'Lord_R25_Native_Cape_Replay','pattern_vertices':1073,'neck_pins':37,'frames':[0,360],'warmup':240,'colliders':names,'excluded_colliders':excluded,'cloth':{'quality':20,'mass':.035,'air_damping':1,'structural_stiffness':18,'bending_stiffness':.006,'structural_damping':3,'bending_damping':.08,'rest_shape_key':flat.name,'pin_group':pin.name,'dynamic_mesh':False},'collision':{'quality':10,'distance':.004,'self_distance':.002,'self_friction':2},'wind':{'strength':30,'direction':[0,1,0],'noise':0,'flow':0,'isolated':True},'recipe_sha256':sha(OWN/'build_cloth_v5.py')}
(out/'SETUP.json').write_text(json.dumps(setup,indent=2))
raw=[];observations=[];started=time.monotonic();scene.frame_set(0);bpy.context.view_layer.update()
for f in range(361):
    scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(cape)
    assert v.shape==positions.shape and np.isfinite(v).all();raw.append(v.copy())
    step=float(np.linalg.norm(raw[-1]-raw[-2],axis=1).max()) if f else 0.
    assert step<.1,('Unstable native cloth step',f,step)
    assert time.monotonic()-started<780,'Native solve exceeds13 minute bound'
    if f%30==0 or f==360:
        row={'frame':f,'maximum_step_m':step,'hem_z_m':float(v[:,2].min()),'rear_extent_m':float(v[:,1].max()),'pin_error_m':float(np.linalg.norm(v[pins]-targets[f],axis=1).max())};observations.append(row)
        np.savez_compressed(out/'checkpoint.npz',positions=np.asarray(raw),frame=f);(out/'progress.json').write_text(json.dumps(observations,indent=2));print('## R35 native Cloth',json.dumps(row),flush=True)
np.savez_compressed(out/'native_samples.npz',positions=np.asarray(raw),review_positions=np.asarray(raw[240:361]),faces=np.asarray(faces),pins=pins,frames=np.arange(361))
# This reset keeps every existing actor, material and hidden old garment exact.
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;old=bpy.data.objects['Lord_R25_Native_Cape_Replay']
dm=bpy.data.meshes.new('R35 verified native cape replay');dm.from_pydata(raw[240].tolist(),[],faces);dm.update();dm.materials.append(old.data.materials[0]);uv=dm.uv_layers.new(name=old.data.uv_layers.active.name)
for p in dm.polygons:p.use_smooth=True
for d,q in zip(uv.data,uv_data):d.uv=q
display=bpy.data.objects.new('Lord_R35_Native_Cape_Replay',dm);scene.collection.objects.link(display);display['r35_raw_native_replay']=True;display['team_colour_primary']=True;display.shape_key_add(name='Basis')
for i,v in enumerate(raw[240:361]):
    key=display.shape_key_add(name=f'Native frame {240+i}');key.data.foreach_set('co',v.ravel())
    for f,val in [(239+i,0),(240+i,1),(241+i,0)]:key.value=val;key.keyframe_insert('value',frame=f)
for fc in cp.action_curves(display.data.shape_keys.animation_data.action):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
solid=display.modifiers.new('R35 two millimetre wool thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
scene.frame_set(240);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
candidate=out/'Lord_R35_Cloaked_Walk.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report={'status':'NATIVE SOLVE COMPLETE; SAVED AND VISUAL QA PENDING','source':str(source),'source_sha256':sha(source),'candidate':str(candidate),'candidate_sha256':sha(candidate),'candidate_bytes':candidate.stat().st_size,'native_steps':361,'warmup_frames':240,'review_frames':[240,360],'fps':60,'replay_object':display.name,'replay_mesh':dm.name,'replay_shape_keys':dm.shape_keys.name,'replay_action':dm.shape_keys.animation_data.action.name,'colliders':names,'observations':observations,'native_samples_sha256':sha(out/'native_samples.npz'),'setup_sha256':sha(out/'SETUP.json'),'initial_sha256':sha(out/'initial.npz'),'wind':setup['wind'],'raw_maximum_step_m':float(np.linalg.norm(np.diff(np.asarray(raw),axis=0),axis=2).max()),'review_wrap_gap_m':float(np.linalg.norm(raw[360]-raw[240],axis=1).max()),'new_actor_keys':False,'scope':'Fresh native current equipped cloth. Exact original R34 actor reopened before adding only one continuous portable raw replay; no pose filtering, projection, loop closure, sprites or install.'}
(out/'build.json').write_text(json.dumps(report,indent=2));print('## R35 native replay saved',candidate,report['candidate_sha256'],flush=True)
