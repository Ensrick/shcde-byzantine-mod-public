"""Small floor-plane prop correction where the protected settling body brushes it."""
import bpy,sys,itertools,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
p=read('fit_receipt.json');source=O/p['candidate'];assert sha(source)==p['candidate_sha256'];assert not (O/'fitted_final_candidate.blend').exists();bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;turn=bpy.data.objects[TURN];axe=bpy.data.objects[AXE]
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);m=np.array(e.matrix_world);v=v@m[:3,:3].T+m[:3,3];t=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',t);e.to_mesh_clear();return {'v':v,'t':t.reshape(-1,3),'lo':v.min(0),'hi':v.max(0),'tree':None}
targets=[CAPE,BOARD,'Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif'];directions=[Vector((x,y,0)).normalized() for x,y in itertools.product((-1,0,1),repeat=2) if x or y];grid=[Vector()]+[v*r for r in [.001,.002,.005,.01,.015,.02,.03,.04] for v in directions];matrices=[];rows=[];previous=Vector()
for i in range(325):
 t=i/2;sc.frame_set(i//2,subframe=(i%2)/2);bpy.context.view_layer.update();base=axe.matrix_world.copy();delta=Vector()
 if 48<=t<=64:
  a=surface(axe);surfaces=[]
  for n in targets:
   o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());box=np.array([e.matrix_world@Vector(q) for q in e.bound_box])
   if np.any(a['hi']+.041<box.min(0)) or np.any(box.max(0)<a['lo']-.041):continue
   surfaces.append(surface(o))
  def valid(d):
   v=a['v']+np.array(d);lo=v.min(0);hi=v.max(0);tree=None
   for s in surfaces:
    if np.any(hi<s['lo']) or np.any(s['hi']<lo):continue
    if tree is None:tree=BVHTree.FromPolygons(v.tolist(),a['t'].tolist(),all_triangles=True)
    if s['tree'] is None:s['tree']=BVHTree.FromPolygons(s['v'].tolist(),s['t'].tolist(),all_triangles=True)
    if tree.overlap(s['tree']):return False
   return True
  options=[Vector(),previous*.7,previous]+grid;options.sort(key=lambda d:d.length_squared+.6*(d-previous).length_squared);delta=next((d for d in options if valid(d)),None)
  if delta is None:write('axe_fit_failure.json',{'frame':t,'prior':rows});raise RuntimeError('No bounded axe/settling-body fit')
 m=base.copy();m.translation+=delta;matrices.append(m);rows.append({'frame':t,'floor_plane_offset_m':list(delta),'length_m':delta.length});previous=delta.copy()
keys={};prev=None
for i,m in enumerate(matrices):
 l,q,s=(turn.matrix_world.inverted()@m).decompose();q.make_compatible(prev or q);prev=q.copy()
 for path,values in [('location',l),('rotation_quaternion',q),('scale',s)]:
  for j,v in enumerate(values):keys.setdefault((path,j),[]).extend([i/2,float(v)])
ac.write_keys('Native axe drop plus bounded settling-body clearance',axe,keys);sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'fitted_final_candidate.blend'),compress=True);write('axe_fit_receipt.json',{'candidate':'fitted_final_candidate.blend','candidate_sha256':sha(O/'fitted_final_candidate.blend'),'source':source.relative_to(R).as_posix(),'source_sha256':p['candidate_sha256'],'samples':rows,'maximum_floor_plane_correction_m':max(r['length_m'] for r in rows),'limits':['Bounded40mm artist prop fitting during48..64 where the body finishes settling; native floor height, rotation, earlier release and original physics retained. Not a new coupled collision solve.']});p.update(candidate='fitted_final_candidate.blend',candidate_sha256=sha(O/'fitted_final_candidate.blend'),axe_fit_receipt_sha256=sha(O/'axe_fit_receipt.json'));write('fit_receipt.json',p);print('AXE_SETTLE_CLEARANCE',max(r['length_m'] for r in rows),flush=True)
