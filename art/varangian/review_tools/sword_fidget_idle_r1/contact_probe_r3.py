import bpy,json,hashlib
from pathlib import Path
from mathutils import Matrix,Quaternion
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_fidget_idle_r1';H=Path(__file__).resolve().parent
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();return v,t
S=O/'failures/waist_turn_r2/candidate.blend';bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc=bpy.context.scene;sc.frame_set(35);bpy.context.view_layer.update();saved={b.name:b.matrix_basis.copy() for b in rig.pose.bones};inv=json.loads((O/'inventory.json').read_text());cape=bpy.data.objects['Walk R2 cloak | Shoulder wrap'];torso=bpy.data.objects['Varangian_Armour_Torso'];cv,ct=surf(cape);cb=BVHTree.FromPolygons(cv,ct,all_triangles=True);base=Quaternion(inv['pose']['upperarm_l']['q']);peak=rig.pose.bones['upperarm_l'].rotation_quaternion.copy();rows=[]
for ratio in [0,.25,.5,.75,1]:
 for n,m in saved.items():rig.pose.bones[n].matrix_basis=m
 rig.pose.bones['upperarm_l'].rotation_quaternion=base.slerp(peak,ratio);bpy.context.view_layer.update();pairs=cb.overlap(BVHTree.FromPolygons(*surf(torso),all_triangles=True));rows.append({'left_upperarm_fraction':ratio,'cloak_torso_triangle_pairs':len(pairs)})
(H/'CONTACT_AMPLITUDE_PROBE.json').write_text(json.dumps({'source_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'frame':35,'rows':rows,'boundary':'Actual frozen R2 cloak and evaluated torso, controlled left upperarm interpolation. No saved scene mutation; only a peak diagnostic, full new loop check still required.'},indent=2),encoding='utf-8');print('FIDGET_AMPLITUDE_PROBE',rows,flush=True)
