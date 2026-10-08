import bpy,json,numpy as np,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import common_r57 as C
build=json.loads((H/"build_canter.json").read_text());path=Path(build["scene"]);assert C.sha(path)==build["sha256"];bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene
horse=bpy.data.objects[C.HORSE];ids=set(C.r53_leg_groups([g.name for g in horse.vertex_groups]));mask=np.array([sum(g.weight for g in v.groups if g.group in ids)>.5 for v in horse.data.vertices]);horse.data.calc_loop_triangles();legtri=np.array([t.vertices[:] for t in horse.data.loop_triangles if mask[list(t.vertices)].all()]);assert len(legtri)>1000
armor={"R6":bpy.data.objects[C.PHYS[C.ARMOR[0]]],"R7":bpy.data.objects[C.PHYS[C.ARMOR[1]]],"R6_edges":bpy.data.objects[C.EDGES[C.ARMOR[0]]],"R7_edges":bpy.data.objects[C.EDGES[C.ARMOR[1]]]};cape=bpy.data.objects["R50_Physics_Cataphract_Native_Cloth_Cloak_R1"]
def ev(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();q=np.array([e.matrix_world@v.co for v in me.vertices]);tri=np.array([t.vertices[:] for t in me.loop_triangles]);e.to_mesh_clear();return q,tri
def bvh(q,t):return BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
rows=[];head=bpy.data.objects[C.R9]
for f in np.arange(.5,128,.5*2):
 scene.frame_set(int(f),subframe=.5);bpy.context.view_layer.update();cq,ct=ev(cape);cb=bvh(cq,ct);row={"frame":float(f),"cape":{},"legs":{}}
 if f<32:
  hq,ht=ev(horse);assert len(hq)==len(mask);hb=bvh(hq,legtri)
  pq,pt=ev(head);row['head_horse_triangle_pairs']=len(bvh(pq,pt).overlap(bvh(hq,ht)))
 for name,ob in armor.items():
  q,t=ev(ob);ab=bvh(q,t);row["cape"][name]=len(cb.overlap(ab))
  if f<32:row["legs"][name]=len(hb.overlap(ab))
 rows.append(row)
 if int(f)%16==0:print("## R64 half samples",f,flush=True)
report={"scene_sha256":build["sha256"],"cape_half_samples":len(rows),"leg_half_samples":sum(bool(r["legs"]) for r in rows),"head_half_samples":sum('head_horse_triangle_pairs' in r for r in rows),"head_horse_pairs":sum(r.get('head_horse_triangle_pairs',0) for r in rows),"cape_pairs":sum(sum(r["cape"].values()) for r in rows),"leg_pairs":sum(sum(r["legs"].values()) for r in rows),"samples":rows,"limits":"Rendered armor/trim against limb triangles, cape against armor, and head armor against horse at listed half frames. Not whole-body continuous collision certification; triangle crossings do not detect fully contained surfaces."}
(H/"half_sample_contacts.json").write_text(json.dumps(report,indent=2));print("## R64 half contacts",report["cape_pairs"],report["leg_pairs"],report['head_horse_pairs'])
# Report every finding. gate.py distinguishes new defects from the documented
# unchanged native rear interpolation limitation; it never calls that leg check a pass.
