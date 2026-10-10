"""Fit only the starting free cape outside actual walking legs/back padding."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools')];import gear_kit as gk
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19');out=root/'fit_envelope_diagnostic_v1';out.mkdir(exist_ok=False);s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();ob=bpy.data.objects['Lord_R19_Walk_Pattern'];solid=next(m for m in ob.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;old,t=gk.world_mesh(ob);v=old.copy();faces=np.array([p.vertices[:] for p in ob.data.polygons]);names=['Male_Peasant_Body','Male_Peasant_Arms','Male_Peasant_Legs','Varangian_Armour_Torso','Varangian_Armour_BG','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt'];trees={}
for n in names:
 q,f=gk.world_mesh(bpy.data.objects[n]);trees[n]=BVHTree.FromPolygons(q,f,all_triangles=True)
def crossings(a):
 tree=BVHTree.FromPolygons(a,t,all_triangles=True);return {n:tree.overlap(other) for n,other in trees.items()}
before={n:len(p) for n,p in crossings(v).items() if p}
# Conservative rear envelope across each height band prevents triangles cutting
# through legs where individual vertex rays miss narrow boot/calves.
verts=[];tris=[]
for n in names:
 q,f=gk.world_mesh(bpy.data.objects[n]);verts.append(q[f])
body=np.concatenate(verts);zlo=body[:,:,2].min(axis=1);zhi=body[:,:,2].max(axis=1)
for row in range(5,29):
 ids=np.arange(row*37,(row+1)*37);lo=v[ids,2].min()-.025;hi=v[ids,2].max()+.025;band=body[(zhi>=lo)&(zlo<=hi)]
 if len(band):
  rear=float(band[:,:,1].max())+.022
  v[ids,1]=np.maximum(v[ids,1],rear)
print('## R19 envelope maximum',float(np.linalg.norm(v-old,axis=1).max()),'vertex',int(np.linalg.norm(v-old,axis=1).argmax()),flush=True)
for n in names:
 q,f=gk.world_mesh(bpy.data.objects[n]);print('## R19 surface bounds',n,q.min(axis=0).tolist(),q.max(axis=0).tolist(),flush=True)
print('## R19 envelope contacts',{n:len(p) for n,p in crossings(v).items() if p},flush=True)
raise SystemExit(0)
for iteration in range(12):
 hits=crossings(v);ids=set()
 for pairs in hits.values():
  for a,b in pairs:ids.update(int(x) for x in t[a] if int(x)//37>=5)
 if not ids:break
 for row in sorted(set(i//37 for i in ids)):
  v[row*37:(row+1)*37,1]+=.008
 assert np.linalg.norm(v-old,axis=1).max()<.40,'Starting fit exceeds measured rear-envelope allowance'
after={n:len(p) for n,p in crossings(v).items() if p};assert not after,('Walking seed still crosses body',after)
assert np.array_equal(v[:185],old[:185]),'Approved shoulder/neckline changed'
ob.data.vertices.foreach_set('co',v.ravel());ob.data.update();solid.show_viewport=True;np.savez_compressed(out/'initial.npz',positions=v,faces=faces,pins=np.arange(37))
candidate=out/'Lord_Walk_R19_FITTED_SEED.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(status='FITTED starting cape only, native action pending',source='prepared_v3',candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),before_contacts=before,after_contacts=after,maximum_cape_fit_m=float(np.linalg.norm(v-old,axis=1).max()),protected_rows=[0,4],fit_method='Rear-going lower-drape height envelope of actual equipped walking body; prior22cm ray-fit trial rejected without saving',changed_vertices=int((np.linalg.norm(v-old,axis=1)>1e-7).sum()),notes=['Free lower cape seed only, +Y rearward fit to actual body. No displayed animation projection/filter.','All original body/grip/actions/materials unchanged. Shoulder/neckline rows retained.','Hem and body clearance must be reviewed in complete native action.'])
(out/'report.json').write_text(json.dumps(report,indent=2));print('## R19 fitted seed',json.dumps(report),flush=True)
