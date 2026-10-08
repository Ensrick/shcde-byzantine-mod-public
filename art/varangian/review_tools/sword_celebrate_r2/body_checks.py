"""Saved native loop/limb/sole observations; no inferred anatomy certificate."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
r=json.loads((OUT/'manifest.json').read_text());p=OUT/r['candidate'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
for o in sc.objects:
 if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
sc.frame_set(25);bpy.context.view_layer.update();guard={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
lengths={b.name:(b.tail-b.head).length for b in rig.pose.bones}
mesh=bpy.data.objects['Varangian_Armour_BG'];dg=bpy.context.evaluated_depsgraph_get()
def vertices():
 e=mesh.evaluated_get(dg);m=e.to_mesh();v=[e.matrix_world@p.co for p in m.vertices];e.to_mesh_clear();return v
v0=vertices();assert len(v0)==len(mesh.data.vertices)>0
sole={}
for side in ('l','r'):
 g={g.index for g in mesh.vertex_groups if g.name in ('foot_'+side,'ball_'+side)}
 indices=[v.index for v in mesh.data.vertices if sum(w.weight for w in v.groups if w.group in g)>.5]
 assert indices
 bottom=min(v0[i].z for i in indices);sole[side]=[i for i in indices if v0[i].z<bottom+.005];assert sole[side]
rows=[];previous=None
for i in range(4*(r['body_active_frames'][1]-25)+1):
 t=25+i*.25;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
 q={b.name:b.matrix.to_quaternion() for b in rig.pose.bones}
 step=max((min(q[n].rotation_difference(previous[n]).angle,2*math.pi-q[n].rotation_difference(previous[n]).angle) for n in q),default=0) if previous else 0;previous=q
 s,e,w=[rig.pose.bones[n].head for n in ('upperarm_r','lowerarm_r','hand_r')]
 row={'frame':t,'elbow_flex_deg':math.degrees((e-s).angle(w-e)),'largest_quarter_frame_bone_rotation_deg':math.degrees(step),'limb_length_error_m':max(abs((b.tail-b.head).length-lengths[b.name]) for b in rig.pose.bones)}
 if i%4==0:
  v=vertices();row['sole_vertical_change_m']={side:max(abs(v[j].z-v0[j].z) for j in indices) for side,indices in sole.items()}
 rows.append(row)
loop=max(abs(x-y) for n,m in guard.items() for a,b in zip(m,rig.pose.bones[n].matrix_basis) for x,y in zip(a,b))
rec={'candidate_sha256':r['candidate_sha256'],'sample_count':len(rows),'actual_boot_mesh':mesh.name,'actual_boot_vertex_count':len(v0),'nonempty_sole_samples':{s:len(x) for s,x in sole.items()},'loop_basis_error':loop,'rows':rows,'limitations':['Sampled native limb/sole observations and loop closure only; no clinical joint limits or continuous contacts.']}
(OUT/'body_checks.json').write_text(json.dumps(rec,indent=2));print('BODY_CHECKS',loop,max(x['limb_length_error_m'] for x in rows),max(x['largest_quarter_frame_bone_rotation_deg'] for x in rows),flush=True)
assert loop<1e-5 and max(x['limb_length_error_m'] for x in rows)<1e-4
