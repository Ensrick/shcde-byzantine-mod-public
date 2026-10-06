"""Isolated horse/front-cloth feasibility bake, not a finished mounted action."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOURCE, HORSE_SOURCE, OUT = [Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:3]]
OUT.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(HORSE_SOURCE)=='9cae5cba7bf34a0a703396408488758b292c6a4d858d24d16d083be650f79c51'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
rig=bpy.data.objects['AnimalArmature']
cloth_obj=bpy.data.objects['Crusader R4 | sewn neck and split forepart']
cloth=next(m for m in cloth_obj.modifiers if m.type=='CLOTH')
for o in scene.objects:
    if not o.hide_render:o.hide_set(False);o.hide_viewport=False
    if o.type=='MESH' and (o.name in {'Body','Helmet','Shield','Crusader R4 | split implied mail hem'} or 'Hospitaller' in o.name or 'lance' in o.name.lower()):
        o.hide_render=True
    for m in o.modifiers:
        if m.type=='COLLISION':m.show_render=m.show_viewport=False
with bpy.data.libraries.load(str(HORSE_SOURCE),link=False) as (available,appended):
    appended.objects=['AnimalArmature']
    appended.actions=['Kenchoo_Proof_Gallop_Registered']
donor=appended.objects[0]
action=appended.actions[0]
assert action is not None
for b in rig.pose.bones:
    original=donor.pose.bones[b.name]
    assert np.max(np.abs(np.array(b.bone.matrix_local)-np.array(original.bone.matrix_local)))<1e-6
    for c,d in zip(b.constraints,original.constraints):
        assert c.name==d.name and c.type==d.type
        c.mute=d.mute
        c.influence=d.influence
rig.animation_data_create()
rig.animation_data.action=None
for track in list(rig.animation_data.nla_tracks):rig.animation_data.nla_tracks.remove(track)
track=rig.animation_data.nla_tracks.new()
strip=track.strips.new('R4 diagnostic registered gallop',1,action)
strip.action_frame_start=0
strip.action_frame_end=32
strip.repeat=5
scene.frame_start=1;scene.frame_end=160;scene.render.fps=40
scene.frame_set(1)
bpy.context.view_layer.update()
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
coll=horse.modifiers.new('R4 diagnostic horse and foreleg collision','COLLISION')
horse.collision.thickness_outer=.008
horse.collision.thickness_inner=.002
horse.collision.cloth_friction=2
collection=bpy.data.collections.new('R4 diagnostic collider collection')
scene.collection.children.link(collection)
collection.objects.link(horse)
cloth.collision_settings.collection=collection
if '--surface-pins' in sys.argv:
    # Interpolating LBS weights is not the same as following an interpolated
    # moving skin triangle. Bake actual skin-following targets before simulating.
    original=cloth_obj
    driver=original.copy();driver.data=original.data.copy()
    driver.name='Crusader R4 | native pinned surface driver'
    scene.collection.objects.link(driver)
    driver.parent=None
    driver.matrix_world=original.matrix_world.copy()
    driver.hide_viewport=False;driver.hide_render=False;driver.hide_set(False)
    for m in list(driver.modifiers):
        if m.type=='ARMATURE':driver.modifiers.remove(m)
    cloth_obj=driver
    cloth=next(m for m in driver.modifiers if m.type=='CLOTH')
    cloth.show_viewport=cloth.show_render=False
    original.hide_render=True;original.hide_viewport=True
    cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=160
    pin_index=driver.vertex_groups['R4 cloth attachment'].index
    bound=[v.index for v in driver.data.vertices if any(g.group==pin_index and g.weight>0 for g in v.groups)]
    rest=np.array([list(horse.matrix_world@v.co) for v in horse.data.vertices])
    horse.data.calc_loop_triangles()
    skin_tri=[tuple(t.vertices) for t in horse.data.loop_triangles]
    skin_tree=BVHTree.FromPolygons([Vector(q) for q in rest],skin_tri,all_triangles=True)
    ids=[];factors=[];offsets=[]
    for i in bound:
        p=driver.matrix_world@driver.data.vertices[i].co
        q,normal,index,d=skin_tree.find_nearest(p)
        abc=skin_tri[index];a,b,c=(Vector(rest[j]) for j in abc)
        v0,v1,v2=b-a,c-a,q-a
        den=v0.dot(v0)*v1.dot(v1)-v0.dot(v1)**2
        u=(v1.dot(v1)*v2.dot(v0)-v0.dot(v1)*v2.dot(v1))/den
        v=(v0.dot(v0)*v2.dot(v1)-v0.dot(v1)*v2.dot(v0))/den
        side=v0.normalized();normal=v0.cross(v1).normalized();cross=normal.cross(side)
        delta=p-q
        ids.append(abc);factors.append((1-u-v,u,v))
        offsets.append((delta.dot(side),delta.dot(cross),delta.dot(normal)))
    ids=np.array(ids);factors=np.array(factors);offsets=np.array(offsets)
    driver.shape_key_add(name='Basis')
    base=np.array([v.co[:] for v in driver.data.vertices])
    for phase in range(32):
        scene.frame_set(phase+1);bpy.context.view_layer.update()
        e=horse.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
        posed=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear()
        assert len(posed)==len(rest)
        tri=posed[ids]
        side=tri[:,1]-tri[:,0];side/=np.linalg.norm(side,axis=1)[:,None]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normal/=np.linalg.norm(normal,axis=1)[:,None]
        cross=np.cross(normal,side)
        targets=(tri*factors[:,:,None]).sum(1)+side*offsets[:,0,None]+cross*offsets[:,1,None]+normal*offsets[:,2,None]
        co=base.copy();co[bound]=targets
        key=driver.shape_key_add(name=f'Sewn skin targets / phase {phase:02}')
        key.data.foreach_set('co',co.astype(np.float32).ravel())
        for cycle in range(5):
            center=phase+1+cycle*32
            for f,value in ((center-1,0),(center,1),(center+1,0)):
                key.value=value;key.keyframe_insert('value',frame=f)
    driver['attachment_method']='Barycentric actual posed skin plus triangle-local offset, pre-cloth targets; no post-simulation projection'
    scene.frame_set(1);bpy.context.view_layer.update()
if '--clearance-study' in sys.argv:
    cloth.settings.quality=20
    cloth.settings.bending_stiffness=.8
    cloth.collision_settings.collision_quality=12
    cloth.collision_settings.distance_min=.020
    horse.collision.thickness_outer=.012
cloth.show_viewport=cloth.show_render=True
cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=160
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='CUDA'
scene.cycles.device='GPU';scene.cycles.samples=24
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.resolution_x=600;scene.render.resolution_y=600
record=json.loads((SOURCE.parent/'build_receipt.json').read_text())
pairs=record['split_pairs']
seam=record['body_ring_ids'][0]
samples=[]
frames=[]

def geometry(obj):
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
    co=[e.matrix_world@v.co for v in me.vertices]
    tri=[tuple(t.vertices) for t in me.loop_triangles]
    e.to_mesh_clear()
    return co,tri

def render(frame,label,angle,elevation,scale):
    target=Vector((0,-.42,1.02))
    direction=Vector((math.sin(angle),-math.cos(angle),math.tan(math.radians(elevation)))).normalized()
    scene.camera.location=target+direction*16
    scene.camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale=scale
    scene.render.filepath=str(OUT/f'{label}_{frame:03}.png')
    bpy.ops.render.render(write_still=True)

solid=next(m for m in cloth_obj.modifiers if m.type=='SOLIDIFY')
for f in range(1,161):
    scene.frame_set(f);bpy.context.view_layer.update()
    co,tr=geometry(cloth_obj)
    if f%8==0:print('R4 CLOTH FRAME',f,flush=True)
    if f>=129:
        q=np.array([list(p) for p in co[:len(cloth_obj.data.vertices)]])
        frames.append(q)
        hc,ht=geometry(horse)
        ct=BVHTree.FromPolygons(co,tr,all_triangles=True)
        htree=BVHTree.FromPolygons(hc,ht,all_triangles=True)
        gaps=[(co[a]-co[b]).length for a,b in pairs]
        samples.append({'frame':f,'cloth_horse_triangle_pairs':len(ct.overlap(htree)),
                        'split_gap_min_m':min(gaps),'split_gap_max_m':max(gaps),
                        'minimum_z_m':min(p.z for p in co),'vertices':len(co),'triangles':len(tr)})
        if (f-129)%2==0:
            render(f,'front',0,8,2.5)
            render(f,'quarter',.75,30,2.9)
    if not np.isfinite(np.array([list(p) for p in co])).all():raise RuntimeError('Nonfinite cloth')

# A baked display uses fixed-topology evaluated cloth samples, not surprise
# live physics during a render. Keep the solver and its observations separate.
native=cloth_obj
co,tr=geometry(native)
e=native.evaluated_get(bpy.context.evaluated_depsgraph_get())
data=bpy.data.meshes.new_from_object(e)
display=bpy.data.objects.new('R4 diagnostic | frozen front cloth',data)
scene.collection.objects.link(display)
display.matrix_world=native.matrix_world.copy()
display.shape_key_add(name='Basis')
assert len(data.vertices)==len(co)
# Capture full thick surfaces on the last cycle independently from the thin
# observations, since render thickness also responds to changing normals.
full_frames=[]
for f in range(129,161):
    scene.frame_set(f)
    full,_=geometry(native)
    full_frames.append(np.array([list(p) for p in full]))
for index,q in enumerate(full_frames):
    key=display.shape_key_add(name=f'Native frame {129+index}')
    key.data.foreach_set('co',q.astype(np.float32).ravel())
    for f,v in ((128+index,0),(129+index,1),(130+index,0)):
        key.value=v;key.keyframe_insert('value',frame=f)
native.hide_render=True
native.hide_viewport=True
cloth.show_viewport=cloth.show_render=False
scene.frame_start=129;scene.frame_end=160;scene.frame_set(129)
path=OUT/'horse_front_cloth_gallop_DIAGNOSTIC.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(path))
np.save(OUT/'native_front_thin_samples.npy',np.array(frames))
(OUT/'gallop_receipt.json').write_text(json.dumps({'state':'PROPOSED_PARTIAL_DIAGNOSTIC',
    'source_sha256':sha(SOURCE),'horse_source_sha256':sha(HORSE_SOURCE),'action':action.name,
    'candidate_sha256':sha(path),'sampled_frames':[129,160],'samples':samples,
    'scope':'Horse and new front garment only; rider hidden, rear curtain rigid, implied front mail hidden; no mounted animation approval or installation',
    'native_collision_enabled':True,'native_frames_simulated':160,
    'external_wind':False,'actual_skin_surface_pins':'--surface-pins' in sys.argv,
    'clearance_study':'--clearance-study' in sys.argv,
    'solver_quality':cloth.settings.quality,'bending_stiffness':cloth.settings.bending_stiffness,
    'collision_quality':cloth.collision_settings.collision_quality,
    'cloth_collision_distance_m':cloth.collision_settings.distance_min,
    'horse_outer_collision_distance_m':horse.collision.thickness_outer,
    'first_last_sample_distance_rms_m':float(np.sqrt(np.mean((frames[-1]-frames[0])**2))),
    'distance_note':'Adjacent phase31/phase0, not same-phase loop closure proof'} ,indent=2))
print('R4 GALLOP DONE',flush=True)
