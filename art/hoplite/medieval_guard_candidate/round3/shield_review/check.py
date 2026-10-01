"""Read-only shield/armor check on the exact R3 equipped poses."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from build import sha,b1,b2,rs,PART,beard_variant
m=json.loads((HERE.parent/'manifest.json').read_text())
assert sha(bpy.data.filepath)==m['candidate_sha256']
ctx=b1.Ctx();saved=b1.capture(ctx.rig);protected=beard_variant.protected_digest(list(bpy.data.objects))
armor=bpy.data.objects[PART];armor.data.calc_loop_triangles()
components=[v.value for v in armor.data.attributes['guard_source_component'].data]
tri_components=[components[t.vertices[0]] for t in armor.data.loop_triangles]
parts=[bpy.data.objects[n] for n in rs.SHIELD_PARTS if n in bpy.data.objects]
assert parts and ctx.props[b2.SHIELD] in parts
report={'candidate_sha256':m['candidate_sha256'],'scope':'All run/walk phases and cyclic halfway poses; relaxed rest phase 20 with its keyed prop transform. All actual shield parts against the entire guard armor and cloth core. Triangle crossings do not certify all animation states or continuous clearance. Forearm strap contact is expected and is not armor clearance.','shield_parts':{},'samples':[]}
for p in parts:
 co,tris=b1.gk.world_mesh(p);assert len(co)>0 and len(tris)>0
 report['shield_parts'][p.name]={'vertices':len(co),'triangles':len(tris),'parent_bone':p.parent_bone}
for label in ('run','walk','rest'):
 r=m['actions'][label];poses,_,meta=rs.load_block({'blocks':{'clip':{'source':'../medieval_guard_candidate/round3/'+label+'.json','action':r['action']}}},'clip')
 mats={};rows=meta.get('objects_armature_space_4x4_row_major') or {};propsrows=meta.get('props_armature_space_4x4_row_major') or {}
 for key,obj in [('shield',ctx.props[b2.SHIELD]),('spear',ctx.props[b2.SPEAR])]:
  seq=rows.get(obj.name) or propsrows.get(key)
  if seq:mats[obj]=[Matrix([flat[j:j+4] for j in range(0,16,4)]) for flat in seq]
 hook=b2.PhaseObjects(ctx,mats) if mats else None
 keys=sorted(poses);checkkeys=[20] if label=='rest' else keys
 for phase in checkkeys:
  i=keys.index(phase)
  for fraction in ((0.,) if label=='rest' else (0.,.5)):
   pose=poses[phase] if fraction==0 else b1.interp([poses[phase],poses[keys[(i+1)%len(keys)]]],.5)
   b1.apply_pose(ctx,pose)
   if hook:hook(i)
   ac,at=b1.gk.world_mesh(armor);tree=BVHTree.FromPolygons(ac.tolist(),at.tolist(),all_triangles=True)
   shirt,st=b1.gk.world_mesh(bpy.data.objects['Hoplite_Guard_Undershirt']);shirttree=BVHTree.FromPolygons(shirt.tolist(),st.tolist(),all_triangles=True)
   row={'action':label,'phase':phase+fraction,'shield_armor':{},'shield_underlayer':{}}
   for obj in parts:
    co,tris=b1.gk.world_mesh(obj);other=BVHTree.FromPolygons(co.tolist(),tris.tolist(),all_triangles=True)
    pairs=tree.overlap(other);cs={}
    for index in {a for a,b in pairs}:c=tri_components[index];cs[c]=cs.get(c,0)+1
    row['shield_armor'][obj.name]={'triangle_pairs':len(pairs),'source_components':cs}
    row['shield_underlayer'][obj.name]=len(shirttree.overlap(other))
   report['samples'].append(row)
 if hook:hook.restore()
b1.apply_pose(ctx,saved)
assert beard_variant.protected_digest(list(bpy.data.objects))==protected
report['source_scene_not_modified']=True
(HERE/'check.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## Shield/armor check',len(report['samples']),'poses',flush=True)
for label in ('run','walk','rest'):
 rows=[r for r in report['samples'] if r['action']==label]
 print('##',label,'max shield/armor triangle pairs',max(sum(v['triangle_pairs'] for v in r['shield_armor'].values()) for r in rows),flush=True)
