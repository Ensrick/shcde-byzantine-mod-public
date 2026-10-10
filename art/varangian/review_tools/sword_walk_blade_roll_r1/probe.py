import bpy,json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];OUT=ROOT/'art/varangian/review/sword_walk_blade_roll_r1';OUT.mkdir(exist_ok=False)
source=ROOT/'art/varangian/review/onehand_walk_r2/Varangian_OneHand_Walk_R2_sword.blend'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='300906a0923ebd5f13c51bfb8727ef399c69c87ede2657a16c107fbbc08c96b3'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);bpy.context.scene.frame_set(15);bpy.context.view_layer.update()
w=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];coords=[v.co for v in w.data.vertices]
report={'origin_world':list(w.matrix_world.translation),'matrix_world':[list(x) for x in w.matrix_world],'local_min':[min(v[i] for v in coords) for i in range(3)],'local_max':[max(v[i] for v in coords) for i in range(3)],'modifiers':[(m.name,m.type) for m in w.modifiers],'hand_r_head':list(rig.matrix_world@rig.pose.bones['hand_r'].head),'hand_r_tail':list(rig.matrix_world@rig.pose.bones['hand_r'].tail),'mesh_vertex_count':len(coords),'materials':[m.name for m in w.data.materials]}
(OUT/'probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('WEAPON_PROBE',json.dumps(report),flush=True)
