"""Fit the hidden waist attachment; preserve skirt hem, opening, UV and materials."""
import bpy,json,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);s=bpy.context.scene
skirt=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];skirt.data=skirt.data.copy()
raw=[v.co.copy() for v in skirt.data.vertices];weights=[{skirt.vertex_groups[g.group].name:g.weight for g in v.groups} for v in skirt.data.vertices]
baseline_uv=[[list(x.uv) for x in u.data] for u in skirt.data.uv_layers];baseline_faces=[list(p.vertices) for p in skirt.data.polygons]
def fit(scale,start,finish):
 for v,p,w in zip(skirt.data.vertices,raw,weights):
  t=float(np.clip((p.z-start)/(finish-start),0,1));t=t*t*(3-2*t)
  v.co=p;v.co.x*=1-(1-scale)*t;v.co.y*=1-(1-scale)*t
  # The concealed mounting band ended above the chest's lower edge. Seat it
  # beneath the waist padding instead; no visible hem or opening is cut.
  if p.z>.82:v.co.z=.82+(p.z-.82)*.55
  # Fixed upper attachment follows the same lumbar bone as the belt. The
  # visible lower panels blend back to their existing leg articulation.
  a=float(np.clip((p.z-.66)/(.73-.66),0,1));a=a*a*(3-2*a)
  for g in skirt.vertex_groups:g.remove([v.index])
  nw={n:x*(1-a) for n,x in w.items()};nw['spine_01']=nw.get('spine_01',0)+a
  for n,x in nw.items():
   if x>1e-8:skirt.vertex_groups[n].add([v.index],x,'REPLACE')
 skirt.data.update();bpy.context.view_layer.update()
def tree(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();b=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[tuple(t.vertices) for t in m.loop_triangles],all_triangles=True);e.to_mesh_clear();return b
targets=['Lord_R14_Waist_Cushion','Lord_R14_Belt','Lord_R14_Lamellar_Torso']
def check(frames):
 rows=[]
 for f in frames:
  s.frame_set(f);bpy.context.view_layer.update();a=tree(skirt);rows.append(dict(frame=f,contacts={n:len(a.overlap(tree(bpy.data.objects[n]))) for n in targets}))
 return rows
trials=[];best=None
source=Path(bpy.data.filepath)
for scale in [.88,.82,.76,.70,.64]:
 fit(scale,.80,.87);rows=check(range(240,361,15));score=sum(x for r in rows for x in r['contacts'].values());trials.append(dict(scale=scale,score=score,samples=rows));print('## R28 skirt fit',scale,score,{n:max(r['contacts'][n] for r in rows) for n in targets},flush=True)
 if best is None or score<best[0]:best=score,scale
 if score==0:break
fit(best[1],.80,.87);full=check(range(240,361));s.frame_set(240);bpy.context.view_layer.update()
assert [[list(x.uv) for x in u.data] for u in skirt.data.uv_layers]==baseline_uv
assert [list(p.vertices) for p in skirt.data.polygons]==baseline_faces
assert all(v.co==p for v,p in zip(skirt.data.vertices,raw) if p.z<=.80)
candidate=out/'Lord_R28_Carry_Skirt.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
import hashlib
(out/'skirt.json').write_text(json.dumps(dict(candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),selected_scale=best[1],start=.80,finish=.87,upper_z_scale=.55,lumbar_blend_z=[.66,.73],trials=trials,samples=full,protected='Raw hem and visible panels below .80, front opening topology, UV, materials; original source-arm/fingers unchanged',scope='Upper skirt mounting band seated below chest and inside lumbar padding. Lower panels retain a smooth blend to leg articulation. Full per-frame surface checks; author visual review pending.'),indent=2))
print('## R28 final skirt',json.dumps({n:max(r['contacts'][n] for r in full) for n in targets}),flush=True)
