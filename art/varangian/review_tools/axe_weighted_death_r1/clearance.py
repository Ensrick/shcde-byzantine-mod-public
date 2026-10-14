"""Bounded board translation against actual frozen cloth and equipped body.

Body, normal hands, original band and native cloth remain unchanged. This is
post-solve prop fitting, not a new cloth solve or body deformation.
"""
import bpy,sys,itertools,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
source=O/'failures/prop_contacts_and_blood/fit_candidate.blend';assert not (O/'clearance_candidate.blend').exists();bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects[RIG];turn=bpy.data.objects[TURN];board=bpy.data.objects[BOARD]
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);m=np.array(e.matrix_world);v=v@m[:3,:3].T+m[:3,3];t=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',t);e.to_mesh_clear();return {'v':v,'t':t.reshape(-1,3),'lo':v.min(0),'hi':v.max(0),'tree':None}
targets=[CAPE,'Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif'];names=['Left shield | forearm anchor -1','Left shield | forearm anchor 1'];anchor_samples={n:[] for n in names};offsets=[];matrices=[];rows=[];previous=Vector();directions=[Vector(v).normalized() for v in itertools.product((-1,0,1),repeat=3) if any(v)];grid=[Vector()]+[d*r for r in [.002,.005,.01,.015,.02,.03,.04] for d in directions]
for i in range(325):
 t=i/2;sc.frame_set(i//2,subframe=(i%2)/2);bpy.context.view_layer.update();base=board.matrix_world.copy();bs=surface(board);delta=Vector()
 for n in names:
  o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();anchor_samples[n].append([e.matrix_world@v.co for v in me.vertices[:4]]);e.to_mesh_clear()
 if 20<=t<=52:
  surfaces=[]
  for n in targets:
   o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());corners=np.array([e.matrix_world@Vector(p) for p in e.bound_box]);lo=corners.min(0);hi=corners.max(0)
   if np.any(bs['hi']+.041<lo) or np.any(hi<bs['lo']-.041):continue
   surfaces.append(surface(o))
  def valid(d):
   v=bs['v']+np.array(d);lo=v.min(0);hi=v.max(0)
   if lo[2]<.002:return False
   tree=None
   for s in surfaces:
    if np.any(hi<s['lo']) or np.any(s['hi']<lo):continue
    if tree is None:tree=BVHTree.FromPolygons(v.tolist(),bs['t'].tolist(),all_triangles=True)
    if s['tree'] is None:s['tree']=BVHTree.FromPolygons(s['v'].tolist(),s['t'].tolist(),all_triangles=True)
    if tree.overlap(s['tree']):return False
   return True
  options=[previous*.7,previous,Vector()]+grid;options.sort(key=lambda d:d.length_squared+.6*(d-previous).length_squared);delta=next((d for d in options if valid(d)),None)
  if delta is None:write('clearance_failure.json',{'frame':t,'maximum_translation_m':.04,'prior_rows':rows});raise RuntimeError('No bounded board/cloth fit')
 m=base.copy();m.translation+=delta;matrices.append(m);offsets.append(delta.copy());rows.append({'frame':t,'board_translation_m':list(delta),'length_m':delta.length,'offset_step_m':(delta-previous).length});previous=delta.copy()
 if i%20==0:print('BOARD_CLOTH_CLEARANCE',t,list(delta),flush=True)
keys={};prev=None
for i,m in enumerate(matrices):
 l,q,s=(turn.matrix_world.inverted()@m).decompose();q.make_compatible(prev or q);prev=q.copy()
 for path,values in [('location',l),('rotation_quaternion',q),('scale',s)]:
  for j,v in enumerate(values):keys.setdefault((path,j),[]).extend([i/2,float(v)])
ac.write_keys('Fitted passive board with bounded cloth clearance',board,keys)
for n in names:
 o=bpy.data.objects[n];o.data=o.data.copy();o.shape_key_clear();o.matrix_basis=Matrix.Identity(4);o.shape_key_add(name='Basis');kk={}
 for i,world in enumerate(anchor_samples[n]):
  key=o.shape_key_add(name=f'half{i:03}');local=[turn.matrix_world.inverted()@(p+(offsets[i] if j>=2 else Vector())) for j,p in enumerate(world)]
  for p,v in zip(key.data,local):p.co=v
  t=i/2;kk[(f'key_blocks["{key.name}"].value',0)]=[t-.5,0.,t,1.,t+.5,0.]
 ac.write_keys('Flexible leather endpoint clearance '+n,o.data.shape_keys,kk)
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'clearance_candidate.blend'),compress=True);write('clearance_receipt.json',{'candidate':'clearance_candidate.blend','candidate_sha256':sha(O/'clearance_candidate.blend'),'source':source.relative_to(R).as_posix(),'source_sha256':sha(source),'samples':rows,'maximum_board_translation_m':max(r['length_m'] for r in rows),'scope':'Bounded40mm board-only fitting to actual frozen cloth and equipped surfaces, with flexible strap endpoints. All body/hand/cloth motion unchanged.'});print('BOARD_CLEARANCE_SAVED',max(r['length_m'] for r in rows),flush=True)
