"""Narrow only the mounted skirt and transport a fixed grip with axial carry roll."""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Quaternion, Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'))
sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import fit
import gear
import selection

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)=='56ef9481ecdd5f55b1413b47630d474d96647e8266c9e2e0c8de7283872ff9f6'
settings=json.loads((here/'settings.json').read_text())
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
fit.update()
bank=json.loads(scene['r12_bank']);rig=bpy.data.objects['Templar']
old=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
before_points,faces,ids=fit.body_regions(old)
before_basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
fore=rig.pose.bones['mixamorig:RightForeArm']
hand=rig.pose.bones['mixamorig:RightHand']
anchors=[fit.position(rig,b).copy() for b in (fore,hand)]
axis=(anchors[1]-anchors[0]).normalized()
fit.set_rotation(rig,fore,Quaternion(axis,math.radians(settings['forearm_axial_roll_degrees']))@fit.world(rig,fore).to_quaternion())
assert max((fit.position(rig,b)-p).length for b,p in zip((fore,hand),anchors))<1e-5
changed=[b.name for b in rig.pose.bones if b.matrix_basis!=before_basis[b.name]]
assert changed==[fore.name],changed

body=gear.copy_object(old,'R15 | close seated tabard and mail')
p,faces,ids=fit.body_regions(body)
targets=[v.copy() for v in p]
source_rows=[(1.00,.54,.39,-.10),(1.16,.54,.39,-.10),(1.32,.47,.37,-.10),
             (1.50,.23,.20,-.04),(1.54,.20,.16,-.04)]


def row(rows,z):
    if z<=rows[0][0]:
        return rows[0][1:]
    if z>=rows[-1][0]:
        return rows[-1][1:]
    for a,b in zip(rows,rows[1:]):
        if a[0]<=z<=b[0]:
            t=(z-a[0])/(b[0]-a[0])
            return [a[j]+t*(b[j]-a[j]) for j in range(1,4)]
    raise AssertionError('Unresolved garment row')


for region,old_layer,new_layer in (('mail_skirt',0,settings['mail_layer_m']),('outer_skirt',.025,settings['outer_layer_m'])):
    for i in ids[region]:
        point=p[i]
        if point.z>=1.48:
            continue
        rx,ry,cy=row(source_rows,point.z)
        theta=math.atan2((point.y-cy)/(ry+old_layer),point.x/(rx+old_layer))
        nx,ny,ncy=row(settings['profile_rows_z_rx_ry_cy'],point.z)
        transition=max(0,min(1,(1.48-point.z)/.08))
        power=2+2*transition
        layer=new_layer+(old_layer-new_layer)*(1-transition)
        c,s=math.cos(theta),math.sin(theta)
        targets[i]=Vector(((nx+layer)*math.copysign(abs(c)**(2/power),c),
                           ncy+(ny+layer)*math.copysign(abs(s)**(2/power),s),point.z))
cloth=ids['outer_skirt']|ids['mail_skirt']
mail_before=[v.copy() for v in targets]
mail_correction=fit.clear_surface(targets,faces['mail_skirt'],targets,faces['legs'],
                                 Vector((0,-1,0)),step=.001,iterations=6)
mail_correction['maximum_local_move_m']=max((a-b).length for a,b in zip(targets,mail_before))
assert mail_correction['maximum_local_move_m']<.007
assert mail_correction['after']==0,mail_correction
for i in cloth:
    if (targets[i]-p[i]).length>1e-6:
        body.data.vertices[i].co=fit.skin_matrix(body,rig,body.data.vertices[i]).inverted()@targets[i]
body.data.update();fit.update()
after_points,_,_=fit.body_regions(body)
assert max((a-b).length for a,b in zip(after_points,targets))<1e-5
assert all(body.data.vertices[i].co==old.data.vertices[i].co for i in range(len(body.data.vertices)) if i not in cloth)
for slots in bank['patterns'].values():
    slots[body.name]=slots.pop(old.name)
bank['copies']['Hospitaller R11 | rider body']=body.name
scene['r12_bank']=json.dumps(bank)
hidden=json.loads(scene['r14_hidden_checkpoints']);hidden.append(old.name)
scene['r14_hidden_checkpoints']=json.dumps(hidden)
old.hide_render=True
selection.select(scene,'hospitaller','white_on_team','heater','gold',True)
candidate=out/'crusader_seated_skirt_r15.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
receipt=dict(state='PROPOSED',source_sha256=sha(source),candidate_sha256=sha(candidate),
             settings_sha256=sha(here/'settings.json'),changed_pose_bones=changed,
             mail_local_contact_correction=mail_correction,
             forearm_axial_roll_degrees=settings['forearm_axial_roll_degrees'],
             elbow_wrist_anchor_errors_m=[(fit.position(rig,b)-p).length for b,p in zip((fore,hand),anchors)],
             skirt_vertices=len(cloth),maximum_skirt_move_m=max((p[i]-after_points[i]).length for i in cloth),
             untouched_non_skirt_vertices=len(body.data.vertices)-len(cloth),
             source_body=old.name,new_body=body.name)
(out/'build_receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt),flush=True)
