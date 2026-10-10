"""Local source-input repair on actual intersected walking surfaces, not displayed frames."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19');out=root/'fitted_seed_normals_v1';out.mkdir(exist_ok=False);s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();ob=bpy.data.objects['Lord_R19_Walk_Pattern'];solid=next(m for m in ob.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;old,t=gk.world_mesh(ob);v=old.copy();faces=np.array([p.vertices[:] for p in ob.data.polygons]);names=['Male_Peasant_Body','Male_Peasant_Arms','Male_Peasant_Legs','Varangian_Armour_Torso','Varangian_Armour_BG','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt'];surfaces={}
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
   N=norm[b];P=tri[b,0]
   for i in t[a]:
    if i<185:continue
    distance=float(np.dot(v[i]-P,N));depth=.006-distance
    if depth>0:
     move=N*min(depth,.015)
     if i not in pushes or np.linalg.norm(move)>np.linalg.norm(pushes[i]):pushes[int(i)]=move
 if not pushes:break
 for i,delta in pushes.items():v[i]+=delta
 maximum=float(np.linalg.norm(v-old,axis=1).max())
 if iteration%10==0:print('## R19 local seed repair',iteration,counts,maximum,flush=True)
 if maximum>.2:break
tree=BVHTree.FromPolygons(v,t,all_triangles=True);after={n:len(tree.overlap(st[0])) for n,st in surfaces.items()};after={n:c for n,c in after.items() if c};np.savez_compressed(out/'diagnostic.npz',before=old,after=v,faces=faces);maximum=float(np.linalg.norm(v-old,axis=1).max());report=dict(status='DIAGNOSTIC starting cape local clearance',history=history,after_contacts=after,maximum_cape_fit_m=maximum,protected_rows=[0,4],changed_vertices=int((np.linalg.norm(v-old,axis=1)>1e-7).sum()),method='Collided-surface face-normal correction of free starting mesh only, retained original neck/shoulder; never projection of raw display samples.')
(out/'report.json').write_text(json.dumps(report,indent=2));assert not after and maximum<=.2,('Seed clearance incomplete',after,maximum);assert np.array_equal(v[:185],old[:185])
ob.data.vertices.foreach_set('co',v.ravel());ob.data.update();solid.show_viewport=True;np.savez_compressed(out/'initial.npz',positions=v,faces=faces,pins=np.arange(37));candidate=out/'Lord_Walk_R19_FITTED_SEED.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);report.update(status='FITTED starting mesh only; native motion pending',candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest());(out/'report.json').write_text(json.dumps(report,indent=2));print('## R19 local seed saved',json.dumps({k:v for k,v in report.items() if k!='history'}),flush=True)
