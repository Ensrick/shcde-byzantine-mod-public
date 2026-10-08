"""Compare actual saved native motion to the approved full R7 donor."""
import bpy,hashlib,json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r4')
body=json.loads((OUT/'body_receipt.json').read_text());saved=json.loads((OUT/'saved_motion_body.json').read_text())
DONOR=ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend'
assert hashlib.sha256(DONOR.read_bytes()).hexdigest()==body['approved_donor_complete_sha256']
bpy.ops.wm.open_mainfile(filepath=str(DONOR),load_ui=False);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ac.play(rig,bpy.data.actions[body['donor_action']])
for o in bpy.data.objects:
    if o.type=='MESH':o.hide_viewport=True
excluded=set(body['protected_fingers'])|{'clavicle_l','upperarm_l','lowerarm_l','hand_l'}
rows=[];max_rot=max_location=0.;worst=None
for i in range(181):
    t=25+i/4;f=t+60;bpy.context.scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
    for n,pb in rig.pose.bones.items():
        if n in excluded:continue
        m=np.array(saved[str(float(f))][n]);q=pb.matrix_basis.to_quaternion().normalized()
        from mathutils import Matrix
        q2=Matrix(m.tolist()).to_quaternion().normalized()
        deg=math.degrees(2*math.acos(min(1,abs(q.dot(q2)))))
        loc=float(np.max(np.abs(m[:3,3]-np.array(pb.matrix_basis.translation))))
        if deg>max_rot:max_rot=deg;worst={'bone':n,'candidate_frame':f,'donor_frame':t}
        max_location=max(max_location,loc)
    rows.append({'candidate_frame':f,'donor_frame':t})
report={'body_sha256':body['body_sha256'],'approved_donor_sha256':body['approved_donor_complete_sha256'],
        'actual_native_samples':181,'copied_bones':len(rig.pose.bones)-len(excluded),'max_local_rotation_difference_deg':max_rot,
        'max_local_translation_difference_m':max_location,'worst_rotation':worst,
        'excluded':'Original Icon fingers and occupied left-arm fit; these receive separate preservation/equipped audit.',
        'scale_policy':'Restore fixed native scales; original donor .0253% numeric scale-key drift measured separately.',
        'limits':'Original source local pose fidelity, not clinical joint/impact force validation or game acceptance.'}
(OUT/'fidelity.json').write_text(json.dumps(report,indent=2));(HERE/'fidelity.json').write_text(json.dumps(report,indent=2))
print('## donor fidelity',json.dumps(report),flush=True)
assert max_rot<.1 and max_location<1e-5,'Body/right-arm native source fidelity changed'
