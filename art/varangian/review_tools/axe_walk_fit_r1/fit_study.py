"""Bounded whole-arm fit against actual equipped surfaces, without saving trials."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from geometry import surface,overlap
from arm_fit import outward
x=json.loads((S/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[]
for angle in [6,10,14,18]:
    bad=[];worst=0;poses=[]
    for i in range(9):
        f=i*7.5;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();outward(rig,angle)
        targets={n:surface(bpy.data.objects[n]) for n in ['Male_Peasant_Arms','Varangian_Armour_BG','Varangian_Armour_Torso','Walk R2 cloak | Back mantle','Walk R2 cloak | Shoulder wrap','CC0_Head_Only']}
        for n in [x['shield']]+list(x['hardware_mounts']):
            g=surface(bpy.data.objects[n])
            for target,t in targets.items():
                count=overlap(g,t)
                if count and not(target=='Male_Peasant_Arms' and n in ['Left shield | hand grip','Left shield | leather grip wrap']):bad.append(dict(frame=f,part=n,target=target,pairs=count));worst=max(worst,count)
        upper=rig.pose.bones['upperarm_l'];lower=rig.pose.bones['lowerarm_l'];poses.append(dict(frame=f,elbow_z_below_shoulder=float(upper.head.z-lower.head.z),left_elbow=list(lower.head),left_wrist=list(lower.tail)))
    rows.append(dict(angle_deg=angle,failures=bad,poses=poses));print('ARM_STUDY',angle,len(bad),worst,flush=True)
record('arm_study.json',dict(candidate_a_sha256=x['candidate_sha256'],angle_limit_deg=18,rows=rows,limits='Sparse actual9-pose study; selected fit requires complete saved half-frame checks and visuals.'))
