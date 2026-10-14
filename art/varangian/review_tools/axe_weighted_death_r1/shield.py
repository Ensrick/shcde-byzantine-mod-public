"""One-way board fitting about the actual fitted forearm band, no body forces."""
import bpy,sys,math,itertools,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Euler
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
b=read('build_receipt.json');assert sha(O/b['body'])==b['body_sha256'];assert not (O/'body_shield.blend').exists()
bpy.ops.wm.open_mainfile(filepath=str(O/b['body']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects[RIG];turn=bpy.data.objects[TURN];board=bpy.data.objects[BOARD];sc.frame_set(0);bpy.context.view_layer.update();initial_arm=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;initial_board=board.matrix_world.copy();relative=initial_arm.to_quaternion().inverted()@initial_board.to_quaternion();scale=initial_board.to_scale();pivot=Vector(b['pivot_board_local']);arm_pivot=Vector(b['pivot_forearm_local'])
def mesh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);m=np.array(e.matrix_world);v=v@m[:3,:3].T+m[:3,3];tr=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',tr);tr=tr.reshape(-1,3);e.to_mesh_clear();return v,tr
vertices=np.array([p.co[:] for p in board.data.vertices]);triangles=[tuple(p.vertices) for p in board.data.polygons];_,vectors=np.linalg.eigh(np.cov(vertices.T));normal=Vector(vectors[:,0]);scaled=vertices*np.array(scale);keys={};bandkeys={};previous=None;bandprevious=None;last=(0.,0.,0.);rows=[];matrices=[];bands=[]
band=bpy.data.objects['Left shield | fitted forearm band'];initial_band=band.matrix_world.copy();connectors={}
for sign in [-1,1]:
 o=bpy.data.objects['Left shield | forearm anchor '+str(sign)];world=[o.matrix_world@p.co for p in o.data.vertices];connectors[o.name]={'starts':[initial_band.inverted()@p for p in world[:2]],'ends':[initial_board.inverted()@p for p in world[2:]]}
names=['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif']
grid=list(itertools.product(range(-75,76,15),repeat=3));failures=[]
for i in range(325):
 t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();arm=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;u=min(1,max(0,(t-2)/18));slide=Vector((0,.35*rig.pose.bones['lowerarm_l'].length*u*u*(3-2*u),0));target=arm@(arm_pivot+slide);follow=arm.to_quaternion()@relative
 surfaces=[]
 for name in names:
  v,tr=mesh(bpy.data.objects[name]);assert len(v) and len(tr);surfaces.append({'name':name,'v':v,'t':tr,'lo':v.min(0),'hi':v.max(0),'tree':None})
 def candidate(angles):
  q=follow@Euler(tuple(math.radians(a) for a in angles),'XYZ').to_quaternion();m=Matrix.LocRotScale(Vector(),q,scale);m.translation=target-m@pivot;v=scaled@np.array(q.to_matrix()).T+np.array(m.translation);lo=v.min(0);hi=v.max(0)
  if lo[2]<.002:return None
  tilt=math.acos(min(1,abs((q@normal).z)));delta=sum(math.radians(a-c)**2 for a,c in zip(angles,last));weight=max(0,min(1,(t-2)/15));settle=max(0,min(1,(t-48)/24));cost=.9*weight*tilt**2+2*v[:,2].mean()+2*delta+10*settle*max(0,float(lo[2])-.02)
  # The actual first pass got trapped at31, requiring a39deg half-frame jump.
  # Prepare the known later clear board orientation earlier; body never changes.
  if 18<=t<=34:
   u=min(1,max(0,(t-18)/13));u=u*u*(3-2*u);goal=tuple(a+(b-a)*u for a,b in zip((-63,12,-9),(-30,-45,-15)));cost+=8*sum(math.radians(a-b)**2 for a,b in zip(angles,goal))
  return cost,m,v,lo,hi,angles,tilt
 def valid(c):
  if c is None:return False
  _,m,v,lo,hi,_,_=c;tree=None
  for s in surfaces:
   if np.any(hi<s['lo']) or np.any(s['hi']<lo):continue
   if tree is None:tree=BVHTree.FromPolygons(v.tolist(),triangles,all_triangles=False)
   if s['tree'] is None:s['tree']=BVHTree.FromPolygons(s['v'].tolist(),s['t'].tolist(),all_triangles=True)
   if tree.overlap(s['tree']):return False
  return True
 if t<=2:
  best=candidate((0,0,0));assert valid(best),('Initial unchanged fit',t)
 else:
  neighbors=[tuple(max(-75,min(75,a+s)) for a,s in zip(last,delta)) for delta in itertools.product((-3,0,3),repeat=3)];options=sorted([c for c in (candidate(a) for a in [last]+neighbors) if c is not None],key=lambda c:c[0]);best=next((c for c in options if valid(c)),None)
  if best is None:
   options=sorted([c for c in (candidate(a) for a in grid) if c is not None],key=lambda c:c[0]);best=next((c for c in options if valid(c)),None)
   if best:failures.append({'frame':t,'fallback_from':last,'fallback_to':best[5]})
 if best is None:
  write('shield_no_fit.json',{'frame':t,'prior_fits':rows,'pivot':list(target),'actual_body_surfaces':[s['name'] for s in surfaces]});raise RuntimeError('No bounded board/forearm fit')
 _,m,v,lo,hi,angles,tilt=best;jump=max(abs(a-c) for a,c in zip(angles,last));last=angles;matrices.append(mat(m));bandm=arm@Matrix.Translation(slide)@Matrix(b['band_forearm_mount']);bands.append(mat(bandm))
 for dest,world,prevname in [(keys,m,'board'),(bandkeys,bandm,'band')]:
  local=turn.matrix_world.inverted()@world;l,q,s=local.decompose();q.make_compatible((previous if prevname=='board' else bandprevious) or q)
  if prevname=='board':previous=q.copy()
  else:bandprevious=q.copy()
  for path,vals in [('location',l),('rotation_quaternion',q),('scale',s)]:
   for k,value in enumerate(vals):dest.setdefault((path,k),[]).extend([t,float(value)])
 rows.append({'frame':t,'angles_deg':angles,'local_component_step_deg':jump,'shield_min_z':float(lo[2]),'plane_tilt_deg':math.degrees(tilt),'pivot_error_m':(m@pivot-target).length,'body_surface_pairs':0})
 if i%20==0:write('shield_progress.json',{'frame':t,'angles':angles,'fallbacks':failures});print('PASSIVE_BOARD',t,angles,float(lo[2]),flush=True)
board.rotation_mode='QUATERNION';ac.write_keys('Axe fall passive forearm board',board,keys)
band.animation_data_clear();band.parent=turn;band.parent_type='OBJECT';band.parent_bone='';band.matrix_parent_inverse=Matrix.Identity(4);band.rotation_mode='QUATERNION';ac.write_keys('Axe fall band follows actual forearm',band,bandkeys)
spans=[]
for name,ends in connectors.items():
 o=bpy.data.objects[name];o.data=o.data.copy();o.parent=turn;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4);o.shape_key_add(name='Basis');kk={}
 for f in range(163):
  bm=Matrix(bands[f*2]);sm=Matrix(matrices[f*2]);world=[bm@p for p in ends['starts']]+[sm@p for p in ends['ends']];key=o.shape_key_add(name=f'frame{f:03}');local=[turn.matrix_world.inverted()@p for p in world]
  for p,q in zip(key.data,local):p.co=q
  kk[(f'key_blocks["{key.name}"].value',0)]=[f-1,0.,f,1.,f+1,0.];spans.append({'frame':f,'part':name,'span_m':max((world[0]-world[3]).length,(world[1]-world[2]).length)})
 ac.write_keys('Axe fall flexible leather board attachment '+name,o.data.shape_keys,kk)
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'body_shield.blend'),compress=True)
write('shield_receipt.json',{'candidate':'body_shield.blend','sha256':sha(O/'body_shield.blend'),'input_sha256':b['body_sha256'],'samples':rows,'fallbacks':failures,'connector_spans':spans,'maximum_connector_span_m':max(x['span_m'] for x in spans),'limits':['One-way bounded75deg artist strap pivot with9cm maximum native forearm slide, no calibrated leather simulation or force feedback.','Actual board/floor and listed body triangle surfaces checked at325 half frames; hardware/cloth and saved interpolation checked separately.','Current left fist geometry/basis unchanged; after release the hand may separate from the handle while band and flexible connectors retain the shield.']})
print('PASSIVE_BOARD_READY',len(rows),len(failures),flush=True)
