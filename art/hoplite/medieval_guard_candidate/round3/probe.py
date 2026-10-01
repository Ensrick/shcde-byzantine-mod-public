"""Diagnose the entire rejected armor and actual left hand, including the bind."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'round2')]
from build import b1,rs,PART
ctx=b1.Ctx(); obj=bpy.data.objects[PART]
cs=np.array([v.value for v in obj.data.attributes['guard_source_component'].data])
obj.data.calc_loop_triangles();tc=np.array([cs[t.vertices[0]] for t in obj.data.loop_triangles])
report={'components':{},'bones':{},'objects':{},'samples':[]}
for c in sorted(set(cs)):
 ids=np.where(cs==c)[0]; p=np.array([list(obj.data.vertices[i].co) for i in ids])
 if c in {107,108,109,110,111,112,113,127,128,129,130,131,132,146,163,443}:
  report['components'][str(c)]={'vertices':len(ids),'bounds':[p.min(0).tolist(),p.max(0).tolist()]}
for name in ('lowerarm_l','hand_l','index_01_l','middle_01_l','ring_01_l','pinky_01_l','spine_01','spine_02','spine_03'):
 bone=ctx.rig.data.bones.get(name)
 if bone: report['bones'][name]={'head':list(bone.head_local),'tail':list(bone.tail_local),'matrix':list(map(list,bone.matrix_local))}
for name in (PART,'Male_Peasant_Body','Male_Peasant_Arms','Byzantine_Quilted_Cuirass','Hoplite_Guard_Undershirt'):
 o=bpy.data.objects.get(name)
 if not o:continue
 names={g.index:g.name for g in o.vertex_groups};groups={}
 for v in o.data.vertices:
  for g in v.groups:groups[names[g.group]]=groups.get(names[g.group],0)+g.weight
 report['objects'][name]={'matrix':list(map(list,o.matrix_world)),'modifiers':[(m.name,m.type) for m in o.modifiers],'weights':groups}
saved=b1.capture(ctx.rig)
for source,action,phases in [('b6_rest_relaxed/D3/rest.json','Hoplite_B6_Rest_Relaxed_D3_Phases',[20]),('run_candidate/round2/run.json','Hoplite_Run_Phases',range(16))]:
 poses,_,_=rs.load_block({'blocks':{'clip':{'source':source,'action':action}}},'clip')
 for phase in phases:
  b1.apply_pose(ctx,poses[phase]);co,tris=b1.gk.world_mesh(obj)
  other,ot=b1.gk.world_mesh(bpy.data.objects['Male_Peasant_Arms'])
  pairs=BVHTree.FromPolygons(co.tolist(),tris.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(other.tolist(),ot.tolist(),all_triangles=True))
  touched=sorted({a for a,b in pairs});counts={}
  for a in touched:
   c=int(tc[a]);counts[c]=counts.get(c,0)+1
  lo=ctx.rig.pose.bones['lowerarm_l'];ha=ctx.rig.pose.bones['hand_l']
  report['samples'].append({'action':action,'phase':phase,'armor_arm_pairs':len(pairs),'components':counts,'left_hand_channel':list(ha.rotation_quaternion),'forearm_hand_bone_axis_deg':math.degrees((lo.tail-lo.head).angle(ha.tail-ha.head))})
b1.apply_pose(ctx,saved)
arms=bpy.data.objects['Male_Peasant_Arms'];ng={g.index:g.name for g in arms.vertex_groups}
report['left_hand_vertices']=[{'id':v.index,'co':list(v.co),'weights':{ng[g.group]:g.weight for g in v.groups}} for v in arms.data.vertices if sum(g.weight for g in v.groups if ng[g.group]=='hand_l')>.5]
(HERE/'probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## Whole armor/arms maxima',max(r['armor_arm_pairs'] for r in report['samples']))
print('## Left hand vertices',len(report['left_hand_vertices']))
print('## Wrist axis range',min(r['forearm_hand_bone_axis_deg'] for r in report['samples']),max(r['forearm_hand_bone_axis_deg'] for r in report['samples']))
