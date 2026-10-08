import bpy,json,hashlib
from pathlib import Path
ROOT=Path(__file__).absolute().parents[3]
OUT=Path('D:/CodexArtifacts/shcde-byzantine-mod/varangian/sword_disease_r1');OUT.mkdir(exist_ok=True)
donor=Path('D:/CodexArtifacts/shcde-byzantine-mod/varangian/danish_forward_death_r4/Varangian_Danish_Forward_Death_R4.blend')
source=ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.scene.frame_set(25);bpy.context.view_layer.update()
names=list(r.data.bones.keys());rest={n:[list(v) for v in r.data.bones[n].matrix_local] for n in names};parents={n:r.data.bones[n].parent.name if r.data.bones[n].parent else None for n in names}
bpy.ops.wm.open_mainfile(filepath=str(donor),load_ui=False);r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
changes=[]
for n in names:
    b=r.data.bones[n];delta=max(abs(v-rest[n][i][j]) for i,row in enumerate(b.matrix_local) for j,v in enumerate(row));p=b.parent.name if b.parent else None
    if delta>1e-5 or p!=parents[n]:changes.append(dict(bone=n,rest_delta=delta,parent=p,original_parent=parents[n]))
rows=[]
for k in range(325):
    t=k/2;f=int(t);bpy.context.scene.frame_set(f,subframe=t-f);bpy.context.view_layer.update();e=r.evaluated_get(bpy.context.evaluated_depsgraph_get());rows.append(dict(frame=t,matrices={n:[list(v) for v in e.pose.bones[n].matrix] for n in names}))
rec=dict(source=str(source),source_sha256=sha(source),donor=str(donor),donor_sha256=sha(donor),changes=changes,original_bones=names,donor_bones=len(r.data.bones),rows=rows)
(OUT/'donor_motion.json').write_text(json.dumps(rec));print('DEATH_CONTEXT',json.dumps({k:v for k,v in rec.items() if k!='rows'}),flush=True)
