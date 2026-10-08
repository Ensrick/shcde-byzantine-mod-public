"""Fresh-file asset/pose preservation, native playback and sampled contacts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--samples',type=Path,required=True)
p.add_argument('--receipt',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--frames',type=int,nargs='+')
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
digest = lambda value: hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
assert not a.out.exists()
receipt = json.loads(a.receipt.read_text())
assert receipt['source_sha256']==sha(a.source)
assert receipt['candidate_sha256']==sha(a.candidate)
assert receipt['samples_sha256']==sha(a.samples)
native = np.load(a.samples)


def asset(o):
    m = o.data
    keys = {}
    if m.shape_keys:
        for k in m.shape_keys.key_blocks:
            co = np.empty(len(k.data)*3,dtype=np.float32)
            k.data.foreach_get('co',co)
            keys[k.name] = hashlib.sha256(co.tobytes()).hexdigest()
    cloth_coords=m.attributes.get('R21 approved cloth coordinates')
    coordinates=None
    if cloth_coords:
        arr=np.empty(len(cloth_coords.data)*3,dtype=np.float32)
        cloth_coords.data.foreach_get('vector',arr)
        coordinates=hashlib.sha256(arr.tobytes()).hexdigest()
    return digest(dict(vertices=[list(v.co) for v in m.vertices],faces=[list(f.vertices) for f in m.polygons],
        weights=[[(g.group,g.weight) for g in v.groups] for v in m.vertices],keys=keys,
        groups=[g.name for g in o.vertex_groups],cloth_coordinates=coordinates,
        uv={u.name:[list(v.uv) for v in u.data] for u in m.uv_layers}))


def action(act):
    return digest([[f.data_path,f.array_index,[[list(k.co),k.interpolation,list(k.handle_left),list(k.handle_right)]
         for k in f.keyframe_points]] for layer in act.layers for strip in layer.strips
         for bag in strip.channelbags for f in bag.fcurves])


def rest(rig):
    return digest({b.name:dict(matrix=[list(r) for r in b.matrix_local],parent=b.parent.name if b.parent else None)
                   for b in rig.data.bones})


def show():
    for o in bpy.context.scene.objects:
        hidden=o.type=='MESH' and o.hide_render and not o.name.startswith('R29 collider | ')
        o.hide_set(hidden)
        o.hide_viewport = hidden


props = ('R21 | sheathed longsword carrier','R21 transfer | Mounted lance shaft',
         'R21 transfer | R20 | enlarged mounted cataphract_kite_no_boss')
bpy.ops.wm.open_mainfile(filepath=str(a.source))
show()
s = bpy.context.scene
rig = bpy.data.objects['Templar']
protected = dict(meshes={o.name:asset(o) for o in s.objects if o.type=='MESH'},
                 actions={act.name:action(act) for act in bpy.data.actions},rest=rest(rig))
refs = {}
for f in np.arange(1,144.001,.5):
    s.frame_set(int(f),subframe=float(f%1))
    fit.update()
    refs[f] = dict(bones={b.name:np.array(b.matrix_basis) for b in rig.pose.bones},
                   props={name:np.array(bpy.data.objects[name].matrix_world) for name in props})
assert np.abs(refs[1]['props'][props[1]]-refs[144]['props'][props[1]]).max()>.01
assert np.abs(refs[1]['props'][props[2]]-refs[144]['props'][props[2]]).max()>.01
bpy.ops.wm.open_mainfile(filepath=str(a.candidate))
show()
s = bpy.context.scene
rig = bpy.data.objects['Templar']
mesh_errors = [name for name,value in protected['meshes'].items() if asset(bpy.data.objects[name])!=value]
action_errors = [name for name,value in protected['actions'].items() if action(bpy.data.actions[name])!=value]
rest_equal = rest(rig)==protected['rest']
enabled = [(o.name,m.name) for o in s.objects for m in o.modifiers
           if m.type in ('CLOTH','COLLISION') and (m.show_render or m.show_viewport)]
max_pose = max_prop = 0.
for f,expected in refs.items():
    s.frame_set(int(f),subframe=float(f%1))
    fit.update()
    max_pose = max(max_pose,max(float(np.abs(np.array(rig.pose.bones[name].matrix_basis)-mat).max())
                                 for name,mat in expected['bones'].items()))
    max_prop = max(max_prop,max(float(np.abs(np.array(bpy.data.objects[name].matrix_world)-mat).max())
                                 for name,mat in expected['props'].items()))
bank = json.loads(s['r12_bank'])
garments = {role:bpy.data.objects[bank['copies']['Hospitaller R11 | '+role]]
            for role in ('shoulder mantle','back cape')}
playback = collar = 0.
continuity = {}
for role,o in garments.items():
    previous=bpy.data.objects['R24 chest-carried '+role]
    assert [m.name for m in o.data.materials]==[m.name for m in previous.data.materials]
    assert len(o.data.vertices)==len(previous.data.vertices)
    assert [[list(v.uv) for v in u.data] for u in o.data.uv_layers]==[[list(v.uv) for v in u.data] for u in previous.data.uv_layers]
    assert o.data.attributes.get('R21 approved cloth coordinates') is not None
    assert [list(v.vector) for v in o.data.attributes['R21 approved cloth coordinates'].data]==[
        list(v.vector) for v in previous.data.attributes['R21 approved cloth coordinates'].data]
    raw = native[role+'::raw']
    anchors = native[role+'::anchors']
    fixed = native[role+'::fixed']
    assert len(raw)==144 and len(fixed)>0 and fixed.any()
    collar = max(collar,float(np.linalg.norm(raw[:,fixed]-anchors[:,fixed],axis=2).max()))
    steps = np.linalg.norm(np.diff(raw,axis=0),axis=2)
    acceleration = np.linalg.norm(np.diff(raw,n=2,axis=0),axis=2)
    continuity[role] = dict(maximum_step_m=float(steps.max()),maximum_second_difference_m=float(acceleration.max()),
                            relative_to_anchor_max_m=float(np.linalg.norm(raw-anchors,axis=2).max()),
                            final12_rms_speed_m_s=float(np.sqrt(np.mean(steps[-12:]**2))*24))
    for f in (1,48,69,83,95,103,106,111,144,69,1):
        s.frame_set(f)
        co,_ = fit.evaluated(o)
        playback = max(playback,float(np.linalg.norm(np.array(co)-native[role+'::display'][f-1],axis=1).max()))
frames = a.frames or sorted(set(list(range(1,145,3))+list(range(94,112))+[144]))
targets = [o for o in s.objects if o.type=='MESH' and not o.hide_render and o not in garments.values()]
rows = []
collider_error = 0.
for f in frames:
    s.frame_set(f)
    surfaces = {o.name:fit.evaluated(o) for o in targets}
    for entry in receipt['colliders']:
        if f not in (1,48,69,95,111,144):
            continue
        co,_ = fit.evaluated(bpy.data.objects[entry['proxy']])
        original = surfaces[entry['source']][0]
        collider_error = max(collider_error,float(np.linalg.norm(np.array(co)-original,axis=1).max()))
    current = {r:fit.evaluated(o) for r,o in garments.items()}
    for role,(points,faces) in current.items():
        hits = {}
        for name,(other,triangles) in surfaces.items():
            count = len(fit.crossings(points,faces,other,triangles))
            if count:
                hits[name] = count
        other_role = 'back cape' if role=='shoulder mantle' else 'shoulder mantle'
        other,triangles = current[other_role]
        count = len(fit.crossings(points,faces,other,triangles))
        if count:
            hits[other_role] = count
        rows.append(dict(frame=f,garment=role,contacts=hits))
    print('CONTACT',f,[(r['garment'],sum(r['contacts'].values())) for r in rows[-2:]],flush=True)
report = dict(state='PROPOSED',source_sha256=sha(a.source),candidate_sha256=sha(a.candidate),
    mesh_count=len(protected['meshes']),action_count=len(protected['actions']),bone_count=len(rig.data.bones),
    mesh_errors=mesh_errors,action_errors=action_errors,rest_equal=rest_equal,enabled_physics=enabled,
    half_frame_pose_samples=len(refs),maximum_pose_basis_difference=max_pose,maximum_prop_matrix_difference=max_prop,
    native_display_playback_max_m=playback,collar_error_max_m=collar,actual_collider_max_error_m=collider_error,
    native_continuity=continuity,contact_frames=frames,contacts=rows,
    contact_frames_with_crossings=len(set(r['frame'] for r in rows if r['contacts'])),
    limitations=['Actual triangle surface crossings, including unclassified intended overlaps; no containment certificate',
                 'Sampled phases and half-frame proxy correspondence do not certify continuous substeps',
                 'Continuity measurements are not author approval or physically calibrated material properties'])
a.out.write_text(json.dumps(report,indent=2))
assert not mesh_errors and not action_errors and rest_equal
assert max_pose<1e-5 and max_prop<1e-5
assert not enabled and playback<1e-5 and collider_error<1e-5
assert collar<.001, ('Collar attachment drift',collar)
print('AUDIT',json.dumps({k:v for k,v in report.items() if k!='contacts'}),flush=True)
