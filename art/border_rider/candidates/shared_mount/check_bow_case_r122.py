"""Independent R122 complete-action equipment/surface review; no motion edits."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];OUT=R/'art/border_rider/review/bow_case_r122'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def surface(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 try:
  co=[o.matrix_world@v.co for v in me.vertices];poly=[tuple(p.vertices) for p in me.polygons]
  return BVHTree.FromPolygons(co,poly),np.array(co)
 finally:ev.to_mesh_clear()
def main():
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];rows=[]
 for path in sorted(OUT.glob('*_receipt.json')):
  rec=json.loads(path.read_text())
  if 'candidate' not in rec or (args and rec['id'] not in args):continue
  candidate=R/rec['candidate'];assert sha(candidate)==rec['candidate_sha256']
  bpy.ops.wm.open_mainfile(filepath=str(candidate));sc=bpy.context.scene
  parts=[bpy.data.objects[n] for n in rec['added_objects'] if 'Suspension' not in n and 'String' not in n and 'Lip' not in n]
  targets=[o for o in sc.objects if not o.hide_render and o.type=='MESH' and not o.name.startswith('BR_R122_')]
  maxima={};floors={o.name:999. for o in parts};samples=[]
  for f in range(rec['start'],rec['end']+1):
   sc.frame_set(f);pmesh={o.name:surface(o) for o in parts};tmesh={o.name:surface(o) for o in targets};contacts={}
   for p,(pb,pc) in pmesh.items():
    floors[p]=min(floors[p],float(pc[:,2].min()))
    for t,(tb,tc) in tmesh.items():
     if np.any(pc.max(0)<tc.min(0)) or np.any(tc.max(0)<pc.min(0)):continue
     count=len(pb.overlap(tb));key=p+' / '+t
     if count:contacts[key]=count;maxima[key]=max(maxima.get(key,0),count)
   samples.append({'frame':f,'crossing_triangle_pairs':contacts})
  result=dict(id=rec['id'],candidate_sha256=rec['candidate_sha256'],tested_frames=len(samples),tested_new_parts=[o.name for o in parts],tested_visible_targets=[o.name for o in targets],
   maximum_crossing_triangle_pairs=maxima,minimum_equipment_world_z_m=floors,samples=samples,
   method='Evaluated native mesh BVH triangle overlap, all integer native review frames. Intentional bow/case enclosure and saddle suspension excluded. Surface tests cannot certify visual quality or all containment.',state='PROPOSED',installed=False)
  (OUT/(rec['id']+'_contacts.json')).write_text(json.dumps(result,indent=2))
  print('## R122 contacts',rec['id'],len(samples),'frames',maxima,'z',floors,flush=True)
if __name__=='__main__':main()
