"""Equipment-only shaft extension in native coordinates, including frozen captures.

Shaft +36cm tipward; butt, grip at local Z=1, width and both metal parts fixed
in shape. All existing scene motion and source checkpoints remain immutable.
"""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def coords(data):
 a=np.empty((len(data),3));data.foreach_get('co',a.ravel());return a
def world(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 a=coords(me.vertices);m=np.array(ev.matrix_world);ev.to_mesh_clear();return a@m[:3,:3].T+m[:3,3]
def tree(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
 m=np.array(ev.matrix_world);a=coords(me.vertices);a=a@m[:3,:3].T+m[:3,3]
 t=BVHTree.FromPolygons(a,[list(t.vertices) for t in me.loop_triangles],all_triangles=True);ev.to_mesh_clear();return t
def fit(a,b):
 c=a.mean(0);d=b.mean(0);u,s,v=np.linalg.svd((a-c).T@(b-d));q=v.T@u.T
 if np.linalg.det(q)<0:v[-1]*=-1;q=v.T@u.T
 tr=d-q@c;err=float(np.linalg.norm(a@q.T+tr-b,axis=1).max());assert err<.00005,err
 return q,tr,err
def action_digest():
 out=[]
 for a in bpy.data.actions:
  for fc in a.fcurves:
   out.append([a.name,fc.data_path,fc.array_index,[[*p.co,*p.handle_left,*p.handle_right,p.interpolation] for p in fc.keyframe_points]])
 return hashlib.sha256(json.dumps(out).encode()).hexdigest()
def mesh_digest(o):
 # Hash every original datum directly instead of expanding dense captured
 # shape keys into millions of Python float/string objects. Exact float32
 # bytes are stricter than the former decimal JSON representation.
 me=o.data;h=hashlib.sha256();h.update(coords(me.vertices).astype('<f4').tobytes())
 h.update(json.dumps([[*p.vertices,p.material_index] for p in me.polygons]).encode())
 for layer in me.uv_layers:
  a=np.empty(len(layer.data)*2,dtype=np.float32);layer.data.foreach_get('uv',a);h.update(a.astype('<f4').tobytes())
 h.update(json.dumps([m.name if m else None for m in me.materials]).encode())
 if me.shape_keys:
  for k in me.shape_keys.key_blocks:
   h.update(json.dumps([k.name,k.frame]).encode());h.update(coords(k.data).astype('<f4').tobytes())
 return h.hexdigest()
def run(rec):
 src=R/rec['source'];assert sha(src)==rec['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src))
 sc=bpy.context.scene;sc.frame_set(sc.frame_start)
 native=bpy.data.objects['BR_Spear'];old=coords(native.data.vertices);assert len(old)==56
 wood=sorted({i for p in native.data.polygons if native.data.materials[p.material_index].name=='br_wood' for i in p.vertices})
 iron=sorted(set(range(len(old)))-set(wood));tip=[i for i in iron if old[i,2]>2.];butt=[i for i in iron if old[i,2]<.1]
 assert len(wood)==12 and len(tip)>0 and len(butt)>0
 new=old.copy();head_base=float(min(old[i,2] for i in tip));shaft_end=float(max(old[i,2] for i in wood));extra=.36
 for i in wood:
  new[i,2]+=extra*max(0.,(old[i,2]-1.)/(shaft_end-1.))
 new[tip,2]+=extra
 assert np.array_equal(old[butt],new[butt]) and np.array_equal(old[:,:2],new[:,:2])
 assert np.max(np.abs((new[tip]-new[tip][0])-(old[tip]-old[tip][0])))<1e-12
 pole=[o for o in sc.objects if o.type=='MESH' and (o.name=='BR_Spear' or o.name.startswith('BR_R89_Display_') and o.name.endswith('BR_Spear'))]
 assert 1<=len(pole)<=2;visible=[o for o in pole if not o.hide_render];assert len(visible)==1
 protected={o.name:mesh_digest(o) for o in sc.objects if o.type=='MESH' and o not in pole}
 motions=action_digest();rig=bpy.data.objects.get('Shared_Humanoid_CC0_Rig')
 bones={b.name:[list(row) for row in b.matrix_basis] for b in rig.pose.bones} if rig else {}
 shape_error=0.;deltas={};baseline=[]
 frames=list(range(sc.frame_start,sc.frame_end+1))
 cape=bpy.data.objects.get('BR_R89_Loop_Fitted_Cloth')
 if cape is None:
  cape=next((o for o in sc.objects if o.type=='MESH' and not o.hide_render and 'Cloth' in o.name),None)
 for f in frames:
  sc.frame_set(f);p=visible[0];baseline.append({'frame':f,'pole':world(p),'protected':{o.name:hashlib.sha256(world(o).astype('<f4').tobytes()).hexdigest() for o in sc.objects if o.type=='MESH' and not o.hide_render and o not in pole},'cloth_pairs':len(tree(p).overlap(tree(cape))) if cape else None})
 for o in pole:
  o.data=o.data.copy()
  collections=[o.data.vertices]+([k.data for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [])
  for data in collections:
   a=coords(data)
   if o.name=='BR_Spear':assert np.max(np.abs(a-old))<1e-5;q=np.eye(3);t=np.zeros(3)
   else:q,t,err=fit(old,a);shape_error=max(shape_error,err)
   a=new@q.T+t;data.foreach_set('co',a.ravel())
  o.data.update()
 assert action_digest()==motions,'Motion curves changed'
 assert all(mesh_digest(bpy.data.objects[n])==h for n,h in protected.items())
 dest=O/'_work'/('Border_Rider_'+rec['id']+'_Longer_Lance_R134.blend')
 pole_name=visible[0].name;cape_name=cape.name if cape else None
 bpy.context.preferences.filepaths.save_version=0;sc.frame_set(sc.frame_start);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(dest));sc=bpy.context.scene;p=bpy.data.objects[pole_name]
 assert action_digest()==motions
 assert all(mesh_digest(bpy.data.objects[n])==h for n,h in protected.items())
 cape=bpy.data.objects.get(cape_name) if cape_name else None
 checks=[];grip=np.array([0.,0.,1.]);axis=np.array([0.,0.,1.]);identity_error=0.
 for row in baseline:
  sc.frame_set(row['frame']);a=world(p);q,t,err=fit(old,row['pole']);expected=new@q.T+t
  e=float(np.linalg.norm(a-expected,axis=1).max());assert e<.00001,(rec['id'],row['frame'],e)
  for n,h in row['protected'].items():assert hashlib.sha256(world(bpy.data.objects[n]).astype('<f4').tobytes()).hexdigest()==h,(rec['id'],row['frame'],n)
  pairs=len(tree(p).overlap(tree(cape))) if cape else None
  checks.append({'frame':row['frame'],'expected_pole_error_m':e,'original_cloth_pairs':row['cloth_pairs'],'new_cloth_pairs':pairs,'grip_world':(q@grip+t).tolist()})
 # Report inherited contacts honestly; extension must not introduce new cape pairs.
 added=[x for x in checks if x['new_cloth_pairs'] is not None and x['new_cloth_pairs']>x['original_cloth_pairs']]
 result=dict(rec,candidate=dest.relative_to(R).as_posix(),candidate_sha256=sha(dest),frame_range=[sc.frame_start,sc.frame_end],fps=sc.render.fps,protected_meshes=len(protected),motion_curves_exact=True,protected_visible_surfaces_exact=True,shape_fit_error_m=shape_error,checks=checks,added_cloth_contact_frames=added,wood_vertices=len(wood),metal_head_vertices=len(tip),metal_butt_vertices=len(butt),original_length_m=float(np.ptp(old[:,2])),new_length_m=float(np.ptp(new[:,2])),grip_local_z_m=1.,shaft_extension_m=extra,head_shape_unchanged=True,butt_unchanged=True,author_review='pending',installed=False)
 (O/(rec['id']+'_receipt.json')).write_text(json.dumps(result,indent=2)+'\n')
 assert not added,('Longer lance introduces new cape crossings',rec['id'],added[:2])
 print('## R134',rec['id'],'complete motion/geometry preserved,',len(checks),'poses; shaft +36cm',flush=True)
 return result
if __name__=='__main__':
 inputs=json.loads((O/'inputs.json').read_text());args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 for rec in inputs:
  if not args or rec['id'] in args:run(rec)
