from pathlib import Path
import bpy,sys,json,importlib.util,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(H.parent/'shield_collision_r71')]
import gear_kit as gk,common as c
from contact_geometry import crossing_pairs
read=lambda p:json.loads(p.read_text(encoding='utf8'))
rec=read(H/'fit_a_receipt.json');p=R/rec['candidate'];assert c.sha(p)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
parts=[bpy.data.objects[n] for n in rec['parts']];root=bpy.data.objects[rec['anchor']];carrier=bpy.data.objects['Cataphract_Shield'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;s.frame_set(0);bpy.context.view_layer.update();lo=rig.matrix_world@pb['lowerarm_l'].matrix
relative=Matrix(rec['shield_lowerarm_relative']);scale=float(sum(carrier.matrix_world.to_scale())/3);original={o.name:[v.co.copy() for v in o.data.vertices] for o in parts};selections={}
for ob in parts:
 ids=set()
 for poly in ob.data.polygons:
  if 'Straps' in ob.data.materials[poly.material_index].name:ids.update(poly.vertices)
 selections[ob.name]=ids
surfnames=read(H.parent/'current_shield_downward_r104/checks.json')['body_surfaces'];rows=[]
for offset in [.10,.12,.14,.16]:
 s.frame_set(0);bpy.context.view_layer.update();root.matrix_basis=carrier.matrix_world.inverted()@(rig.matrix_world@pb['lowerarm_l'].matrix)@Matrix.Translation(Vector((-offset,0,0)))@relative
 for ob in parts:
  for v,co in zip(ob.data.vertices,original[ob.name]):v.co=co
  to=ob.matrix_basis.copy();inv=to.inverted()
  for i in selections[ob.name]:
   v=ob.data.vertices[i];q=to@v.co;a=max(0.,min(1.,q.y/.014));q.y+=offset/scale*a*a*(3-2*a);v.co=inv@q
  ob.data.update()
 for f in [0,7,13,19,24,50,100]:
  s.frame_set(f);bpy.context.view_layer.update();surfs={n:gk.world_mesh(bpy.data.objects[n]) for n in surfnames};targets={n:(v,t,BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)) for n,(v,t) in surfs.items()};qout={}
  for ob in parts:
   v,t=gk.world_mesh(ob);ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());ev.data.calc_loop_triangles();hard=np.array([not any(k in ev.data.materials[ev.data.polygons[x.polygon_index].material_index].name for k in ['Straps','Pad']) for x in ev.data.loop_triangles]);t=t[hard];tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);lo1=v[np.unique(t)].min(0);hi1=v[np.unique(t)].max(0)
   for n,(bv,bt,other) in targets.items():
    vv=bv[np.unique(bt)]
    if np.any(hi1<vv.min(0)) or np.any(vv.max(0)<lo1):continue
    count=crossing_pairs(v,t,bv,bt,tree.overlap(other))
    if count:qout[ob.name+':'+n]=count
  rows.append({'offset_m':offset,'frame':f,'hard_contacts':qout})
 print('## R105 clearance probe offset',offset,'crossing phases',sum(bool(r['hard_contacts']) for r in rows if r['offset_m']==offset),flush=True)
(H/'clearance_probe.json').write_text(json.dumps({'rows':rows,'scope':'Bounded original-source gear offset trial, unchanged rear grip/actor, seven native action phases. Not a complete pass or author approval.'},indent=2)+'\n')
