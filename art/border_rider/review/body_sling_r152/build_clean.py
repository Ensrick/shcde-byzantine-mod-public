"""Save source-only shoulder-fit proposals; keep the protected actors intact."""
import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136')]
import inspect_fitting as read,geometry_reader as geo,body_frame,build_sling as shapes,body_sling_clean as sling,propagate as preserve
import build as first
out=O/'fitting_manifest_clean.json';assert not out.exists()
bank=json.loads((O/'fitting_manifest.json').read_bytes());ref=np.load(P/'_work/body_reference.npz')['points'];rows=[]
for row in bank['sources']:
 src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys
 strap=bpy.data.objects[row['new_parts'][2]];mat=strap.data.materials[0].copy();mat.name='R152_Sling_Brown_Leather';mat.diffuse_color=(.19,.075,.033,1);mat.use_nodes=True
 for node in mat.node_tree.nodes:
  if node.type=='BSDF_PRINCIPLED':
   node.inputs['Base Color'].default_value=(.19,.075,.033,1);node.inputs['Metallic'].default_value=0.;node.inputs['Roughness'].default_value=.72
 points=[];rings=[];fitting=[]
 for j in range(241):
  frame=691+j/2;read.frame(frame);chest,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,chest);g,_=geo.world(bpy.data.objects[row['guide']]);axis=g[1]-g[0];axis/=np.linalg.norm(axis)
  p,f,rp,rf,info=sling.fit(g[0],axis,rot,off,bpy.data.objects,geo.world,shapes);points.append(p);rings.append(rp);fitting.append({'frame':frame,**info})
  if j%60==0:print('## R152 FINAL BUILD',row['id'],frame,flush=True)
 for name in row['new_parts'][1:]:bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
 latch=first.baseline.mesh(row['new_parts'][1],rings[0],rf,mat);first.keyed(latch,rings,clock)
 strap=first.baseline.mesh(row['new_parts'][2],points[0],f,mat);first.keyed(strap,points,clock)
 for ob in (latch,strap):
  for face in ob.data.polygons:face.use_smooth=True
 for n,d in row['original_mesh_fingerprints'].items():assert preserve.mesh_digest(bpy.data.objects[n])==d,n
 actions=preserve.actions();assert all(actions.get(n)==d for n,d in row['original_action_fingerprints'].items())
 read.frame(691);bpy.context.preferences.filepaths.save_version=0;dest=O/'_work'/('Border_Rider_'+row['id']+'_Body_Sling_R152C.blend');assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 rows.append({**row,'input_candidate':row['candidate'],'input_candidate_sha256':row['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'sling_fit':'Right shoulder overwrap, diagonal chest and torso wrap, two collars, original-source-clock fitted absolute keys; no physics','sling_recipe':'body_sling_clean.py','collar_heights_m':list(sling.COLLAR_HEIGHTS),'cross_section_vertices':6,'body_section_start':32,'body_section_end':613,'sling_fitting':fitting})
 print('## R152 FINAL SAVED',row['id'],flush=True)
out.write_text(json.dumps({'schema':'r152-upright-body-sling/2','sources':rows,'author_review':'pending','installed':False},indent=2)+'\n')

