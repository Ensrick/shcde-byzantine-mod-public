"""Local source-input repair on actual intersected walking surfaces, not displayed frames."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19');out=root/'fitted_seed_smoothed_v1';out.mkdir(exist_ok=False);s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();ob=bpy.data.objects['Lord_R19_Walk_Pattern'];solid=next(m for m in ob.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;old,t=gk.world_mesh(ob);v=old.copy();faces=np.array([p.vertices[:] for p in ob.data.polygons]);names=['Male_Peasant_Body','Male_Peasant_Arms','Male_Peasant_Legs','Varangian_Armour_Torso','Varangian_Armour_BG','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt'];surfaces={}
for n in names:
 q,f=gk.world_mesh(bpy.data.objects[n]);tri=q[f];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-12);surfaces[n]=(BVHTree.FromPolygons(q,f,all_triangles=True),tri,norm)
history=[]
for iteration in range(100):
 tree=BVHTree.FromPolygons(v,t,all_triangles=True);contact={n:tree.overlap(st[0]) for n,st in surfaces.items()};counts={n:len(p) for n,p in contact.items() if p};history.append(counts)
 if not counts:break
 pushes={}
 for n,pairs in contact.items():
  _,tri,norm=surfaces[n]
  for a,b in pairs:
   for i in t[a]:
    if i<37:continue
    N=v[i].copy();N[0]-=.005;N[1]-=.035;N[2]=0;N/=max(np.linalg.norm(N),1e-12)
    pushes[int(i)]=N*.006
 if not pushes:break
 for i,delta in pushes.items():v[i]+=delta
 maximum=float(np.linalg.norm(v-old,axis=1).max())
 if iteration%10==0:print('## R19 local seed repair',iteration,counts,maximum,flush=True)
 if maximum>.4:break
# Smooth the outward INPUT allowance without pulling already-cleared vertices
# back into the boot. Original pin positions remain unchanged.
depth=np.linalg.norm(v-old,axis=1).reshape(29,37)
for iteration in range(12):
 next_depth=depth.copy()
 for row in range(1,29):
  for col in range(37):
   values=[depth[row-1,col]]
   if row<28:values.append(depth[row+1,col])
   if col>0:values.append(depth[row,col-1])
   if col<36:values.append(depth[row,col+1])
   next_depth[row,col]=max(depth[row,col],max(values)*.8)
 depth=next_depth
radial=old.copy();radial[:,0]-=.005;radial[:,1]-=.035;radial[:,2]=0;radial/=np.maximum(np.linalg.norm(radial,axis=1)[:,None],1e-12)
v=old+depth.ravel()[:,None]*radial
for iteration in range(25):
 tree=BVHTree.FromPolygons(v,t,all_triangles=True);push=set()
 for n,st in surfaces.items():
  for a,b in tree.overlap(st[0]):push.update(int(i) for i in t[a] if i>=37)
 if not push:break
 for i in push:v[i]+=radial[i]*.003
 assert np.linalg.norm(v-old,axis=1).max()<.4

tree=BVHTree.FromPolygons(v,t,all_triangles=True);after={n:len(tree.overlap(st[0])) for n,st in surfaces.items()};after={n:c for n,c in after.items() if c};np.savez_compressed(out/'diagnostic.npz',before=old,after=v,faces=faces);maximum=float(np.linalg.norm(v-old,axis=1).max());report=dict(status='DIAGNOSTIC starting cape local clearance',history=history,after_contacts=after,maximum_cape_fit_m=maximum,protected_rows=[0,0],changed_vertices=int((np.linalg.norm(v-old,axis=1)>1e-7).sum()),method='Actual crossing-triangle free vertices moved outward in body XY frame, preserving neck pins; starting-input-only correction, no projections of simulated display samples.')
(out/'report.json').write_text(json.dumps(report,indent=2));assert not after and maximum<=.4,('Seed clearance incomplete',after,maximum);assert np.array_equal(v[:37],old[:37])
ob.data.vertices.foreach_set('co',v.ravel());ob.data.update();solid.show_viewport=True;np.savez_compressed(out/'initial.npz',positions=v,faces=faces,pins=np.arange(37));candidate=out/'Lord_Walk_R19_FITTED_SEED.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);report.update(status='FITTED starting mesh only; native motion pending',candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest());(out/'report.json').write_text(json.dumps(report,indent=2));print('## R19 local seed saved',json.dumps({k:v for k,v in report.items() if k!='history'}),flush=True)
