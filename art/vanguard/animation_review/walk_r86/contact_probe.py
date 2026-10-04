"""Localize and calibrate the forearm contact failure; do not relax checks."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools')];import common as h,gear_kit as gk
m=json.loads((HERE/'manifest.json').read_text());rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(69);bpy.context.view_layer.update();rig.animation_data_clear();basis={n:p.matrix_basis.copy() for n,p in rig.pose.bones.items()}
def mesh(n,bone=None):
 o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@x.co for x in me.vertices];ids=set(range(len(me.vertices)))
 if bone:
  gi=o.vertex_groups[bone].index;ids={x.index for x in me.vertices if any(g.group==gi and g.weight>.7 for g in x.groups)}
 t=[list(x.vertices) for x in me.loop_triangles if all(i in ids for i in x.vertices)];e.to_mesh_clear();return v,t,BVHTree.FromPolygons(v,t,all_triangles=True)
rows=[]
for side in ('l','r'):
 for deg in (0,2,4,6):
  for n,p in rig.pose.bones.items():p.matrix_basis=basis[n]
  bpy.context.view_layer.update();p=rig.pose.bones['upperarm_'+side];p.matrix=Matrix.Translation(p.head)@(Quaternion((0,1,0),math.radians((-1 if side=='l' else 1)*deg)).to_matrix()@p.matrix.to_3x3().normalized()).to_4x4();bpy.context.view_layer.update()
  v,t,tr=mesh('Byzantine_Padded_Sleeve_'+side.upper(),'lowerarm_'+side);_,_,body=mesh('Vanguard_Fantasy_Scale_Torso_Skirt_R17');pairs=tr.overlap(body);points=[sum((v[i] for i in t[a]),Vector())/3 for a,b in pairs]
  rows.append({'side':side,'extra_upperarm_deg':deg,'contacts':len(pairs),'crossing_points':[list(p) for p in points],'forearm_joint_points':[list(rig.pose.bones[n+'_'+side].head) for n in ('upperarm','lowerarm','hand')]})
(HERE/'contact_probe.json').write_text(json.dumps(rows,indent=2)+'\n');print('## R86 contact calibration',[(r['side'],r['extra_upperarm_deg'],r['contacts']) for r in rows],flush=True)
