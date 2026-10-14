"""Retain approved passive board choreography, current fit at the live grip."""
import bpy,sys,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
b=read('build_receipt.json');assert sha(O/b['body'])==b['body_sha256'];assert not (O/'body_shield.blend').exists();source=np.load(O/'protected_source.npz')
bpy.ops.wm.open_mainfile(filepath=str(O/b['body']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects[RIG];turn=bpy.data.objects[TURN];board=bpy.data.objects[BOARD];sc.frame_set(0);bpy.context.view_layer.update();band=bpy.data.objects['Left shield | fitted forearm band'];initial_band=band.matrix_world.copy();initial_board=board.matrix_world.copy();connections={}
for sign in [-1,1]:
 o=bpy.data.objects['Left shield | forearm anchor '+str(sign)];world=[o.matrix_world@v.co for v in o.data.vertices];connections[o.name]={'start':[initial_band.inverted()@p for p in world[:2]],'end':[initial_board.inverted()@p for p in world[2:]]}
keys={};bandkeys={};previous={};rows=[];matrices=[];bands=[]
for i in range(325):
 t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();arm=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;held=arm@Matrix(b['mounts']['shield']);approved=Matrix(source['shield'][i]);u=max(0,min(1,(t-2)/10));u=u*u*(3-2*u);l0,q0,s0=held.decompose();l1,q1,s1=approved.decompose();m=Matrix.LocRotScale(l0.lerp(l1,u),q0.slerp(q1,u),s0.lerp(s1,u));slideu=max(0,min(1,(t-2)/18));slideu=slideu*slideu*(3-2*slideu);bandm=arm@Matrix.Translation((0,.35*rig.pose.bones['lowerarm_l'].length*slideu,0))@Matrix(b['band_forearm_mount']);matrices.append(mat(m));bands.append(mat(bandm))
 for name,dest,world in [('board',keys,m),('band',bandkeys,bandm)]:
  l,q,s=(turn.matrix_world.inverted()@world).decompose();q.make_compatible(previous.get(name,q));previous[name]=q.copy()
  for path,values in [('location',l),('rotation_quaternion',q),('scale',s)]:
   for j,v in enumerate(values):dest.setdefault((path,j),[]).extend([t,float(v)])
 rows.append({'frame':t,'approved_replay_weight':u,'approved_board_matrix_error':error(m,approved) if u==1 else None})
board.rotation_mode='QUATERNION';ac.write_keys('Approved R5 passive board with current initial grip',board,keys);band.animation_data_clear();band.parent=turn;band.parent_type='OBJECT';band.parent_bone='';band.matrix_parent_inverse=Matrix.Identity(4);band.rotation_mode='QUATERNION';ac.write_keys('Actual forearm band follows preserved arm',band,bandkeys);spans=[]
for name,c in connections.items():
 o=bpy.data.objects[name];o.data=o.data.copy();o.parent=turn;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4);o.shape_key_add(name='Basis');kk={}
 for f in range(163):
  bm=Matrix(bands[f*2]);sm=Matrix(matrices[f*2]);world=[bm@p for p in c['start']]+[sm@p for p in c['end']];key=o.shape_key_add(name=f'frame{f:03}')
  for v,p in zip(key.data,world):v.co=turn.matrix_world.inverted()@p
  kk[(f'key_blocks["{key.name}"].value',0)]=[f-1,0.,f,1.,f+1,0.];spans.append({'frame':f,'part':name,'span_m':max((world[0]-world[3]).length,(world[1]-world[2]).length)})
 ac.write_keys('Flexible leather to approved passive board '+name,o.data.shape_keys,kk)
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'body_shield.blend'),compress=True)
write('shield_receipt.json',{'candidate':'body_shield.blend','sha256':sha(O/'body_shield.blend'),'input_sha256':b['body_sha256'],'samples':rows,'connector_spans':spans,'maximum_connector_span_m':max(x['span_m'] for x in spans),'method':'Current exact forearm grip0..2. Smooth handoff2..12 to actual approved R5 passive shield trajectory, exact from12..162. Current forearm band and flexible board attachment retained, no hand deformation or body feedback.','limits':['Approved source itself has a fast shield roll around impact25..27; this replay retains that accepted motion, without the new fitter39deg jump at31.','Flexible leather connectors are an artist attachment approximation, not a calibrated cloth or strap simulation.','Actual saved contacts and full visual review still required.']});print('APPROVED_PASSIVE_REPLAY_READY',max(x['span_m'] for x in spans),flush=True)
