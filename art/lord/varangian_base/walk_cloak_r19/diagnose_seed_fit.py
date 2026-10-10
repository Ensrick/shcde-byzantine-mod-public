"""Fit only the starting free cape outside actual walking legs/back padding."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools')];import gear_kit as gk
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19');out=root/'fit_diagnostic_v1';out.mkdir(exist_ok=False);s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();ob=bpy.data.objects['Lord_R19_Walk_Pattern'];solid=next(m for m in ob.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;old,t=gk.world_mesh(ob);v=old.copy();faces=np.array([p.vertices[:] for p in ob.data.polygons]);names=['Male_Peasant_Body','Male_Peasant_Arms','Male_Peasant_Legs','Varangian_Armour_Torso','Varangian_Armour_BG','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt'];trees={}
for n in names:
 q,f=gk.world_mesh(bpy.data.objects[n]);trees[n]=BVHTree.FromPolygons(q,f,all_triangles=True)
def crossings(a):
 tree=BVHTree.FromPolygons(a,t,all_triangles=True);return {n:tree.overlap(other) for n,other in trees.items()}
before={n:len(p) for n,p in crossings(v).items() if p}
# Refit the free lower drape on rear-going rays, then check whole triangles.
for i,p in enumerate(v):
 if i//37<5:continue
 back=-1.;origin=Vector((p[0],-.6,p[2]));direction=Vector((0,1,0))
 for tree in trees.values():
  pos=origin.copy()
  for k in range(20):
   hit,normal,face,distance=tree.ray_cast(pos,direction,1.3-(pos.y-origin.y))
   if hit is None:break
   back=max(back,hit.y);pos=hit+direction*.0001
 if back>-1:v[i,1]=max(v[i,1],back+.012)
print('## R19 ray-fit maximum',float(np.linalg.norm(v-old,axis=1).max()),'vertex',int(np.linalg.norm(v-old,axis=1).argmax()),flush=True)
print('## R19 ray-fit contacts',{n:len(p) for n,p in crossings(v).items() if p},flush=True)
for n,pairs in crossings(v).items():
 if pairs:
  ids=np.unique(t[[a for a,b in pairs]].ravel());print('## R19 contact rows',n,int(ids.min()//37),int(ids.max()//37),flush=True)
np.savez_compressed(out/'diagnostic.npz',before=old,after=v,faces=faces)
raise SystemExit(0)
for iteration in range(18):
 hits=crossings(v);ids=set()
 for pairs in hits.values():
  for a,b in pairs:ids.update(int(x) for x in t[a] if int(x)//37>=5)
 if not ids:break
 move=set(ids)
 for i in ids:
  for j in [i-37,i+37,i-1,i+1]:
   if 185<=j<len(v) and abs(i%37-j%37)<=1:move.add(j)
 for i in move:v[i,1]+=.006
 assert np.linalg.norm(v-old,axis=1).max()<.22,'Starting fit too far from approved drape'
after={n:len(p) for n,p in crossings(v).items() if p};assert not after,('Walking seed still crosses body',after)
assert np.array_equal(v[:185],old[:185]),'Approved shoulder/neckline changed'
ob.data.vertices.foreach_set('co',v.ravel());ob.data.update();solid.show_viewport=True;np.savez_compressed(out/'initial.npz',positions=v,faces=faces,pins=np.arange(37))
candidate=out/'Lord_Walk_R19_FITTED_SEED.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(status='FITTED starting cape only, native action pending',source='prepared_v3',candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),before_contacts=before,after_contacts=after,maximum_cape_fit_m=float(np.linalg.norm(v-old,axis=1).max()),protected_rows=[0,4],changed_vertices=int((np.linalg.norm(v-old,axis=1)>1e-7).sum()),notes=['Free lower cape seed only, +Y rearward fit to actual body. No displayed animation projection/filter.','All original body/grip/actions/materials unchanged. Shoulder/neckline rows retained.','Hem and body clearance must be reviewed in complete native action.'])
(out/'report.json').write_text(json.dumps(report,indent=2));print('## R19 fitted seed',json.dumps(report),flush=True)
