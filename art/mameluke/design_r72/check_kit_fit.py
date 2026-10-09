"""Actual raw/fitted native scabbard support and introduced contact diagnostics."""
from pathlib import Path
import sys,json,hashlib,math
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H.parent/'design_r67'),str(R/'art/cataphract/review/shield_collision_r71')]
import bulk_surface
from contact_geometry import crossing_pairs
S=json.loads((H/'scene_receipt.json').read_text());F=S['floor_fit'];B=json.loads((H/'scene_receipt_before_floor_fit.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
names=F['objects'];phases=sorted(set(list(range(1,194,2))+[45+i/2 for i in range(57)]+[213,233]));baseline={};rows=[];faults=[]
targets=['Male_Peasant_Arms','Male_Peasant_Body','Male_Peasant_Legs','Male_Peasant_Feet','Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2','Mameluke_Fitted_Tapered_Sash_R4','Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_BR_Riding_Quiver','Mameluke_Seljuk_Eagle_Shield_R28']
for label,rec in [('before',B),('candidate',S)]:
 assert sha(rec['scene'])==rec['sha256'];bpy.ops.wm.open_mainfile(filepath=rec['scene']);s=bpy.context.scene
 obs=[bpy.data.objects[n] for n in names];body=[bpy.data.objects[n] for n in targets if not bpy.data.objects[n].hide_render]
 for f in phases:
  s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();parts={o.name:bulk_surface.surface(o) for o in obs};surfaces={o.name:bulk_surface.surface(o) for o in body};hits={};trees={}
  for o in obs[:4]:
   a,at=parts[o.name];at=np.array(at);used=np.unique(at);lo,hi=a[used].min(0),a[used].max(0);tree=None
   for name,(v,t) in surfaces.items():
    t=np.array(t);ids=np.unique(t)
    if np.any(v[ids].max(0)<lo) or np.any(v[ids].min(0)>hi):continue
    if tree is None:tree=BVHTree.FromPolygons(a.tolist(),at.tolist(),all_triangles=True)
    if name not in trees:trees[name]=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
    count=crossing_pairs(a,at,v,t,tree.overlap(trees[name]))
    if count:hits[o.name+' vs '+name]=count
  if label=='before':baseline[f]={'parts':parts,'hits':hits};continue
  correction=F['samples'][int((f-1)*2)];pivot=Vector(correction['pivot']);degrees=correction['rotation_deg'];assert degrees<=6 and correction['lift_m']<=.030
  rot=Matrix.Rotation(math.radians(degrees),4,Vector(correction['axis'])) if degrees else Matrix.Identity(4)
  m=np.array(Matrix.Translation(pivot)@rot@Matrix.Translation(-pivot));m[2,3]+=correction['lift_m']
  if 'planned_planar_slide' in F:
   delta=np.array(F['planned_planar_slide']['samples'][int((f-1)*2)]['offset']);assert np.linalg.norm(delta)<=.060001 and abs(delta[2])<1e-9;m[:3,3]+=delta
  err=0.
  for name,(v,t) in parts.items():
   a,at=baseline[f]['parts'][name];assert t==at;expected=a@m[:3,:3].T+m[:3,3];err=max(err,float(np.abs(v-expected).max()))
  minimum=min(float(v[np.unique(t),2].min()) for v,t in parts.values());new={n:v for n,v in hits.items() if n not in baseline[f]['hits']}
  row={'frame':f,'rigid_whole_kit_error_m':err,'minimum_z_m':minimum,'introduced_body_surface_contact_categories':new,'inherited_contact_counts':{n:{'before':baseline[f]['hits'][n],'after':v} for n,v in hits.items() if n in baseline[f]['hits']}}
  rows.append(row)
  if err>5e-6 or minimum<-.002 or new:faults.append(row)
  if f%32==1:print('## actual fitted kit comparison',f,'faults',len(faults),flush=True)
(H/'kit_fit_checks.json').write_text(json.dumps({'scene_sha256':S['sha256'],'input_sha256':B['sha256'],'samples_per_scene':len(phases),'original_rigid_relative_mount_verified':True,'checks':rows,'failed_samples':faults,
 'limitations':'Full-action odd phases plus every half phase45..73 and corpse holds; measured whole-kit rigidity/floor and newly introduced crossing categories versus selected native body/kit surfaces. Existing original wearable intersections reported, not certified as natural or continuous clearance. Scabbard strap original anchoring not a new collision exemption.','installed':False},indent=2))
assert not faults,faults[:3]
print('## actual kit floor/rigidity/new-contact coverage',len(rows),flush=True)
