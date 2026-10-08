"""Source-to-final equipped arm observations after failed shield settling."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r3'
m=json.loads((O/'manifest.json').read_text());d=json.loads((O/'body_physics.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/m['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[]
for f in [0,12,24,45,60,75,90,132]:
    sc.frame_set(f);bpy.context.view_layer.update();row={'frame':f}
    for side in 'lr':
        a,b,c=[rig.pose.bones[n+'_'+side] for n in ['upperarm','lowerarm','hand']];up=b.head-a.head;low=c.head-b.head
        row[side]={'elbow_unsigned_flex_deg':math.degrees(up.angle(low)),'shoulder':list(a.head),'elbow':list(b.head),'wrist':list(c.head),'upperarm_direction':list(up.normalized()),'forearm_direction':list(low.normalized())}
    rows.append(row)
record={'joints':d['joints'],'rows':rows,'source':'Current equipped saved native R3 trial, raw proxies in body_physics.json; numeric observations do not certify anatomy.'}
(O/'joint_audit.json').write_text(json.dumps(record,indent=2));print(json.dumps(rows[-1]),flush=True)
