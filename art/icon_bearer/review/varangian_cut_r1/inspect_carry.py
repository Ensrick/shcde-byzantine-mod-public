import bpy,json,sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'art/tools'))
import anim_cookbook as ac
report={}
for label,path,frames in [('icon',Path('D:/CodexArtReviews/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend'),[61,117,124,136,190,193,196,199,202,205]),('r2',Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r2/icon_bearer_varangian_cut_r2_INPUT.blend'),[85,101.5,105.75,107.25,119.25,119.5,119.625,119.75,119.875,120,121.75,130])]:
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type=='CLOTH':m.show_viewport=False
    if label=='icon':ac.play(rig,bpy.data.actions['IB_R82_Restrained_Forearm_Roll'])
    rows=[]
    for f in frames:
        bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
        rows.append({'f':f,'bones':{n:{'mode':rig.pose.bones[n].rotation_mode,'basis_q':list(rig.pose.bones[n].matrix_basis.to_quaternion()),'world_q':list(rig.pose.bones[n].matrix.to_quaternion()),'head':list(rig.pose.bones[n].head)} for n in ('spine_03','clavicle_l','upperarm_l','lowerarm_l','hand_l')},'pole_low':min((bpy.data.objects['IB_Icon_Standard'].matrix_world @ v.co).z for v in bpy.data.objects['IB_Icon_Standard'].data.vertices)})
    report[label]={'rig_world':[list(r) for r in rig.matrix_world],'rows':rows}
Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r2/carry_diagnosis.json').write_text(json.dumps(report,indent=2))
print('## carry inspected',[(n,[(r['f'],round(r['pole_low'],4),r['bones']['lowerarm_l']['basis_q']) for r in p['rows']]) for n,p in report.items()],flush=True)
