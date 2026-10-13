"""New flat-pattern native cloth; exact accepted actor is reopened for replay.

Inputs and dependencies are frozen before dispatch. No output projection,
filtering, synthetic closure or body/arm edit is performed by this recipe.
"""
from pathlib import Path
import sys, json, hashlib, time, math
import bpy
import numpy as np
from mathutils import Vector

OWN=Path(__file__).resolve().parent; REPO=OWN.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks'),str(REPO/'art/lord/varangian_base/donor_arms_r30'),str(REPO/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk, compare_preservation as cp
from stable_signature import signature, differences

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def triangle_sha(t):
    t=np.asarray(t,dtype=np.int64); i=np.argmin(t,axis=1)
    t=t[np.arange(len(t))[:,None],(i[:,None]+np.arange(3))%3]
    t=t[np.lexsort((t[:,2],t[:,1],t[:,0]))]
    return hashlib.sha256(np.ascontiguousarray(t).tobytes()).hexdigest()

def main():
    freeze_path=Path(sys.argv[-1]); freeze=json.loads(freeze_path.read_text())
    source=Path(bpy.data.filepath)
    assert sha(source)==freeze['source_sha256']
    for p,h in freeze['dependencies'].items(): assert sha(p)==h,('Dependency drift',p)
    input_path=Path(freeze['input']); assert sha(input_path)==freeze['input_sha256']
    gate_path=Path(freeze['input_gate']); assert sha(gate_path)==freeze['input_gate_sha256']
    gate=json.loads(gate_path.read_text())
    assert gate['status']=='PASS' and gate['total_crossing_pairs']==0 and len(gate['targets'])==34
    assert gate['source_sha256']==freeze['source_sha256'] and gate['input_sha256']==freeze['input_sha256'], 'Input gate/source binding mismatch'
    out=Path(freeze['out']); out.mkdir(parents=True,exist_ok=False)
    with np.load(input_path,allow_pickle=False) as a: data={k:a[k].copy() for k in a.files}
    positions=data['positions']; rest_flat=data['rest_flat']; faces=data['faces']; triangles=data['triangles']; pins=data['pins']; uvcoords=data['uv']
    n=len(positions)
    assert positions.shape==rest_flat.shape==(n,3) and np.isfinite(positions).all() and np.isfinite(rest_flat).all()
    assert len(pins)==8 and len(set(pins.tolist()))==8
    assert triangles.shape[1]==3 and np.array_equal(np.unique(faces),np.arange(n))
    assert len(uvcoords)==sum(len(f) for f in faces) and np.isfinite(uvcoords).all()
    assert np.max(np.abs(rest_flat[:,2]-rest_flat[0,2]))<1e-9, 'New material rest must be genuinely planar'
    warmup=freeze['warmup']; final=freeze['final_step']; assert warmup%120==0 and final%120==0 and final-warmup>=240
    s=bpy.context.scene; s.frame_set(240); bpy.context.view_layer.update()
    original_signature=signature()
    actor_names=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get())
    rig_names=sorted(o.name for o in bpy.data.objects if o.type=='ARMATURE')
    def actor_hash():
        h=hashlib.sha256()
        for name in actor_names:
            v,t=gk.world_mesh(bpy.data.objects[name]); h.update(name.encode()); h.update(v.tobytes()); h.update(t.tobytes())
        for rig_name in rig_names:
            ob=bpy.data.objects[rig_name]
            h.update(ob.name.encode()); h.update(np.asarray(ob.matrix_world).tobytes())
            for b in ob.pose.bones: h.update(b.name.encode()); h.update(np.asarray(b.matrix).tobytes())
        return h.hexdigest()
    loop_start={name:gk.world_mesh(bpy.data.objects[name])[0] for name in actor_names}
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; expected=[]; transforms=[]
    for f in range(121):
        s.frame_set(240+f); bpy.context.view_layer.update(); expected.append(actor_hash())
        transforms.append(np.asarray(rig.matrix_world@rig.pose.bones['spine_03'].matrix))
    transforms=np.asarray(transforms)
    assert np.array_equal(transforms,data['transforms']), 'Anatomical binding authority changed'
    actor_loop=max(float(np.linalg.norm(gk.world_mesh(bpy.data.objects[name])[0]-loop_start[name],axis=1).max()) for name in actor_names if len(loop_start[name]))
    assert actor_loop<1e-5, ('Protected visible actor loop differs',actor_loop)
    print('R38 original visible actor seam',actor_loop,'existing limit',1e-5,flush=True)
    targets=data['targets']; bound=data['bound']
    computed=np.einsum('fij,pj->fpi',transforms,np.column_stack([bound,np.ones(8)]))[:,:,:3]
    assert np.max(np.abs(computed-targets))<2e-7 and np.max(np.abs(positions[pins]-targets[0]))<2e-7
    (out/'source_actor_phases.json').write_text(json.dumps({'source_sha256':sha(source),'frames':list(range(240,361)),'visible':actor_names,'hashes':expected,'maximum_surface_cycle_seam_m':actor_loop,'limit_m':1e-5},indent=2))
    def phase(f): return 0 if f<=warmup else (f-warmup)%120
    clock=np.array([phase(f) for f in range(final+1)])
    # Explicit dense temporary clock: static warmup, then complete periodic carry.
    for ob in list(bpy.data.objects):
        if not ob.animation_data or not ob.animation_data.action: continue
        original=ob.animation_data.action; slot=ob.animation_data.action_slot; dup=original.copy(); dup.name='R38 disposable cloth clock '+ob.name
        for oldfc,fc in zip(cp.action_curves(original),cp.action_curves(dup)):
            original_values=np.array([oldfc.evaluate(240+f) for f in range(120)])
            values=original_values[clock]
            for m in list(fc.modifiers): fc.modifiers.remove(m)
            fc.keyframe_points.clear(); fc.keyframe_points.add(final+1)
            fc.keyframe_points.foreach_set('co',np.column_stack([np.arange(final+1),values]).ravel())
            for k in fc.keyframe_points: k.interpolation='LINEAR'
            fc.update()
        ob.animation_data.action=dup
        if slot: ob.animation_data.action_slot=next(q for q in dup.slots if q.identifier==slot.identifier)
    for f in range(warmup,warmup+121):
        s.frame_set(f); bpy.context.view_layer.update(); assert actor_hash()==expected[phase(f)],('Temporary actor differs',f)
    s.frame_set(0); bpy.context.view_layer.update()
    cloth_material=bpy.data.materials['team_colour_varangian_cloak_red']
    mesh=bpy.data.meshes.new('R38 tailored flat-pattern fabric'); mesh.from_pydata(positions.tolist(),[],faces.tolist()); mesh.update()
    mesh.materials.append(cloth_material); uv=mesh.uv_layers.new(name='UVMap')
    for d,q in zip(uv.data,uvcoords): d.uv=q
    for p in mesh.polygons: p.use_smooth=True
    cape=bpy.data.objects.new('R38 disposable native garment',mesh); s.collection.objects.link(cape)
    pin=cape.vertex_groups.new(name='R38 original clasp and nape bindings'); pin.add(pins.tolist(),1,'REPLACE')
    cape.shape_key_add(name='Loosely placed Basis'); rest=cape.shape_key_add(name='True planar textile rest'); rest.data.foreach_set('co',rest_flat.ravel())
    for i in range(120):
        # Each phase owns one key; all pins are exact, unpinned cloth is untouched.
        key=cape.shape_key_add(name=f'R38 binding phase{i}')
        for p,q in zip(pins,targets[i]): key.data[int(p)].co=q
        for frame in range(final+1):
            val=1.0 if phase(frame)==(i%120) and i<120 else 0.0
            key.value=val; key.keyframe_insert('value',frame=frame)
    for fc in cp.action_curves(cape.data.shape_keys.animation_data.action):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
    coll=bpy.data.collections.new('R38 actual equipped cloth collision'); s.collection.children.link(coll)
    for name in freeze['colliders']:
        original=bpy.data.objects[name]; assert original.type=='MESH' and not original.hide_render and not original.hide_viewport
        ob=original.copy(); ob.name='R38 collider '+name; coll.objects.link(ob); ob.hide_render=True; ob.hide_viewport=False; ob.hide_set(False)
        for m in list(ob.modifiers):
            if m.type=='COLLISION': ob.modifiers.remove(m)
        ob.modifiers.new('R38 actual source surface collision','COLLISION')
        ob.collision.thickness_outer=.003; ob.collision.thickness_inner=.001; ob.collision.cloth_friction=.025; ob.collision.use_culling=False
    fixed=cape.modifiers.new('R38 fixed fabric connectivity','TRIANGULATE'); fixed.quad_method='FIXED'; fixed.ngon_method='CLIP'; fixed.keep_custom_normals=False
    cloth=cape.modifiers.new('R38 native planar-pattern cloth','CLOTH'); cs=cloth.settings; c=cloth.collision_settings
    assert 1 < freeze['mass_scale'] <= 32
    cs.quality=16; cs.mass=freeze['mass_scale']*2.6825/n; cs.air_damping=1554/n
    cs.tension_stiffness=cs.compression_stiffness=cs.shear_stiffness=22
    cs.tension_damping=cs.compression_damping=cs.shear_damping=3
    cs.bending_stiffness=.006; cs.bending_damping=.002; cs.vertex_group_mass=pin.name; cs.pin_stiffness=1; cs.rest_shape_key=rest; cs.use_dynamic_mesh=False
    for p in cs.effector_weights.bl_rna.properties:
        if p.type=='FLOAT' and not p.is_readonly: setattr(cs.effector_weights,p.identifier,1 if p.identifier in ('all','gravity') else 0)
    fields=bpy.data.collections.new('R38 isolated steady headwind'); s.collection.children.link(fields)
    bpy.ops.object.effector_add(type='WIND',location=(0,-2,1),rotation=(math.radians(-90),0,0)); wind=bpy.context.object; wind.name='R38 steady headwind'
    for collection in list(wind.users_collection): collection.objects.unlink(wind)
    fields.objects.link(wind); wind.field.shape='PLANE'; wind.field.strength=2; wind.field.noise=0; wind.field.flow=0
    cs.effector_weights.collection=fields; cs.effector_weights.wind=1
    c.collection=coll; c.use_collision=True; c.collision_quality=10; c.distance_min=.004; c.use_self_collision=True; c.self_distance_min=.002; c.self_friction=1
    s.gravity=(0,0,-9.81); s.render.fps=60; s.frame_start=0; s.frame_end=final
    cloth.point_cache.frame_start=0; cloth.point_cache.frame_end=final
    (out/'setup.json').write_text(json.dumps({'source_sha256':sha(source),'freeze_sha256':sha(freeze_path),'input_sha256':sha(input_path),'vertices':n,'mass_scale':freeze['mass_scale'],'mass_units_note':'Solver parameter only; not a calibrated wool mass.','pins':pins.tolist(),'warmup':warmup,'final_step':final,'binding_clock':clock.tolist(),'profile':{p:float(getattr(cs,p)) for p in ['mass','air_damping','tension_stiffness','bending_stiffness','tension_damping','bending_damping']},'wind':{'strength':2,'noise':0,'flow':0},'rest':'Actual flat tailored textile pattern; new garment, not flattened R37','colliders':freeze['colliders']},indent=2))
    raw=[]; triangle_hashes=[]; expected_tri=triangle_sha(triangles); cycles=[]; selected=None; started=time.monotonic()
    for f in range(final+1):
        s.frame_set(f); bpy.context.view_layer.update(); v,t=gk.world_mesh(cape)
        assert v.shape==positions.shape and np.isfinite(v).all()
        tri=triangle_sha(t); assert tri==expected_tri,('Oriented native connectivity differs',f)
        error=float(np.linalg.norm(v[pins]-targets[phase(f)],axis=1).max()); assert error<.0001,('Binding mismatch',f,error)
        step=float(np.linalg.norm(v-raw[-1],axis=1).max()) if raw else 0
        assert step<.15,('Native instability',f,step)
        raw.append(v.copy()); triangle_hashes.append(tri)
        if f%30==0:
            np.savez_compressed(out/'checkpoint.npz',positions=np.asarray(raw),frames=np.arange(len(raw)),triangles=t,triangle_connectivity_sha256=np.asarray(triangle_hashes))
            print('R38 pattern native',f,'step',step,'pins',error,flush=True)
        if f>=warmup+120 and (f-warmup)%120==0:
            gap=np.linalg.norm(raw[f]-raw[f-120],axis=1); row={'start':f-120,'end':f,'max_m':float(gap.max()),'rms_m':float(np.sqrt(np.mean(gap**2)))}; cycles.append(row)
            (out/'cycles.json').write_text(json.dumps(cycles,indent=2)); print('R38 actual cycle',row,flush=True)
            if f>=warmup+360 and row['max_m']<.012 and row['rms_m']<.004: selected=(f-120,f); break
        assert time.monotonic()-started<900,'Bounded native solver exceeded15minutes; checkpoint retained'
    if selected is None: selected=(len(raw)-121,len(raw)-1)
    np.savez_compressed(out/'native_samples.npz',positions=np.asarray(raw),frames=np.arange(len(raw)),review_positions=np.asarray(raw[selected[0]:selected[1]+1]),faces=faces,pins=pins,triangles=triangles,triangle_connectivity_sha256=np.asarray(triangle_hashes),binding_phase=clock[:len(raw)])
    assert sha(source)==freeze['source_sha256'] and sha(input_path)==freeze['input_sha256'] and sha(gate_path)==freeze['input_gate_sha256']
    for p,h in freeze['dependencies'].items(): assert sha(p)==h,('Dependency drift after solve',p)
    bpy.ops.wm.open_mainfile(filepath=str(source)); s=bpy.context.scene
    for f in range(121): s.frame_set(240+f); bpy.context.view_layer.update(); assert actor_hash()==expected[f]
    s.frame_set(240); bpy.context.view_layer.update(); assert not any(differences(original_signature,signature()).values()), 'Original source static capture changed after reopening'
    mesh=bpy.data.meshes.new('R38 exact tailored cape replay'); mesh.from_pydata(raw[selected[0]].tolist(),[],faces.tolist()); mesh.update()
    mesh.materials.append(bpy.data.materials['team_colour_varangian_cloak_red']); uv=mesh.uv_layers.new(name='UVMap')
    for d,q in zip(uv.data,uvcoords): d.uv=q
    for p in mesh.polygons: p.use_smooth=True
    cape=bpy.data.objects.new('Lord_R38_Native_Cape_Replay',mesh); s.collection.objects.link(cape); cape['raw_native_cloth']=True; cape['team_colour_primary']=True; cape['native_fixed_diagonal']=True; cape.shape_key_add(name='Basis')
    for i,v in enumerate(raw[selected[0]:selected[1]+1]):
        key=cape.shape_key_add(name=f'Native phase{i}'); key.data.foreach_set('co',v.ravel())
        for frame,value in [(239+i,0.),(240+i,1.),(241+i,0.)]: key.value=value; key.keyframe_insert('value',frame=frame)
    for fc in cp.action_curves(cape.data.shape_keys.animation_data.action):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
    fixed=cape.modifiers.new('R38 exact fixed native connectivity','TRIANGULATE'); fixed.quad_method='FIXED'; fixed.ngon_method='CLIP'; fixed.keep_custom_normals=False
    solid=cape.modifiers.new('R38 two millimetre wool','SOLIDIFY'); solid.thickness=.002; solid.offset=0
    s.frame_set(240); bpy.context.view_layer.update(); bpy.context.preferences.filepaths.save_version=0
    assert sha(source)==freeze['source_sha256'] and sha(input_path)==freeze['input_sha256']
    candidate=out/'Lord_R38_Tailored_Cape_Walk.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    assert sha(source)==freeze['source_sha256'] and sha(input_path)==freeze['input_sha256'] and sha(gate_path)==freeze['input_gate_sha256']
    for p,h in freeze['dependencies'].items(): assert sha(p)==h,('Dependency drift after save',p)
    gap=np.linalg.norm(raw[selected[0]]-raw[selected[1]],axis=1)
    (out/'build.json').write_text(json.dumps({'status':'PROPOSED native walk; saved contacts/static/pixels/author pending','source':str(source),'source_sha256':sha(source),'candidate':str(candidate),'candidate_sha256':sha(candidate),'input_sha256':sha(input_path),'recipe_sha256':sha(__file__),'freeze_sha256':sha(freeze_path),'native_steps':len(raw),'selected':selected,'loop_max_m':float(gap.max()),'loop_rms_m':float(np.sqrt(np.mean(gap**2))),'exact_fixed_triangle_sha256':expected_tri,'native_samples_sha256':sha(out/'native_samples.npz'),'synthetic_closure':False,'actor_source_sha256':sha(out/'source_actor_phases.json')},indent=2))

main()
