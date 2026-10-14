"""Reopened native body, normal hands, cloth replay and actual equipped surfaces."""
import bpy,sys,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/tools'));sys.path.insert(0,str(R/'art/varangian/review_tools/axe_overhead_r1'));from grip_proxy import displayed_hand
import grip_enclosure as ge
p=read('fit_receipt.json') if (O/'fit_receipt.json').exists() else read('axe_physics.json');C=O/p['candidate'];assert sha(C)==p['candidate_sha256'];b=read('build_receipt.json');protected=np.load(O/'protected_source.npz');names=list(protected['names']);basis=protected['basis'];poses=protected['pose'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects[RIG];turn=bpy.data.objects[TURN];turn.rotation_euler.z=0;board=bpy.data.objects[BOARD];axe=bpy.data.objects[AXE]
sources=__import__('json').loads((H/'SOURCES.json').read_text())
for n,d in sources['files'].items():assert sha(R/n)==d,n
hands=b['normal_local_hands'];left=[n for n in hands if n.endswith('_l')];bodyerror=0;handerror=0;wrist_error=0;clotherror=0;sc.frame_set(0);bpy.context.view_layer.update()
assert [o.name for o in sc.objects if o.type=='MESH' and not o.hide_render and ('axe_Weapon' in o.name or o.name=='Protected old source axe (unused)')]==[AXE]
with displayed_hand(bpy.data.objects['Male_Peasant_Arms']) as (proxy,coverage):grip=ge.check_enclosure(rig,proxy,axe,grip_center_local_m=(0,0,0),shaft_axis_local=(0,0,1),grip_half_span_m=.07)
for i in range(325):
 sc.frame_set(i//2,subframe=(i%2)/2);bpy.context.view_layer.update()
 for j,n in enumerate(names):
  if n not in hands:bodyerror=max(bodyerror,error(rig.pose.bones[n].matrix,Matrix(poses[i,j])))
 for n in left:handerror=max(handerror,error(rig.pose.bones[n].matrix_basis,Matrix(hands[n])))
 expected=Matrix(basis[i,names.index('hand_r')])@Matrix(basis[0,names.index('hand_r')]).inverted()@Matrix(hands['hand_r']);wrist_error=max(wrist_error,error(rig.pose.bones['hand_r'].matrix_basis,expected))
 if i%2==0:
  o=bpy.data.objects[CAPE];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();v=np.array([e.matrix_world@v.co for v in me.vertices]);e.to_mesh_clear();assert v.shape==protected['cloth'][i//2].shape;clotherror=max(clotherror,float(np.max(np.abs(v-protected['cloth'][i//2]))))
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);m=np.array(e.matrix_world);v=v@m[:3,:3].T+m[:3,3];t=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3);e.to_mesh_clear();return {'v':v,'t':t,'lo':v.min(0),'hi':v.max(0),'tree':None}
def overlap(a,b):
 if np.any(a['hi']<b['lo']) or np.any(b['hi']<a['lo']):return 0
 for s in [a,b]:
  if s['tree'] is None:s['tree']=BVHTree.FromPolygons(s['v'].tolist(),s['t'].tolist(),all_triangles=True)
 return len(a['tree'].overlap(b['tree']))
targets=['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif'];rows=[];bounds={n:[1e9,-1e9,1e9,-1e9] for n in ['game','quarter','side']};views=[('game',45,30),('quarter',45,12),('side',90,10)]
for f in range(163):
 sc.frame_set(f);bpy.context.view_layer.update();surfaces={n:surface(bpy.data.objects[n]) for n in targets};a=surface(axe);s=surface(board);cape=surface(bpy.data.objects[CAPE]);row={'frame':f,'axe_min_z':float(a['lo'][2]),'board_min_z':float(s['lo'][2]),'axe_body_pairs':{n:overlap(a,x) for n,x in surfaces.items()},'board_body_pairs':{n:overlap(s,x) for n,x in surfaces.items()},'cloth_axe_pairs':overlap(cape,a),'cloth_board_pairs':overlap(cape,s),'axe_board_pairs':overlap(a,s)};rows.append(row)
 points=[]
 for o in sc.objects:
  if o.type!='MESH' or o.hide_render or o.name=='Ground':continue
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
  if not len(e.data.vertices):continue
  points.extend(e.matrix_world@Vector(v) for v in e.bound_box)
 for name,yaw,elev in views:
  rot=Matrix.Rotation(math.radians(yaw),3,'Z');up=Vector((0,math.sin(math.radians(elev)),math.cos(math.radians(elev))));v=bounds[name]
  for point in points:
   q=rot@point;x=q.x;y=q.dot(up);v[0]=min(v[0],x);v[1]=max(v[1],x);v[2]=min(v[2],y);v[3]=max(v[3],y)
 if f%20==0:write('check_progress.json',{'frame':f,'row':row});print('EQUIPPED_FALL_CHECK',f,row,flush=True)
framing={}
for name,yaw,elev in views:
 lo,hi,bottom,top=bounds[name];up=Vector((0,math.sin(math.radians(elev)),math.cos(math.radians(elev))));framing[name]={'focus':list(Vector(((lo+hi)/2,0,0))+up*((bottom+top)/2)),'ortho_scale':max(2.9,top-bottom+.2,hi-lo+.2),'angle':yaw,'elevation':elev}
scale=max(v['ortho_scale'] for v in framing.values())
for v in framing.values():v['ortho_scale']=scale
hard=[]
if not grip['passes_enclosure_gate']:hard.append('Initial actual axe enclosure fails')
if max(bodyerror,handerror,wrist_error,clotherror)>3e-6:hard.append('Protected body/normal hand/cloth replay mismatch')
if min(r['axe_min_z'] for r in rows)<-.008:hard.append('Axe floor penetration')
if min(r['board_min_z'] for r in rows)<-.008:hard.append('Board floor penetration')
for row in rows:
 for key in ['axe_board_pairs','cloth_board_pairs','cloth_axe_pairs']:
  if row[key]:hard.append(f'{key} at{row["frame"]}:{row[key]}')
 for prop in ['axe','board']:
  for name,count in row[prop+'_body_pairs'].items():
   if count and name!='Male_Peasant_Arms':hard.append(f'{prop}/{name} surface crossing at{row["frame"]}:{count}')
x={'candidate_sha256':sha(C),'saved_body_half_frame_samples':325,'body_matrix_error':bodyerror,'normal_left_hand_basis_error':handerror,'right_wrist_delta_error':wrist_error,'connected_native_cloth_replay_error':clotherror,'initial_grip':grip,'initial_grip_coverage':coverage,'equipped_integer_samples':163,'actual_surfaces':rows,'framing':framing,'hard_failures':hard,'ready_for_visual':not hard,'limits':['Native surface intersections are not penetration depth, containment or continuous collision certificates. Contact versus crossing requires location/visual assessment.','Right hand intentionally releases at2; static original fingers and a physical free weapon do not constitute a muscular finger-opening simulation.','Approved source body/cloth are replayed; no new body ragdoll, clinical anatomy certificate or calibrated strap physics.','Current mask exposes212 original left wrist/hand vertices. Original deform weights/bind geometry preserved; normal left finger poses retained.','Cloak source retains previously disclosed neckline/body contact limits; new prop contacts are reported separately.','Self-checks, no independent or author review, export/install/game acceptance.']};write('native_checks.json',x);assert not hard,hard[:12];print('FALL_NATIVE_CHECK_READY',bodyerror,handerror,clotherror,flush=True)
