"""Saved scene: protect original body and check actual equipped shield surfaces."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
from contact_geometry import crossing_pairs
shape='teardrop' if '--teardrop' in sys.argv else 'round'
rec=json.loads((H/(shape+'_scene_receipt.json')).read_text(encoding='utf-8'))
assert sha(Path(rec['scene']))==rec['sha256']
samples=[1+k/2 for k in range(385)];source={};assets=None;materials=None;pose_names=None;rows=[]
cache_path=W/'protected_source_385.json'
cache_identity={'source_sha256':sha(S),'blender':bpy.app.version_string,'mesh_helpers':[sha(Path(gk.__file__)),sha(Path(c.__file__))],'profile':'all original non-shield evaluated meshes and all local rig poses, 385 integer/half phases v1'}
def frame(f):
 s=bpy.context.scene;s.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
for label,path in [('source',S),('candidate',Path(rec['scene']))]:
 if label=='source' and cache_path.exists():
  cached_source=json.loads(cache_path.read_text(encoding='utf-8'))
  if cached_source['identity']==cache_identity:
   assets=cached_source['assets'];materials=cached_source['materials'];source={int(k):v for k,v in cached_source['samples'].items()};assert len(source)==385
   print('## reuse exact-source 385-phase preservation baseline',sha(cache_path),flush=True);continue
 bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
 meshes=[o for o in s.objects if o.type=='MESH']
 if label=='source':
  assets={o.name:c.mesh_hash(o) for o in meshes};materials={m.name:c.material_hash(m) for m in bpy.data.materials}
 else:
  assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in assets.items())
  assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
 # Original shield and descendants may move; their geometry remains protected.
 def shield_related(o):
  while o:
   if o.name=='Cataphract_Shield':return True
   o=o.parent
  return False
 protected=[bpy.data.objects[n] for n in assets if not shield_related(bpy.data.objects[n])]
 rigs=[o for o in s.objects if o.type=='ARMATURE']
 for i,f in enumerate(samples):
  frame(f);state={};dg=bpy.context.evaluated_depsgraph_get()
  for o in protected:
   ev=o.evaluated_get(dg);me=ev.to_mesh();v=np.empty((len(me.vertices),3),dtype=np.float32);me.vertices.foreach_get('co',v.ravel());ev.to_mesh_clear()
   state[o.name]=hashlib.sha256(v.tobytes()+np.array(ev.matrix_world,dtype=np.float32).tobytes()).hexdigest()
  for o in rigs:state['rig:'+o.name]=hashlib.sha256(np.array([b.matrix_basis for b in o.pose.bones],dtype=np.float32).tobytes()).hexdigest()
  if label=='source':source[i]=state
  else:
   assert state==source[i],('protected body changed',f)
   targets=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and not shield_related(o) and o.name not in ['Cataphract_Lance','R68_Donor_Ground_Blood','Cataphract_R70_Arrow_Horse_Front_Flank']]
   cached={o.name:gk.world_mesh(o) for o in targets}
   trees={};bounds={n:(v.min(0),v.max(0)) for n,(v,t) in cached.items()}
   contact={};low=10
   for name in rec['shield_parts']:
    o=bpy.data.objects[name];v,t=gk.world_mesh(o)
    assert len(t)>0,('empty visible shield surface',name)
    used=np.unique(t);low=min(low,float(v[used,2].min()));tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
    lo,hi=v[used].min(0),v[used].max(0)
    for n,(bv,bt) in cached.items():
     blo,bhi=bounds[n]
     if np.any(hi<blo) or np.any(bhi<lo):continue # provably disjoint actual world bounds
     if n not in trees:trees[n]=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True)
     pairs=tree.overlap(trees[n]);count=crossing_pairs(v,t,bv,bt,pairs)
     if count:contact[name+' vs '+n]=count
   rows.append({'frame':f,'floor_z':low,'crossings':contact})
  if i%96==0:print('## saved protected/contact samples',label,f,flush=True)
 if label=='source':cache_path.write_text(json.dumps({'identity':cache_identity,'assets':assets,'materials':materials,'samples':source}),encoding='utf-8')
failures=[r for r in rows if r['crossings'] or r['floor_z']<-.002]
out={'candidate_sha256':rec['sha256'],'samples_per_scene':385,'source_baseline_cache_sha256':sha(cache_path),'original_assets_materials_rig_poses_evaluated_body_preserved':True,'contact_sample_count':len(rows),'contact_failures':failures,'minimum_shield_z_m':min(r['floor_z'] for r in rows),'floor_vertices':'Only evaluated vertices referenced by rendered triangles; orphan paint vertices do not render. Geometry retained unchanged.','limitations':'Actual evaluated segment-triangle tests at integer/half frames; not continuous contact/containment or runtime/game acceptance. Full visual review mandatory.','status':'NUMERICAL PASS ONLY' if not failures else 'REVISE: contact failures'}
(H/(shape+'_saved_checks.json')).write_text(json.dumps(out,indent=2),encoding='utf-8')
print('## saved checks',shape,out['status'],'failed phases',len(failures),flush=True)
