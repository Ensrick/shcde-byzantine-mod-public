"""Fresh native cloth on detailed midsurfaces; freeze without cage embedding."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np
from mathutils import Matrix, Vector

SHA = '0e4ced71adf2b8018adc267924f518dc79adedf33444019f7883c22ea413384d'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--quality', type=int, default=24)
p.add_argument('--preroll', type=int, default=48)
p.add_argument('--mass-scale', type=float, default=1.)
p.add_argument('--prepare-cape', action='store_true', help='Finish mantle and cape anchors, but leave detailed cape unbaked')
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert sha(a.scene) == SHA
a.out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
bank = json.loads(s['r12_bank'])
rig = bpy.data.objects['Templar']
start = 1-a.preroll
roles = ('shoulder mantle', 'back cape')
old = {r: bpy.data.objects[bank['copies']['Hospitaller R11 | '+r]] for r in roles}
source = {r: bpy.data.objects['R14 | fitted '+r] for r in roles}
targets = [o for o in s.objects if o.type=='MESH' and not o.hide_render and o not in old.values()]
for o in s.objects:
    hidden = o.type=='MESH' and o not in targets and o not in source.values()
    o.hide_viewport = hidden
    o.hide_set(hidden)
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport = m.show_render = False
assert len(targets) > 25


def linear(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = 'LINEAR'


def keys(o, frames, coordinates, label):
    o.shape_key_add(name='Basis')
    o.data.shape_keys.use_relative = False
    for frame, co in zip(frames,coordinates):
        k = o.shape_key_add(name=f'{label} {frame:.1f}')
        k.interpolation = 'KEY_LINEAR'
        k.data.foreach_set('co',np.asarray(co,dtype=np.float32).ravel())
        o.data.shape_keys.eval_time = k.frame
        o.data.shape_keys.keyframe_insert('eval_time',frame=float(frame))
    o.data.shape_keys.animation_data.action.name = 'R29 | '+label
    linear(o.data.shape_keys.animation_data.action)


def coordinates(o, polygons=False):
    if not polygons:
        pts, faces = fit.evaluated(o)
        return np.array(pts), faces
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    pts=np.array([tuple(ev.matrix_world@v.co) for v in mesh.vertices])
    faces=[tuple(f.vertices) for f in mesh.polygons]
    ev.to_mesh_clear()
    return pts,faces


collision = bpy.data.collections.new('R29 actual equipped surfaces')
s.collection.children.link(collision)
colliders = []
for o in targets:
    s.frame_set(1)
    initial, faces = coordinates(o,polygons=True)
    moving = False
    for f in (48,69,95,111,144):
        s.frame_set(f)
        co, now_faces = coordinates(o,polygons=True)
        assert now_faces == faces and co.shape == initial.shape, ('Actual collider polygon topology changed',o.name,f)
        moving |= bool(np.linalg.norm(co-initial,axis=1).max() > 1e-6)
    mesh = bpy.data.meshes.new('R29 exact collider '+o.name)
    mesh.from_pydata(initial.tolist(),[],faces)
    proxy = bpy.data.objects.new('R29 collider | '+o.name,mesh)
    collision.objects.link(proxy)
    proxy.hide_render = True
    if moving:
        frames = np.arange(1,144.001,.5)
        poses = []
        for f in frames:
            s.frame_set(int(f),subframe=float(f%1))
            co, check = coordinates(o,polygons=True)
            assert check == faces and co.shape == initial.shape
            poses.append(co)
        keys(proxy,frames,poses,'exact collider '+o.name)
    m = proxy.modifiers.new('Collision after actual surface deformation','COLLISION')
    m.show_viewport = m.show_render = False
    proxy.collision.thickness_outer = .004
    proxy.collision.thickness_inner = .004
    proxy.collision.cloth_friction = .05
    proxy.collision.use_culling = False
    proxy.collision.use_normal = True
    colliders.append(dict(source=o.name,proxy=proxy.name,vertices=len(initial),polygons=len(faces),
                          moving=moving,sample_step=.5 if moving else None))
    print('COLLIDER',o.name,len(initial),moving,flush=True)
assert any(c['source']=='R21 | transfer body and dependent drape' for c in colliders)
assert any(c['source']=='Kenchoo_Body_CC0_Gaits_PROOF' for c in colliders)
assert any(c['source']=='R21 | sheathed longsword carrier' for c in colliders)
assert any('enlarged mounted' in c['source'] for c in colliders)

# Keep old fields intact but isolate this bake from them, including old breezes.
effectors = bpy.data.collections.new('R29 steady headwind only')
s.collection.children.link(effectors)
bpy.ops.object.effector_add(type='WIND',location=(0,-4,2))
wind = bpy.context.object
wind.name = 'R29 steady headwind, no noise'
wind.rotation_euler = Vector((0,1,0)).to_track_quat('Z','Y').to_euler()
wind.field.strength = 12
wind.field.noise = 0
wind.hide_render = True
effectors.objects.link(wind)
s.frame_start = start
s.frame_end = 144
samples, reports = {}, {}
for role in roles:
    original = source[role]
    s.frame_set(1)
    dense, faces = coordinates(original,polygons=True)
    n = len(dense)//2
    assert n in (1425,5265)
    surface_faces = [f for f in faces if max(f)<n]
    assert len(surface_faces) > n//2, ('Empty or incomplete original midsurface',role,len(surface_faces),n)
    seed = (dense[:n]+dense[n:])/2
    control = bpy.data.objects.new('R29 native detailed '+role,bpy.data.meshes.new('R29 midsurface '+role))
    s.collection.objects.link(control)
    control.data.from_pydata(seed.tolist(),[],surface_faces)
    control.hide_render = True
    anchor_frames = np.arange(1,144.001,.5)
    anchors = []
    for f in anchor_frames:
        s.frame_set(int(f),subframe=float(f%1))
        co, check = coordinates(original,polygons=True)
        assert check == faces
        anchors.append((co[:n]+co[n:])/2)
    keys(control,anchor_frames,anchors,'original cloth anchors '+role)
    columns = 29 if role=='shoulder mantle' else 41
    seam = seed[:columns]
    distance = np.full(n,np.inf)
    for first,second in zip(seam,seam[1:]):
        axis = second-first
        along = np.clip(((seed-first)@axis)/np.dot(axis,axis),0,1)
        distance = np.minimum(distance,np.linalg.norm(seed-first-along[:,None]*axis,axis=1))
    weights = np.maximum(0,1-distance/.032)
    fixed = distance < .001
    weights[fixed] = 1
    # A weak shaping spring is distinct from the sewn edge and is disclosed.
    weights = np.maximum(weights,.10 if role=='shoulder mantle' else .04)
    assert 20 <= fixed.sum() < n//3
    pin = control.vertex_groups.new(name='R29 sewn neckline, weak free-panel shaping')
    for i,w in enumerate(weights):
        pin.add([i],float(w),'REPLACE')
    cloth = control.modifiers.new('R29 native detailed cloth','CLOTH')
    cs = cloth.settings
    cs.quality = a.quality
    cs.mass = a.mass_scale*((.30*377/n) if role=='shoulder mantle' else (.35*1353/n))
    cs.vertex_group_mass = pin.name
    cs.pin_stiffness = 3
    cs.goal_friction = 20
    cs.air_damping = 8
    cs.tension_stiffness = cs.compression_stiffness = 30
    cs.shear_stiffness = 12
    cs.bending_stiffness = .15
    cs.tension_damping = cs.compression_damping = cs.shear_damping = 8
    cs.bending_damping = 2
    cs.use_dynamic_mesh = False
    cs.effector_weights.collection = effectors
    cs.effector_weights.wind = .06
    cs.effector_weights.turbulence = 0
    cc = cloth.collision_settings
    cc.collection = collision
    cc.use_collision = cc.use_self_collision = True
    cc.collision_quality = 16
    cc.distance_min = .006
    cc.self_distance_min = .0015
    cc.friction = cc.self_friction = .05
    # Do not exclude entire broad shoulder rows from object collision.
    cc.vertex_group_object_collisions = ''
    cloth.point_cache.frame_start = start
    cloth.point_cache.frame_end = 144
    cloth.point_cache.use_disk_cache = True
    cloth.point_cache.name = 'r29_'+role.replace(' ','_')
    for proxy in collision.objects:
        for modifier in proxy.modifiers:
            if modifier.type=='COLLISION':
                modifier.show_viewport=True
    s.frame_set(start)
    bpy.context.preferences.filepaths.save_version = 0
    s['r12_bank'] = json.dumps(bank)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'native_setup.blend'),compress=True)
    if a.prepare_cape and role=='back cape':
        prepared=dict(source_sha256=SHA,setup_sha256=sha(a.out/'native_setup.blend'),
                      mantle_samples_sha256=sha(a.out/'native_samples.npz'),garments=reports,colliders=colliders,
                      state='PREPARED; detailed mantle baked, detailed cape anchors only')
        (a.out/'prepare.json').write_text(json.dumps(prepared,indent=2))
        print('CAPE_PREPARED',json.dumps(prepared),flush=True)
        raise SystemExit(0)
    def progress(scene,*unused):
        if scene.frame_current%12==0:
            print('BAKE',role,scene.frame_current,flush=True)
    bpy.app.handlers.frame_change_post.append(progress)
    begin = time.monotonic()
    bpy.context.view_layer.objects.active = control
    with bpy.context.temp_override(object=control,active_object=control,point_cache=cloth.point_cache):
        bpy.ops.ptcache.bake(bake=True)
    bpy.app.handlers.frame_change_post.remove(progress)
    assert cloth.point_cache.is_baked
    raw = []
    for f in range(1,145):
        s.frame_set(f)
        co, check = coordinates(control,polygons=True)
        assert check == surface_faces
        raw.append(co)
    raw = np.array(raw)
    assert np.isfinite(raw).all() and np.abs(raw).max()<10
    # Reconstruct the existing paired display shell at its original thickness.
    # No cage displacement or fitted contact correction is added to native data.
    display = []
    for f,co in enumerate(raw,1):
        normals = np.zeros_like(co)
        triangles = np.array([t for f in surface_faces for t in
                              [(f[0],f[i],f[i+1]) for i in range(1,len(f)-1)]])
        tri = co[triangles]
        normal = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        for corner in range(3):
            np.add.at(normals,triangles[:,corner],normal)
        normals /= np.maximum(np.linalg.norm(normals,axis=1),1e-12)[:,None]
        thickness = np.linalg.norm(dense[:n]-dense[n:],axis=1)/2
        shell = normals*thickness[:,None]
        display.append(np.r_[co+shell,co-shell])
    display = np.array(display)
    garment = old[role].copy()
    garment.data = old[role].data.copy()
    s.collection.objects.link(garment)
    garment.name = 'R29 frozen native '+role
    garment.parent = None
    garment.matrix_world = Matrix.Identity(4)
    garment.animation_data_clear()
    garment.shape_key_clear()
    for m in list(garment.modifiers):
        garment.modifiers.remove(m)
    garment.data.vertices.foreach_set('co',display[0].astype(np.float32).ravel())
    keys(garment,np.arange(1,145),display,'frozen native '+role)
    garment.hide_render = False
    old[role].hide_render = True
    bank['copies']['Hospitaller R11 | '+role] = garment.name
    cloth.show_viewport = cloth.show_render = False
    if role=='shoulder mantle':
        collision.objects.link(garment)
        m = garment.modifiers.new('R29 cape against actual frozen mantle','COLLISION')
        garment.collision.thickness_outer = .003
        garment.collision.thickness_inner = .003
        garment.collision.cloth_friction = .05
        garment.collision.use_culling = False
    base = np.array(anchors)[::2]
    assert base.shape==raw.shape
    reports[role] = dict(native_vertices=n,display_vertices=2*n,polygons=len(surface_faces),
        fixed_neckline_vertices=int(fixed.sum()),weak_panel_weight=float(weights.min()),
        mass_per_vertex=cs.mass,total_solver_mass=cs.mass*n,quality=cs.quality,
        collision_quality=cc.collision_quality,pin_stiffness=cs.pin_stiffness,goal_damping=cs.goal_friction,
        maximum_native_departure_m=float(np.linalg.norm(raw-base,axis=2).max()),
        collar_error_max_m=float(np.linalg.norm(raw[:,fixed]-base[:,fixed],axis=2).max()),
        bake_seconds=time.monotonic()-begin,point_cache_baked=True,
        native_finite=True,shell_half_thickness_max_m=float(thickness.max()))
    samples[role+'::raw'] = raw.astype(np.float32)
    samples[role+'::anchors'] = base.astype(np.float32)
    samples[role+'::display'] = display.astype(np.float32)
    samples[role+'::fixed'] = fixed
    samples[role+'::weights'] = weights
    np.savez_compressed(a.out/'native_samples.npz',frames=np.arange(1,145),**samples)
    print('GARMENT',role,json.dumps(reports[role]),flush=True)
for o in s.objects:
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport = m.show_render = False
s['r12_bank'] = json.dumps(bank)
s['r29_cloth'] = json.dumps(dict(method='Native detailed midsurfaces, frozen paired shells',
                                 frames=[1,144],physics_frozen=True,headwind=[0,1,0]))
s.frame_start = 1
s.frame_end = 144
s.frame_set(1)
candidate = a.out/'crusader_mount_cloth_r29.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
receipt = dict(state='PROPOSED',source_sha256=SHA,candidate=candidate.name,candidate_sha256=sha(candidate),
               samples_sha256=sha(a.out/'native_samples.npz'),garments=reports,colliders=colliders,
               frames=[1,144],fps=24,preroll_frames=a.preroll,wind=dict(direction=[0,1,0],strength=12,response=.06,noise=0),
               limitations=['Weak panel shaping goals; not a calibrated physical fabric',
                            'Original coarse total solver mass retained across detailed mesh, not real garment weight',
                            'Midsurface native physics plus original-thickness reconstructed display shell',
                            'Half-frame moving colliders, not continuous surface certification',
                            'Reopened full contacts and visual review pending; no dismount or install'])
(a.out/'build.json').write_text(json.dumps(receipt,indent=2))
print('FROZEN',json.dumps(receipt),flush=True)
