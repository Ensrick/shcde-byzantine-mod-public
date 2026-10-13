"""R37 uniform-area same-surface physical sampling with normalized drag; old trials retained.

Whole garment remains actual native cloth; no projected/filtered replay.
Cap preserves latest complete recorded cycle rather than throwing away samples."""
import bpy, json, sys, hashlib, math, time
from pathlib import Path
import numpy as np
from mathutils import Vector

OWN=Path(__file__).resolve().parent; REPO=OWN.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks'),str(OWN/'uniform_input_v1')]
import gear_kit as gk, compare_preservation as cp
import contact_gate_uniform as cg
sys.path.insert(0,str(REPO/'art/lord/varangian_base/elbow_fit_r32/audit_preservation'))
import modifier_metadata_v3 as mm

def triangle_sha(value):
    t=np.asarray(value,dtype=np.int64);i=np.argmin(t,axis=1)
    t=t[np.arange(len(t))[:,None],(i[:,None]+np.arange(3))%3]
    t=t[np.lexsort((t[:,2],t[:,1],t[:,0]))]
    return hashlib.sha256(np.ascontiguousarray(t).tobytes()).hexdigest()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for dependency,expected_sha in json.loads((OWN/'UNIFORM_NATIVE_DEPENDENCIES.json').read_text()).items():
    assert sha(dependency)==expected_sha,('Native dependency changed',dependency)
source=Path(bpy.data.filepath)
SOURCE_SHA='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
assert sha(source)==SOURCE_SHA
input_root=Path(sys.argv[-2]);out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
fit=json.loads((input_root/'fit.json').read_text());inv=json.loads((input_root/'inventory.json').read_text())
assert sha(input_root/'input.npz')==fit['input_sha256'] and fit['source_sha256']==SOURCE_SHA
gate=json.loads((input_root/'exact_gate.json').read_text())
assert gate['status']=='PASS', 'Input intersection gate must pass before native solve'
assert gate['input_sha256']==fit['input_sha256'] and gate['source_sha256']==SOURCE_SHA
assert inv['source_sha256']==SOURCE_SHA and inv['frame']==240
assert gate['inventory_sha256']==sha(input_root/'inventory.json')
a=np.load(input_root/'input.npz');positions=a['positions'];faces=a['faces'];pins=a['pins'];uvs=a['uv']
assert positions.shape==(3256,3) and pins.tolist()==[0,1,17,18,19,20,35,36]
assert gate['positions_sha256']==cg.array_sha(positions)
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
old=bpy.data.objects['Lord_R25_Native_Cape_Replay'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
visible=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get())
names=[v['name'] for v in inv['surfaces']]

def actor_hash():
    h=hashlib.sha256()
    for n in visible:
        v,t=gk.world_mesh(bpy.data.objects[n]);h.update(n.encode());h.update(v.tobytes());h.update(t.tobytes())
    for ob in sorted((o for o in bpy.data.objects if o.type=='ARMATURE'),key=lambda o:o.name):
        h.update(ob.name.encode());h.update(np.asarray(ob.matrix_world).tobytes())
        for b in ob.pose.bones:h.update(b.name.encode());h.update(np.asarray(b.matrix).tobytes())
    return h.hexdigest()

expected=[];transforms=[];first_surfaces={n:gk.world_mesh(bpy.data.objects[n])[0] for n in visible}
for f in range(121):
    s.frame_set(240+f);bpy.context.view_layer.update();expected.append(actor_hash())
    transforms.append((rig.matrix_world@rig.pose.bones['spine_03'].matrix).copy())
actor_seam=max((float(np.linalg.norm(gk.world_mesh(bpy.data.objects[n])[0]-first_surfaces[n],axis=1).max())
                for n in visible if len(first_surfaces[n])),default=0.)
assert actor_seam<.00001, ('Original carry has a significant seam',actor_seam)
(out/'source_actor_phases.json').write_text(json.dumps({'frames':list(range(240,361)),
    'hashes':expected,'visible':visible,'source_sha256':SOURCE_SHA,'maximum_surface_cycle_seam_m':actor_seam},indent=2))
print('## R37 source full carry captured',flush=True)
for ob in list(bpy.data.objects):
    if not ob.animation_data or not ob.animation_data.action:continue
    original=ob.animation_data.action;slot=ob.animation_data.action_slot;dup=original.copy()
    dup.name='R37 temporary periodic '+ob.name
    for ofc,fc in zip(cp.action_curves(original),cp.action_curves(dup)):
        values=[ofc.evaluate(240+f) for f in range(121)]
        for m in list(fc.modifiers):fc.modifiers.remove(m)
        fc.keyframe_points.clear();fc.keyframe_points.add(121)
        fc.keyframe_points.foreach_set('co',np.column_stack([np.arange(121),values]).ravel())
        for k in fc.keyframe_points:k.interpolation='LINEAR'
        fc.modifiers.new('CYCLES');fc.update()
    ob.animation_data.action=dup
    if slot:ob.animation_data.action_slot=next(q for q in dup.slots if q.identifier==slot.identifier)
for f in range(121):
    s.frame_set(f);bpy.context.view_layer.update()
    assert actor_hash()==expected[f],('Temporary integer actor clock differs',f)
print('## R37 temporary native clock matches121 source poses',flush=True)
s.frame_set(0);bpy.context.view_layer.update()
mesh=bpy.data.meshes.new('R37 new fitted mantle');mesh.from_pydata(positions.tolist(),[],faces.tolist());mesh.update()
mesh.materials.append(old.data.materials[0]);uv=mesh.uv_layers.new(name=old.data.uv_layers.active.name)
for d,q in zip(uv.data,uvs):d.uv=q
for p in mesh.polygons:p.use_smooth=True
cape=bpy.data.objects.new('Lord_R37_Native_Cloth_Solver',mesh);s.collection.objects.link(cape)
pin=cape.vertex_groups.new(name='R37 clasp patches and short nape only');pin.add(pins.tolist(),1,'REPLACE')
cape.shape_key_add(name='Fitted Basis');rest=cape.shape_key_add(name='Consistent shaped fabric rest')
T0=transforms[0];bound=[T0.inverted()@Vector(positions[i]) for i in pins]
targets=np.asarray([[T@p for p in bound] for T in transforms])
assert np.linalg.norm(targets[0]-targets[-1],axis=1).max()<1e-6
for f in range(120):
    key=cape.shape_key_add(name=f'R37 sewn phase{f}')
    for i,q in zip(pins,targets[f]):key.data[int(i)].co=q
    values={0:0.,120:0.,f:1.}
    if f:values[f-1]=0.
    if f<119:values[f+1]=0.
    if f==0:values[120]=1.;values[119]=0.;values[1]=0.
    for frame,value in sorted(values.items()):key.value=value;key.keyframe_insert('value',frame=frame)
for fc in cp.action_curves(cape.data.shape_keys.animation_data.action):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
    fc.modifiers.new('CYCLES')
np.savez_compressed(out/'pin_binding.npz',positions=positions,pins=pins,targets=targets,
                    bound=np.asarray(bound),transforms=np.asarray(transforms))
binding=cg.audit_binding(positions,pins,np.asarray(bound),np.asarray(transforms),targets,np.arange(121))
(out/'binding_audit.json').write_text(json.dumps(binding,indent=2))
coll=bpy.data.collections.new('R37 actual equipped animated collision');s.collection.children.link(coll)
for n in names:
    src=bpy.data.objects[n];ob=src.copy();ob.name='R37 collider '+n;coll.objects.link(ob)
    ob.hide_render=True;ob.hide_viewport=False;ob.hide_set(False);ob.display_type='WIRE'
    for m in list(ob.modifiers):
        if m.type=='COLLISION':ob.modifiers.remove(m)
    ob.modifiers.new('R37 actual equipped collision','COLLISION')
    ob.collision.thickness_outer=.003;ob.collision.thickness_inner=.001
    ob.collision.cloth_friction=.025;ob.collision.use_culling=False
fixed=cape.modifiers.new('R37 fixed native fabric diagonals','TRIANGULATE');fixed.quad_method='FIXED';fixed.ngon_method='CLIP'
fixed.keep_custom_normals=False
cloth=cape.modifiers.new('R37 native sparse-pinned cloth','CLOTH');c=cloth.collision_settings;cs=cloth.settings
cs.quality=16;cs.mass=2.6825/3256;cs.air_damping=1554/3256
cs.tension_stiffness=cs.compression_stiffness=cs.shear_stiffness=22
cs.bending_stiffness=.006;cs.tension_damping=cs.compression_damping=cs.shear_damping=3;cs.bending_damping=.1
cs.vertex_group_mass=pin.name;cs.pin_stiffness=1;cs.rest_shape_key=rest;cs.use_dynamic_mesh=False
for prop in cs.effector_weights.bl_rna.properties:
    if prop.type=='FLOAT' and not prop.is_readonly:
        setattr(cs.effector_weights,prop.identifier,1 if prop.identifier in ('all','gravity') else 0)
fields=bpy.data.collections.new('R37 isolated steady headwind');s.collection.children.link(fields)
bpy.ops.object.effector_add(type='WIND',location=(0,-2,1),rotation=(math.radians(-90),0,0));wind=bpy.context.object
wind.name='R37 headwind no noise'
for collection in list(wind.users_collection):collection.objects.unlink(wind)
fields.objects.link(wind);wind.field.shape='PLANE';wind.field.strength=2;wind.field.noise=0;wind.field.flow=0
cs.effector_weights.collection=fields;cs.effector_weights.wind=1
c.collection=coll;c.use_collision=True;c.collision_quality=10;c.distance_min=.004
c.use_self_collision=True;c.self_distance_min=.002;c.self_friction=1
cloth.point_cache.frame_start=0;cloth.point_cache.frame_end=960
s.gravity=(0,0,-9.81);s.frame_start=0;s.frame_end=960;s.render.fps=60
setup={'source_sha256':SOURCE_SHA,'input_sha256':sha(input_root/'input.npz'),
       'physical_grid':[88,37],'physical_upper_intervals':18,
       'physical_refinement':'Bilinear fitted rest only; no recorded output projection',
       'input_gate_sha256':sha(input_root/'exact_gate.json'),'pins':pins.tolist(),
       'rest':'Exact fitted input, shaped3D metric; no mean-row flattening','quality':16,
       'mass_per_vertex_kg':2.6825/3256,'aggregate_vertex_mass_kg':2.6825,
       'mass_limit':'Native vertex-mass tuning, not a measured wool density; full motion review required',
       'wind':{'strength':2,'noise':0,'flow':0,'direction':[0,1,0]},'colliders':names,
       'recipe_sha256':sha(__file__),'phase_mapping':'native f -> source240+(f modulo120)',
       'native_subframe_limit':'temporary actor clocks are linear integer samples; original actor reopened for candidate',
       'collision_profile':{'cloth_gap':.004,'body_outer':.003,'body_inner':.001,'quality':10,'friction':.025,'culling':False},
       'triangulate_modifier':mm.rna(fixed,'R37/Triangulate'),
       'maximum_native_steps':961,'triangulation':'FIXED corner0-to2 beforecloth andbeforeSolidify; no adaptive diagonal flip',
       'physical_lower_intervals':69,
       'physical_controls':{p:float(getattr(cs,p)) for p in ('mass','air_damping','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','tension_damping','compression_damping','shear_damping','bending_damping','pin_stiffness')},
       'nominal_aggregate_drag':3256*.01*float(cs.air_damping),
       'drag_reference':{'old_particles':1554,'new_particles':3256,'all_node_convention':True,'old_air':1,'nominal_old_aggregate_drag':15.54},
       'change_from_R36':'Same original1554 fitted knots and8sewn positions; upper18/lower69 sampling balances area loads. Aggregate vertex mass stays2.6825; air normalizes nominal aggregate drag to calmer1554 reference. Original internal damping, stiffness and headwind remain.',
       'tuning_limit':'Combined uniform-area physical sampling and original-reference macro-drag normalization. Not isolation of mass or calibrated wool.'}
(out/'setup.json').write_text(json.dumps(setup,indent=2))
raw=[];cycles=[];native_triangles=None;triangle_hashes=[];expected_triangle_sha=triangle_sha(a['triangles']);start=time.monotonic();selected=None;bounded_stop=None
print('## R37 dense native starts',__import__('os').getpid(),flush=True)
for f in range(961):
    s.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(cape)
    assert v.shape==positions.shape and np.isfinite(v).all()
    tsha=triangle_sha(t);assert tsha==expected_triangle_sha,('Native oriented fixed diagonals differ',f)
    triangle_hashes.append(tsha)
    if native_triangles is None:native_triangles=t.copy()
    raw.append(v.copy());step=float(np.linalg.norm(raw[-1]-raw[-2],axis=1).max()) if f else 0.
    assert step<.15,('Native cloth instability',f,step)
    pin_error=float(np.linalg.norm(v[pins]-targets[f%120],axis=1).max())
    assert pin_error<.0001,('Sewn target mismatch',f,pin_error)
    if f%30==0:
        np.savez_compressed(out/'checkpoint.npz',positions=np.asarray(raw),frame=f,triangles=native_triangles,triangle_connectivity_sha256=np.asarray(triangle_hashes),triangle_frames=np.arange(len(raw)))
        print('## R37 native',f,'step',round(step,5),'pins',pin_error,flush=True)
    if f and f%120==0:
        gap=np.linalg.norm(raw[f]-raw[f-120],axis=1)
        cycle={'start':f-120,'end':f,'maximum_seam_m':float(gap.max()),'rms_seam_m':float(np.sqrt(np.mean(gap**2)))}
        cycles.append(cycle);(out/'cycles.json').write_text(json.dumps(cycles,indent=2))
        print('## R37 real cycle',json.dumps(cycle),flush=True)
        if f>=360 and gap.max()<.012 and cycle['rms_seam_m']<.004:
            selected=(f-120,f);break
    if time.monotonic()-start>=1200:
        bounded_stop={'reason':'20min bounded solve cap','last_frame':f,'elapsed_s':time.monotonic()-start}
        (out/'bounded_stop.json').write_text(json.dumps(bounded_stop,indent=2))
        assert f>=120,'No complete actual cycle before bound'
        selected=((f//120-1)*120,(f//120)*120)
        break
if selected is None:
    selected=(len(raw)-121,len(raw)-1)
np.savez_compressed(out/'native_samples.npz',positions=np.asarray(raw),review_positions=np.asarray(raw[selected[0]:selected[1]+1]),
                    faces=faces,pins=pins,frames=np.arange(len(raw)),triangles=native_triangles,triangle_connectivity_sha256=np.asarray(triangle_hashes),triangle_frames=np.arange(len(raw)))
# Reopen protected actor; all disposable clocks/colliders/fields disappear.
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;old=bpy.data.objects['Lord_R25_Native_Cape_Replay']
for f in range(121):
    s.frame_set(240+f);bpy.context.view_layer.update();assert actor_hash()==expected[f],('Reopened actor differs',f)
dm=bpy.data.meshes.new('R37 exact native cloth replay');dm.from_pydata(raw[selected[0]].tolist(),[],faces.tolist());dm.update()
dm.materials.append(old.data.materials[0]);uv=dm.uv_layers.new(name=old.data.uv_layers.active.name)
for d,q in zip(uv.data,uvs):d.uv=q
for p in dm.polygons:p.use_smooth=True
display=bpy.data.objects.new('Lord_R37_Native_Cape_Replay',dm);s.collection.objects.link(display)
display['native_fixed_diagonal']=True;display['team_colour_primary']=True;display['raw_native_cloth']=True;display.shape_key_add(name='Basis')
for i,v in enumerate(raw[selected[0]:selected[1]+1]):
    key=display.shape_key_add(name=f'Native phase{i}');key.data.foreach_set('co',v.ravel())
    for f,val in ((239+i,0.),(240+i,1.),(241+i,0.)):key.value=val;key.keyframe_insert('value',frame=f)
for fc in cp.action_curves(display.data.shape_keys.animation_data.action):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
fixed=display.modifiers.new('R37 fixed native fabric diagonals','TRIANGULATE');fixed.quad_method='FIXED';fixed.ngon_method='CLIP';fixed.keep_custom_normals=False
solid=display.modifiers.new('R37 two millimetre wool','SOLIDIFY');solid.thickness=.002;solid.offset=0
s.frame_set(240);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
candidate=out/'Lord_R37_Cloaked_Walk.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report={'status':'NATIVE COMPLETE; SAVED/CONTACT/VISUAL REVIEW PENDING','source':str(source),'source_sha256':SOURCE_SHA,
        'candidate':str(candidate),'candidate_sha256':sha(candidate),'native_samples_sha256':sha(out/'native_samples.npz'),
        'input_sha256':sha(input_root/'input.npz'),'setup_sha256':sha(out/'setup.json'),'native_steps':len(raw),'native_review_frames':list(selected),
        'review_frames':[240,360],'fps':60,'replay_object':display.name,'cycles':cycles,
        'bounded_stop':bounded_stop,'review_wrap_gap_m':float(np.linalg.norm(raw[selected[0]]-raw[selected[1]],axis=1).max()),
        'synthetic_closure':False,'fixed_native_triangles_sha256':expected_triangle_sha,
        'fixed_triangulation':'TRIANGULATE FIXED beforeCLOTH andmatchingbeforeSolidify','source_full121_phase_hashes':expected,'actor_reopened_preservation':'121 integer phases EXACT',
        'remaining':'Complete saved-file preservation, shell contacts, continuous wrap and author motion review not certified by solve'}
(out/'build.json').write_text(json.dumps(report,indent=2));print('## R37 replay saved',candidate,flush=True)
