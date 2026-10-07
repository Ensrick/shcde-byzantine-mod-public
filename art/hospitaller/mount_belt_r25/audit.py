"""Fresh-open preservation, fixed hip frame and sampled new-prop contacts."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import bpy
import numpy as np
from mathutils import Matrix, Vector

root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'mounted_posture_r14'))
import fit
# Reuse the established data digests without executing the older case's CLI.
source=ast.parse((root/'mount_support_r24/audit.py').read_text())
for node in source.body:
    if isinstance(node,ast.FunctionDef) and node.name in ('mesh_hash','action_hash'):
        exec(compile(ast.Module(body=[node],type_ignores=[]),'r24_digest','exec'))

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--build',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
build=json.loads(a.build.read_text())
carrier=build['carrier']
frames=np.arange(1,144.01,.5)

def fast():
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and o.name!=carrier:
            o.hide_viewport=True;o.hide_set(True)
    bpy.data.objects[carrier].hide_viewport=False
    bpy.data.objects[carrier].hide_set(False)
    bpy.context.view_layer.update()

def frame(f):
    bpy.context.scene.frame_set(int(f),subframe=float(f%1))

def object_data(o):
    return dict(parent=o.parent.name if o.parent else None,type=o.parent_type,bone=o.parent_bone,
        basis=[list(r) for r in o.matrix_basis],inverse=[list(r) for r in o.matrix_parent_inverse])

def contact_samples():
    for o in bpy.context.scene.objects:
        o.hide_viewport=False;o.hide_set(False)
    rig=bpy.data.objects['Templar']
    props=[bpy.data.objects[carrier],*list(bpy.data.objects[carrier].children)]
    bank=json.loads(bpy.context.scene['r12_bank'])
    targets=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render
        and o not in props]
    print('TARGETS',[o.name for o in targets],flush=True)
    rows=[]
    for f in (1,12,24,36,48,60,72,83,96,108,120,132,144):
        frame(f)
        surfaces={o.name:fit.evaluated(o) for o in targets}
        pairs={}
        for prop in props:
            pp,pf=fit.evaluated(prop)
            for name,(tp,tf) in surfaces.items():
                hits=fit.crossings(pp,pf,tp,tf)
                if hits:
                    pairs[prop.name+' / '+name]=len(hits)
        rows.append(dict(frame=f,crossings=pairs))
        print('CONTACT',f,pairs,flush=True)
    return rows

bpy.ops.wm.open_mainfile(filepath=str(a.source))
rig=bpy.data.objects['Templar']
old_mesh={o.name:mesh_hash(o) for o in bpy.data.objects if o.type=='MESH'}
old_action={act.name:action_hash(act) for act in bpy.data.actions}
old_images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}
old_rest={b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones}
frame(1)
old_objects={o.name:object_data(o) for o in bpy.data.objects if o.name!=carrier}
old_contacts=contact_samples()
fast()
old=[]
for f in frames:
    frame(f)
    old.append({b.name:np.array(b.matrix) for b in rig.pose.bones})

bpy.ops.wm.open_mainfile(filepath=str(a.candidate))
rig=bpy.data.objects['Templar']
frame(1)
assert all(mesh_hash(bpy.data.objects[n])==h for n,h in old_mesh.items())
assert all(action_hash(bpy.data.actions[n])==h for n,h in old_action.items())
assert all(hashlib.sha256(bytes(bpy.data.images[n].packed_file.data)).hexdigest()==h for n,h in old_images.items())
assert all([list(r) for r in b.matrix_local]==old_rest[b.name] for b in rig.data.bones)
assert all(object_data(bpy.data.objects[n])==data for n,data in old_objects.items())
live=[(o.name,m.name) for o in bpy.context.scene.objects for m in o.modifiers
    if m.type in ('CLOTH','COLLISION') and (m.show_viewport or m.show_render)]
assert not live,live
sheath=bpy.data.objects[carrier]
assert sheath.parent==rig and sheath.parent_type=='BONE' and sheath.parent_bone=='mixamorig:Hips'
fast()
target=np.array(build['target_hip_relative'])
max_pose=max_mount=0.0
min_sheath_z=10.0
for f,poses in zip(frames,old):
    frame(f)
    max_pose=max(max_pose,max(float(np.abs(np.array(b.matrix)-poses[b.name]).max()) for b in rig.pose.bones))
    hip=rig.matrix_world@rig.pose.bones['mixamorig:Hips'].matrix
    max_mount=max(max_mount,float(np.abs(np.array(hip.inverted()@sheath.matrix_world)-target).max()))
    min_sheath_z=min(min_sheath_z,min((sheath.matrix_world@v.co).z for v in sheath.data.vertices))
assert max_pose<2e-6,max_pose
assert max_mount<2e-6,max_mount
contacts=contact_samples()
new_only=[]
for oldrow,row in zip(old_contacts,contacts):
    for key,count in row['crossings'].items():
        previous=oldrow['crossings'].get(key,0)
        if count>previous:
            new_only.append(dict(frame=row['frame'],pair=key,before=previous,after=count))
report=dict(state='PROPOSED',source_sha256=sha(a.source),candidate_sha256=sha(a.candidate),
    preserved=dict(meshes=len(old_mesh),actions=len(old_action),packed_images=len(old_images),
        rest_bones=len(old_rest),other_object_basis_and_parent_records=len(old_objects)),
    half_frame_samples=len(frames),all_pose_max_matrix_error=max_pose,
    target_relative_carrier_max_matrix_error=max_mount,
    standing_angle_max_matrix_error=float(np.abs(np.array(build['target_hip_relative'])[:3,:3]
        -np.array(build['standing_hip_relative'])[:3,:3]).max()),live_simulation_modifiers=live,
    sheath_geometry_min_z_m=min_sheath_z,
    baseline_contacts=old_contacts,candidate_contacts=contacts,increased_sampled_contacts=new_only,
    limitations=['Triangle crossings at thirteen phases only, not continuous or containment clearance',
        'Inherited garment contacts not broadly re-audited; unchanged geometry/actions',
        'No dismount, game timing, sprite export or installation'])
a.out.write_text(json.dumps(report,indent=2))
print('AUDIT',json.dumps({k:v for k,v in report.items() if 'contacts' not in k}),flush=True)
