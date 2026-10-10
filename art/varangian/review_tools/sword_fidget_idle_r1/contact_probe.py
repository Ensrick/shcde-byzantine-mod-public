import bpy,json,hashlib
from pathlib import Path
from mathutils import Matrix,Quaternion
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_fidget_idle_r1';H=Path(__file__).resolve().parent
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();return v,t
S=O/'candidate.blend';expected=json.loads((O/'build_receipt.json').read_text())['candidate_sha256'];assert hashlib.sha256(S.read_bytes()).hexdigest()==expected;bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc=bpy.context.scene;sc.frame_set(35);bpy.context.view_layer.update();original={b.name:b.matrix_basis.copy() for b in rig.pose.bones};inv=json.loads((O/'inventory.json').read_text());cape=bpy.data.objects['Walk R2 cloak | Shoulder wrap'];torso=bpy.data.objects['Varangian_Armour_Torso'];cv,ct=surf(cape);cb=BVHTree.FromPolygons(cv,ct,all_triangles=True);rows=[]
for name,reset in [('unchanged',[]),('left_upperarm_reset',['upperarm_l']),('left_lowerarm_reset',['lowerarm_l']),('both_left_arm_reset',['upperarm_l','lowerarm_l'])]:
 for n,m in original.items():rig.pose.bones[n].matrix_basis=m
 for n in reset:rig.pose.bones[n].matrix_basis=Matrix(inv['pose'][n]['basis'])
 bpy.context.view_layer.update();tv,tt=surf(torso);pairs=cb.overlap(BVHTree.FromPolygons(tv,tt,all_triangles=True));rows.append({'experiment':name,'pairs':len(pairs),'cloak_triangle_centroids':[list(sum((cv[j] for j in ct[i]),cv[ct[i][0]]*0)/3) for i,_ in pairs]})
(H/'CONTACT_PROBE.json').write_text(json.dumps({'candidate_sha256':expected,'frame':35,'rows':rows,'boundary':'Disposable in-memory bone diagnostic, no scene save; cape world surface held at original peak. Actual torso evaluated after controlled arm resets.'},indent=2),encoding='utf-8');print('FIDGET_CLOAK_CAUSE_PROBE',[(x['experiment'],x['pairs']) for x in rows],flush=True)
