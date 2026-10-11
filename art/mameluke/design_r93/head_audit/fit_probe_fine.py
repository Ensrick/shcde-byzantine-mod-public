"""Head-local full-skull/helmet fit audition, no scene or mesh integration."""
from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;P=H.parents[1];sys.path[:0]=[str(P/'design_r88'),str(P/'design_r74')]
import guard as g,idle as old
S=json.loads((P/'design_r92/scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256'];assert not (H/'helmet_fit_fine.json').exists()
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects[s['Mameluke_R92_actor_rig']];bone=rig.matrix_world@rig.pose.bones['Head'].matrix
# Use the existing source's anatomical head axes, not Blender bone Y/Z.
F=Matrix((bone.to_3x3().col[0].normalized(),-bone.to_3x3().col[2].normalized(),bone.to_3x3().col[1].normalized())).transposed().to_4x4();F.translation=bone.translation;Fi=F.inverted()
head=bpy.data.objects['CC0_Head_Only'];mask=head.modifiers['Hide_scalp_covered_by_helmet_R26'];mask.show_viewport=mask.show_render=False;bpy.context.view_layer.update()
helmet=bpy.data.objects['Mameluke_Lower_Helmet_R14'];wrap=bpy.data.objects['Mameluke_Folded_Helmet_Rim_Wrap_R24'];parent=list(range(len(helmet.data.vertices)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for e in helmet.data.edges:
 a,b=(find(i) for i in e.vertices)
 if a!=b:parent[b]=a
ids=sorted(i for i in range(len(parent)) if find(i)==find(0));assert len(ids)==6177
SHELL=[list(p.vertices) for p in helmet.data.polygons if set(p.vertices)<=set(ids)]
hc=np.array([Fi@helmet.matrix_world@v.co for v in helmet.data.vertices]);shell=hc[ids]
def evaluated_local(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 try:return np.array([Fi@ev.matrix_world@v.co for v in me.vertices]),[list(p.vertices) for p in me.polygons]
 finally:ev.to_mesh_clear()
skull,polys=evaluated_local(head);used=sorted({i for p in polys for i in p});eyeco,eyefaces=evaluated_local(bpy.data.objects['CC0_Eyes'])
skulltree=BVHTree.FromPolygons([Vector(v) for v in skull],polys);eyetree=BVHTree.FromPolygons([Vector(v) for v in eyeco],eyefaces)
index={old:i for i,old in enumerate(ids)};faces=[[index[i] for i in p] for p in SHELL]
scalp=json.loads((P/'design_r26/scalp_selection.json').read_text())['vertices'];scalpfaces=[p for p in polys if any(i in scalp for i in p)];scalptree=BVHTree.FromPolygons([Vector(v) for v in skull],scalpfaces)
regions={
 'rear': [i for i in used if skull[i,1]>.025 and skull[i,2]>.085],
 'left': [i for i in used if skull[i,0]>.055 and skull[i,2]>.085],
 'right': [i for i in used if skull[i,0]<-.055 and skull[i,2]>.085],
 'forehead':[i for i in used if skull[i,1]<-.055 and skull[i,2]>.095],
 'crown':[i for i in used if skull[i,2]>.145],
}
assert all(len(q)>10 for q in regions.values()),{n:len(q) for n,q in regions.items()}
pivot=np.array([0,0,.14]);results=[]
def test(scale,dx,dy,dz,details=False):
 coords=pivot+(shell-pivot)*scale+np.array([dx,dy,dz]);tree=BVHTree.FromPolygons([Vector(v) for v in coords],faces)
 stats={'scale':scale,'translation_head_local_m':[dx,dy,dz],'shell_head_triangle_pairs':len(tree.overlap(skulltree)),'shell_eyes_triangle_pairs':len(tree.overlap(eyetree)),'shell_restored_scalp_triangle_pairs':len(tree.overlap(scalptree))}
 if details:
  nearest={};radial={}
  for name,selection in regions.items():
   distances=[];signed=[];miss=0;outside=[]
   for i in selection:
    p=Vector(skull[i]);hit=tree.find_nearest(p)
    if hit[0] is not None:distances.append(hit[3]);signed.append((p-hit[0]).dot(hit[1]))
    # Radial wall measured from axis along this source point's own height.
    r=float(np.linalg.norm(skull[i,:2]));d=Vector((skull[i,0]/r,skull[i,1]/r,0));center=Vector((0,0,skull[i,2]))
    q=tree.ray_cast(center+d*.35,-d,.35)
    if q[0] is None:miss+=1;continue
    margin=float((q[0]-center).dot(d)-r);radial.setdefault(name,[]).append(margin)
    if margin<0:outside.append(i)
   nearest[name]={'count':len(selection),'nearest_min_m':float(min(distances)),'nearest_median_m':float(np.median(distances)),'normal_signed_min_m':float(min(signed)),'normal_signed_max_m':float(max(signed)),'radial_misses':miss,'radial_min_m':float(min(radial.get(name,[float('nan')]))),'radial_negative_original_ids':outside}
  stats['regions']=nearest;stats['shell_bounds_head_local_m']=[coords.min(0).tolist(),coords.max(0).tolist()]
 return stats
baseline=test(1,0,0,0,True);print('## R93 whole helmet source',json.dumps(baseline),flush=True)
# Minimal coherent proportional fitting auditions. No source point changes.
for scale in np.linspace(1.055,1.085,16):
 for dy in [.008,.0085,.009,.0095,.010]:
  r=test(float(scale),0,dy,0)
  if r['shell_head_triangle_pairs']==0 and r['shell_eyes_triangle_pairs']==0:
   r=test(float(scale),0,dy,0,True)
   r['nearest_minimum_m']=min(q['nearest_min_m'] for q in r['regions'].values())
   r['radial_minimum_m']=min(q['radial_min_m'] for q in r['regions'].values())
  results.append(r)
passed=[r for r in results if r['shell_head_triangle_pairs']==0 and r['shell_eyes_triangle_pairs']==0 and r['nearest_minimum_m']>=.001 and r['radial_minimum_m']>=.001]
for r in passed:r['cost']=100*(r['scale']-1)+1000*np.linalg.norm(r['translation_head_local_m'])
passed.sort(key=lambda r:(r['cost'],r['scale']))
best=[test(r['scale'],*r['translation_head_local_m'],True) for r in passed[:8]]
result=dict(source=S['scene'],source_sha256=S['scene_sha256'],head_frame_world=list(map(list,F)),helmet=helmet.name,wrap=wrap.name,shell_original_ids=ids,shell_polygons=len(SHELL),scalp_original_ids=scalp,regions_original_ids=regions,head_local_bounds=[skull[used].min(0).tolist(),skull[used].max(0).tolist()],baseline=baseline,auditions=results,passed=len(passed),ranked_shortlist=best,scope='Full original scalp restored in memory. Static head-local shell/full-head/eyes triangle crossing plus nearest/radial envelope probes. No integrated fitting. Radial misses reflect openings; normal signed distances do not certify closed-shell containment.',installed=False)
(H/'helmet_fit_fine.json').write_text(json.dumps(result,indent=2));print('## R93 fine full shell fit shortlist',json.dumps(best),flush=True);assert g.sha(S['scene'])==S['scene_sha256']
