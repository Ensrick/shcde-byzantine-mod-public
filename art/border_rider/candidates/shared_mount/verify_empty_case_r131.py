"""Fresh-file original-surface and empty-case checks including half frames."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
from bow_case_r122 import world_co
from mathutils.bvhtree import BVHTree
O=R/'art/border_rider/review/empty_case_r131'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def topology(o):
 uv=[]
 for layer in o.data.uv_layers:
  a=np.empty((len(layer.data),2));layer.data.foreach_get('uv',a.ravel());uv.append((layer.name,hashlib.sha256(a.tobytes()).hexdigest()))
 return dict(vertices=len(o.data.vertices),polygons=[tuple(p.vertices) for p in o.data.polygons],material_indices=[p.material_index for p in o.data.polygons],materials=[m.name if m else None for m in o.data.materials],uv=uv)
def triangles(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 try:return BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
 finally:ev.to_mesh_clear()
def main():
 rec=json.loads((O/'build_receipt.json').read_text());source=R/rec['source'];candidate=R/rec['candidate']
 assert sha(source)==rec['source_sha256'] and sha(candidate)==rec['candidate_sha256']
 phases=np.linspace(rec['start'],rec['end'],241);samples=[]
 bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene;sc.frame_set(rec['start'])
 names=set();original={};comparison_count=0
 def visible():return sorted(o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and not o.name.startswith('BR_R122_'))
 for f in phases:
  sc.frame_set(int(f),subframe=float(f-int(f)));active=visible();names.update(active)
  for n in active:
   if n not in original:original[n]=topology(bpy.data.objects[n])
  samples.append({n:hashlib.sha256(world_co(bpy.data.objects[n]).astype('<f4').tobytes()).hexdigest() for n in active});comparison_count+=len(active)
 bpy.ops.wm.open_mainfile(filepath=str(candidate));sc=bpy.context.scene;sc.frame_set(rec['start'])
 assert original=={n:topology(bpy.data.objects[n]) for n in names},'Original topology/material slots/UV changed'
 case_parts=[bpy.data.objects[n] for n in rec['added_case_objects'] if bpy.data.objects[n].type=='MESH']
 assert len(case_parts)==1
 maxima={}
 for i,f in enumerate(phases):
  sc.frame_set(int(f),subframe=float(f-int(f)))
  active=visible();assert sorted(samples[i])==active,('Changed visibility event',f)
  assert samples[i]=={n:hashlib.sha256(world_co(bpy.data.objects[n]).astype('<f4').tobytes()).hexdigest() for n in active},('Changed original evaluated surface',f)
  case=triangles(case_parts[0])
  for t in [bpy.data.objects[n] for n in active]:
   count=len(case.overlap(triangles(t)))
   if count:maxima[t.name]=max(maxima.get(t.name,0),count)
  if i%60==0:print('## R131 fresh241phase check',i,flush=True)
 assert not any('Cased_Cavalry_Bow' in o.name or 'Braced_Bowstring' in o.name for o in sc.objects)
 result=dict(candidate_sha256=rec['candidate_sha256'],source_sha256=rec['source_sha256'],phases=241,step_native_frames=.5,
  protected_meshes=len(names),protected_geometry_comparisons=comparison_count,original_evaluated_surfaces_exact=True,original_visibility_events_exact=True,
  original_topology_material_slots_uv_exact=True,empty_case_has_no_duplicate_bow_or_string=True,
  contact_case_mesh_vertices=len(case_parts[0].data.vertices),contact_target_meshes=len(names),
  maximum_surface_crossing_triangle_pairs=maxima,
  limitations='Case mesh against all original visible meshes; rolled lip and suspension curves not certified by this mesh check. Triangle crossings are not containment. Native human joint motion unchanged; this is not a new anatomical certification or draw/stow transition.',
  recipe_sha256=sha(__file__),author_review='pending',installed=False)
 (O/'saved_audit.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print('## R131 original preservation and contacts',json.dumps(result),flush=True)
if __name__=='__main__':main()
