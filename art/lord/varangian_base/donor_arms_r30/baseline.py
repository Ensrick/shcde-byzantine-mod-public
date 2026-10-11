"""Freeze exact R29 protected appearance/action and native motion before fitting."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent;out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/lord/varangian_base/skirt_restore_r29'),str(repo/'art/tools'),str(repo/'art/lord/varangian_base/arm_reset_r26'),str(repo/'art/lord/varangian_base/carry_skirt_r28')]
from model_signature import signature
from protected_skirt import snapshot
from evidence import write_evidence
from guard import source_guard
from clavicle_guard import check_clavicles
import gear_kit as gk
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);assert sha(source)=='d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d'
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
write_evidence(out/'signature.json',signature())
sk=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];original=snapshot(sk);write_evidence(out/'skirt.json',original)
lower=[i for i,p in enumerate(original['co']) if p[2]<=.80]
rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
points=[];palms=[];objects=[]
for f in range(240,361):
    s.frame_set(f);bpy.context.view_layer.update();source_guard(rig,arm,reset);check_clavicles(rig,profile)
    points.append(gk.world_mesh(sk)[0][lower].copy())
    palms.append([np.array(rig.matrix_world@rig.pose.bones['hand_'+side].matrix) for side in ['l','r']])
    objects.append(np.array(mace.matrix_world))
np.savez_compressed(out/'motion.npz',frames=np.arange(240,361),lower_ids=lower,lower_panels=np.array(points),palms=np.array(palms),mace=np.array(objects))
s.frame_set(240);bpy.context.view_layer.update()
write_evidence(out/'baseline.json',dict(source=str(source),sha256=sha(source),status='PROTECTED R29 baseline, author reports massive improvement; waist/large-sleeve corrections pending',signature_sha256=sha(out/'signature.json'),motion_sha256=sha(out/'motion.npz'),skirt_sha256=sha(out/'skirt.json'),frames=121,lower_vertices=len(lower),scope='Keep current raw skirt shape and lower movement, body/action/stature/materials/helmet/gloves/fists/mace and source arm control rig. Explicit weight-only waist regions and donor visual arm substitution are separate allowed changes.'))
print('## R30 protected baseline saved',len(lower),'lower-panel vertices,121 native frames',flush=True)
