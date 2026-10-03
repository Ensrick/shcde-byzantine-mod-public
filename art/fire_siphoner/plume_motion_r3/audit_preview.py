"""Fresh saved-file playback, immutable source and actual helmet contacts."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'transition_cloth_r1';sys.path.insert(0,str(OLD))
from motion_common import ac,gk,b1
import plume_common as pc,preserve
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
r=json.loads((HERE/'preview_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256']
assert sha(r['source'])==r['source_sha256'];rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];plume=bpy.data.objects[pc.PLUME]
pair=r['body_prop'];ac.play(rig,bpy.data.actions[pair['body']]);ac.play(prop,bpy.data.actions[pair['prop']])
old=json.loads((OLD/'cloth_receipt.json').read_text())['clips']['inspection']
arrays={'before':np.load(old['file'])['display'],'after':np.load(HERE/(r['profile']+'_display.npz'))['display']}
full=set(r['metrics']['root_vertices']);rows={}
for label,action in r['plume_actions'].items():
 ac.play(plume.data.shape_keys,bpy.data.actions[action]);result=[]
 for frame in range(1,122,5):
  bpy.context.scene.frame_set(frame);actual=pc.evaluated(plume);index=(frame-1)*1.5;lo=int(index);hi=min(lo+1,180);expected=arrays[label][lo]*(1-(index-lo))+arrays[label][hi]*(index-lo)
  error=float(np.linalg.norm((actual-expected)*70,axis=1).max()*1000);assert error<.01,('saved sample mismatch',label,frame,error)
  vertices,triangles=gk.world_mesh(plume);selected=[tri.tolist() for tri in triangles if not any(int(i) in full for i in tri)];assert selected
  hair=BVHTree.FromPolygons(vertices.tolist(),selected,all_triangles=True)
  contacts=len(hair.overlap(gk.world_bvh(bpy.data.objects['IB_Helmet10_shell'])))
  result.append({'frame':frame,'saved_sample_error_mm':error,'nonroot_hair_helmet_triangle_pairs':contacts})
 rows[label]=result
after=preserve.manifest();assert {k:len(v) for k,v in after.items() if k!='actions'}=={k:v for k,v in r['preserved'].items() if k!='actions'}
report={'candidate_sha256':r['candidate_sha256'],'source_sha256_verified':True,'samples':rows,'geometry_playback_matches_native_display':True,'contact_coverage':'Detailed plume against helmet shell at 25 original action frames; sewn root triangles excluded. Intersections and appearance are separate checks; not full-volume or continuous contact certification.','author_review':'Pending','installed':False}
(HERE/'fresh_preview_checks.json').write_text(json.dumps(report,indent=2))
print('SAVED PLUME CHECKED', {label:max(row['nonroot_hair_helmet_triangle_pairs'] for row in values) for label,values in rows.items()},flush=True)
