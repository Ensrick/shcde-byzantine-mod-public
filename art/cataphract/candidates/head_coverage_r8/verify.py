"""Fresh scene preservation, static geometry and explicit eye sightline checks."""
import sys,bpy,json,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/head_coverage_r8'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import armor,common as c,gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());spec=rec['contract']
assert c.sha(R/rec['scene'])==rec['sha256'] and c.sha(R/spec['source'])==spec['source_sha256']
for n,h in rec['protected_meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
for n,s in rec['protected_states'].items():
 wanted=dict(s)
 if n in rec['hidden']:wanted['hide_render']=True;wanted['hide_viewport']=True
 assert c.digest(c.state(bpy.data.objects[n]))==c.digest(wanted),n
for n,h in rec['protected_rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
for n,h in rec['protected_materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
blockers=['Kenchoo_Body_CC0_Gaits_PROOF','Kenchoo_Sphere','Kenchoo_Sphere.001',c.FRONT,c.HIND,
 'Cataphract_R6_Team_Saddle_Blanket','Cataphract_Varangian_Torso_R1',
 'Cataphract_Varangian_Gloved_Hands_R2','Cataphract_Varangian_Bracers_Greaves_Boots_R2',
 'Cataphract_Native_Cloth_Cloak_R1']
trees={n:gk.world_bvh(bpy.data.objects[n]) for n in blockers};new_trees={};parts={}
for n in rec['new_objects']:
 ob=bpy.data.objects[n];assert not ob.hide_render
 co,tr=gk.world_mesh(ob);used=np.unique(tr);assert len(used)>5000
 new_trees[n]=gk.world_bvh(ob)
 contacts={b:len(new_trees[n].overlap(t)) for b,t in trees.items()}
 for b,count in contacts.items():
  if n==armor.NECK and b=='Cataphract_R6_Team_Saddle_Blanket':
   pass # Compare against the actively evaluated source after reopening below.
  else:assert count==0,(n,b,count)
 selected={}
 base_used={v for p in ob.data.polygons for v in p.vertices}
 for group in ['Poll_between_ears','Cheek_protection','Eye_aperture_edges'] if n==armor.HEAD else ['Added_front_throat_coverage']:
  idx=ob.vertex_groups[group].index
  ids=[v.index for v in ob.data.vertices if v.index in base_used and any(g.group==idx and g.weight>0 for g in v.groups)]
  assert len(ids)>20,(n,group,len(ids));selected[group]=len(ids)
 # Topological connections are evaluated on the actual used base surface.
 adj={i:set() for i in base_used}
 for p in ob.data.polygons:
  for a,b in zip(p.vertices,list(p.vertices[1:])+[p.vertices[0]]):adj[a].add(b);adj[b].add(a)
 seen=set();components=0
 for i in base_used:
  if i in seen:continue
  components+=1;seen.add(i);stack=[i]
  while stack:
   for j in adj[stack.pop()]-seen:seen.add(j);stack.append(j)
 assert components==1,(n,components)
 parts[n]={'base_used_vertices':len(base_used),'evaluated_used_vertices':len(used),'evaluated_triangles':len(tr),
  'connected_surface_components':components,'selected_regions':selected,'contacts':contacts,
  'materials':[s.material.name for s in ob.material_slots]}
pair=len(new_trees[armor.HEAD].overlap(new_trees[armor.NECK]));assert pair==0,pair
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];rig=next(m.object for m in horse.modifiers if m.type=='ARMATURE')
head=rig.matrix_world@rig.pose.bones['Head'].matrix;inv=head.inverted();sightlines={}
old_neck=bpy.data.objects[armor.OLD_NECK];new_neck=bpy.data.objects[armor.NECK]
assert np.array_equal([list(v.co) for v in old_neck.data.vertices],[list(v.co) for v in new_neck.data.vertices])
original_groups=len(old_neck.vertex_groups)
assert [[(g.group,g.weight) for g in v.groups] for v in old_neck.data.vertices]==[[(g.group,g.weight) for g in v.groups if g.group<original_groups] for v in new_neck.data.vertices]
new_co,new_tr=gk.world_mesh(new_neck)
rear_new=np.array([p for p in new_co[np.unique(new_tr)] if (inv@Vector(p)).y<-.20])
assert len(rear_new)>500
for n in ['Kenchoo_Sphere','Kenchoo_Sphere.001']:
 co,tr=gk.world_mesh(bpy.data.objects[n]);centre=Vector(co[np.unique(tr)].mean(0));local=inv@centre
 sign=1 if local.x>0 else -1
 normal=(head.to_3x3()@Vector((sign,0,0))).normalized()
 y=(head.to_3x3()@Vector((0,1,0))).normalized();z=(head.to_3x3()@Vector((0,0,1))).normalized()
 targets=[centre,centre+y*.009,centre-y*.009,centre+z*.007,centre-z*.007,centre+y*.006+z*.006]
 rows=[]
 for target in targets:
  blocked=[name for name,tree in new_trees.items() if tree.ray_cast(target+normal*.4,-normal,.38)[0] is not None]
  rows.append(blocked)
 assert all(not row for row in rows),(n,rows);sightlines[n]={'rays':len(rows),'blocked':0}
protected={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name in rec['protected_meshes']}
gap,_=c.gap(gk,c.HIND)
bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']));drifts={}
# A globally viewport-disabled checkpoint skips its modifier evaluation in
# Blender 4.4. Query the actively visible source, not the hidden in-scene copy.
old_neck=bpy.data.objects[armor.OLD_NECK];assert not old_neck.hide_viewport
old_co,old_tr=gk.world_mesh(old_neck)
rear_old=np.array([p for p in old_co[np.unique(old_tr)] if (inv@Vector(p)).y<-.20]);assert len(rear_old)>500
kd=KDTree(len(rear_old))
for i,p in enumerate(rear_old):kd.insert(Vector(p),i)
kd.balance();rear_drift=max(kd.find(Vector(p))[2] for p in rear_new);assert rear_drift<1e-7,rear_drift
baseline_blanket_contacts=len(gk.world_bvh(old_neck).overlap(gk.world_bvh(bpy.data.objects['Cataphract_R6_Team_Saddle_Blanket'])))
assert parts[armor.NECK]['contacts']['Cataphract_R6_Team_Saddle_Blanket']==baseline_blanket_contacts
for n,co in protected.items():
 source=gk.world_mesh(bpy.data.objects[n])[0];assert source.shape==co.shape
 delta=float(abs(co-source).max());assert delta==0.,(n,delta);drifts[n]=delta
old_gap,_=c.gap(gk,c.HIND);assert gap==old_gap
report={'source_meshes_preserved':len(rec['protected_meshes']),'source_rigs_materials_assignments_preserved':True,
 'unchanged_visible_meshes':len(drifts),'maximum_coordinate_drift_m':max(drifts.values()),
 'approved_R7_gap_m':gap,'new_parts':parts,'head_neck_contacts':pair,'eye_sightlines':sightlines,
 'original_neck_back_surface_max_drift_m':rear_drift,'original_neck_back_samples':len(rear_new),
 'baseline_neck_blanket_contacts':baseline_blanket_contacts,'baseline_contact_method':'Reopen visible R7 source so Blender evaluates all modifiers',
 'coverage':spec['coverage'],'author_review':'pending','installed':False,
 'remaining_limits':'Single mounted rest. Original neck/blanket contacts are retained at the same count and with unchanged rear neck surface. Head/neck motion, inherited seat/rider contacts and old cloak collider update/rebake remain unvalidated.'}
assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
(OUT/'saved_checks.json').write_text(json.dumps(report,indent=2));print('## head saved checks',json.dumps(report),flush=True)
