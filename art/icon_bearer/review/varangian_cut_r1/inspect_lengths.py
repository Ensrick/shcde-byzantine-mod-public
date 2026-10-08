import bpy,json,sys,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'art/tools'))
import anim_cookbook as ac
paths=[('donor_body',ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7_body.blend',25,70),
       ('donor_approved',ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend',25,70),
       ('icon_source',Path('D:/CodexArtReviews/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend'),61,205),
       ('candidate_r1',Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r1/icon_bearer_varangian_cut_r1_INPUT.blend'),85,130)]
report={}
for label,path,start,end in paths:
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type=='CLOTH':m.show_viewport=False
    if label=='icon_source':ac.play(rig,bpy.data.actions['IB_R82_Restrained_Forearm_Roll'])
    reference={};worst={'m':0};scales={'error':0}
    for i in range((end-start)*4+1):
        f=start+i/4;bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
        for n in ('upperarm_l','lowerarm_l','upperarm_r','lowerarm_r','thigh_r','thigh_l','calf_r','calf_l'):
            p=rig.pose.bones[n];v=(p.tail-p.head).length
            if n not in reference:reference[n]=v
            if abs(v-reference[n])>worst['m']:worst={'m':abs(v-reference[n]),'bone':n,'frame':f,'scale':list(p.scale),'quat_norm':p.rotation_quaternion.magnitude,'basis_scale':list(p.matrix_basis.to_scale())}
            error=max(abs(x-1) for x in p.scale)
            if error>scales['error']:scales={'error':error,'bone':n,'frame':f,'scale':list(p.scale)}
    report[label]={'worst_length_drift':worst,'worst_native_scale':scales};print('## lengths',label,json.dumps(report[label]),flush=True)
Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r1/length_diagnosis.json').write_text(json.dumps(report,indent=2))
