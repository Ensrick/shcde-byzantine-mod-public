"""Actual visible right forearm surfaces versus torso/helmet after release."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));sys.path.insert(0,str(REPO/'art/tools'))
import common as h,gear_kit as gk
m=json.loads((HERE/'manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']])
def full(n):
 v,t=gk.world_mesh(bpy.data.objects[n]);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def forearm(n,group_name='lowerarm_r'):
 obj=bpy.data.objects[n]
 if obj.hide_render:return None,0
 group=obj.vertex_groups.get(group_name)
 if group is None:return None,0
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles()
 verts=[ev.matrix_world@v.co for v in mesh.vertices]
 selected={v.index for v in mesh.vertices if any(g.group==group.index and g.weight>.7 for g in v.groups)}
 tris=[tuple(t.vertices) for t in mesh.loop_triangles if all(i in selected for i in t.vertices)]
 tr=BVHTree.FromPolygons(verts,tris,all_triangles=True) if tris else None
 ev.to_mesh_clear();return tr,len(tris)
rows=[];coverage={};hand_coverage={}
for f in [1+t*.5 for t in range(33)]+[58.5+t*.5 for t in range(78)]:
 bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 targets={n:full(n) for n in ('Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Vanguard_Kite_Shield','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C')};hits={}
 for n in ('Male_Peasant_Arms','Byzantine_Padded_Sleeve_R','Vanguard_Leather_Scale_Arms_R24_R'):
  tr,count=forearm(n);coverage[n]=count
  if tr is not None:
   contacts={k:len(tr.overlap(v)) for k,v in targets.items()};contacts={k:c for k,c in contacts.items() if c}
   if contacts:hits[n]=contacts
 for n in m['geometry']:
  obj=bpy.data.objects[n]
  if obj.hide_render or obj.vertex_groups.get('hand_r') is None:continue
  tr,count=forearm(n,'hand_r')
  if count:
   hand_coverage[n]=count
   contacts={k:len(tr.overlap(v)) for k,v in targets.items()};contacts={k:c for k,c in contacts.items() if c}
   if contacts:hits[n+'/right_hand']=contacts
 rows.append({'frame':f,'surface_hits':hits})
assert sum(coverage.values())>0,('Empty forearm selection',coverage)
assert sum(hand_coverage.values())>0,('Empty visible hand selection',hand_coverage)
r={'sha256':m['sha256'],'coverage_forearm_triangles':coverage,'coverage_hand_triangles':hand_coverage,'samples':len(rows),'rows':rows,'scope':'Visible evaluated triangles weighted >70% to lowerarm_r or hand_r versus torso, helmet, shield and spare javelins. Excludes upper-arm attachments and intentional left-hand grip. Surface crossings, not a containment or clinical joint test.'}
(HERE/'arm_contact_checks.json').write_text(json.dumps(r,indent=2)+'\n')
assert all(not r['surface_hits'] for r in rows),('Actual forearm surface contacts',[(r['frame'],r['surface_hits']) for r in rows if r['surface_hits']])
print('## R81 visible forearm surfaces clear',coverage,flush=True)
