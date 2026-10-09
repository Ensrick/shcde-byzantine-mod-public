"""Full native frozen-cloth surfaces and root-normalized loop closure, without waivers."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());assert ACTION=='climb' and r['cloth']!='pending' and sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
cloth=[o for o in sc.objects if o.name.startswith('Fitted climbing cloak | ') and not o.hide_render];assert len(cloth)==2
names=['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield','Overnight ladder preview only']
setup=json.loads((OUT/'climb_setup.json').read_text())
pin_sets={}
for o in cloth:
 entry=next(x for x in setup['source_cloth'] if ('Shoulder wrap' in x['name'])==('Shoulder wrap' in o.name))
 assert len(entry['points'])==len(o.data.vertices)
 pin_sets[o.name]=set(entry['pins'])
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles]
 # Freezing intentionally removed the Armature and all vertex groups. Recover exact
 # authored pins from the same-hash setup, including Solidify's duplicate shell.
 pinned=set()
 if o.name in pin_sets:
  count=len(o.data.vertices);assert len(v) in (count,count*2),('Unknown frozen cloth topology',o.name,len(v),count)
  pinned={i for i in range(len(v)) if i%count in pin_sets[o.name]}
 e.to_mesh_clear();assert v and t and all(math.isfinite(x) for p in v for x in p)
 return dict(v=v,t=t,pinned=pinned,lo=[min(p[i] for p in v) for i in range(3)],hi=[max(p[i] for p in v) for i in range(3)],tree=None)
def contacts(a,b):
 if any(a['hi'][i]<b['lo'][i] or b['hi'][i]<a['lo'][i] for i in range(3)):return []
 for x in (a,b):
  if x['tree'] is None:x['tree']=BVHTree.FromPolygons(x['v'],x['t'],all_triangles=True)
 return a['tree'].overlap(b['tree'])
issues=[];ends={};roots={};minimum_z={o.name:100 for o in cloth}
for f in range(r['frames'][1]+1):
 sc.frame_set(f);surfaces={n:surface(bpy.data.objects[n]) for n in names};garments={o.name:surface(o) for o in cloth}
 if f in (0,r['frames'][1]):ends[f]={n:x['v'] for n,x in garments.items()};roots[f]=(rig.matrix_world@rig.pose.bones['root'].matrix).translation.copy()
 for n,a in garments.items():
  minimum_z[n]=min(minimum_z[n],a['lo'][2])
  if a['lo'][2]<0:issues.append(dict(frame=f,garment=n,body='floor_z0',minimum_z_m=a['lo'][2],floor_contact=True))
  for body,b in surfaces.items():
   pairs=contacts(a,b)
   if pairs:
    pinned=sum(all(i in a['pinned'] for i in a['t'][j]) for j,_ in pairs)
    issues.append(dict(frame=f,garment=n,body=body,triangle_pairs=len(pairs),fully_pinned_triangle_pairs=pinned,other_triangle_pairs=len(pairs)-pinned))
 pair=contacts(garments[cloth[0].name],garments[cloth[1].name])
 if pair:issues.append(dict(frame=f,garment=cloth[0].name,body=cloth[1].name,triangle_pairs=len(pair),layer_contact=True))
 if f%30==0:print('CLOTH_SURFACE_CHECK',f,flush=True)
end=r['frames'][1];travel=roots[end]-roots[0];seams={}
for n in ends[0]:
 assert len(ends[0][n])==len(ends[end][n]);d=[(b-a-travel).length for a,b in zip(ends[0][n],ends[end][n])]
 seams[n]=dict(maximum_position_error_m=max(d),rms_position_error_m=math.sqrt(sum(x*x for x in d)/len(d)))
record('cloth_checks.json',dict(candidate_sha256=r['candidate_sha256'],frames=r['frames'],garments=list(seams),body_surfaces=names,issues=issues,minimum_z=minimum_z,root_world_travel=list(travel),root_normalized_loop_seams=seams,loop_position_within_1cm=all(x['maximum_position_error_m']<=.01 for x in seams.values()),author_review='pending',limits='Every integer native frame, actual evaluated rendered-thickness triangles. Pinned and unpinned intersections are reported separately, not silently waived. BVH surface overlap does not detect full containment or penetration depth. Loop positions compared after root travel only; velocities and rendered appearance need full visual inspection.'))
print('CLOTH_CONTACTS_RECORDED',len(issues),flush=True)
