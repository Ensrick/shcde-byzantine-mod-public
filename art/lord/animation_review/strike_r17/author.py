"""Coupled native Lord attack trial. No limit expansion or independent grip roll.

The equipped guard is mandatory before keys. A failing entry/preflight writes
diagnostics and stops; no bad action is published as a corrected animation.
"""
from pathlib import Path
import bpy,bmesh,json,math,hashlib,sys,copy
import numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent;ART=ROOT.parents[2]
resumeRecord=json.loads((ROOT/'authoring_report.json').read_text()) if 'resume' in sys.argv else None
sys.path[:0]=[str(ROOT),str(ROOT.parent/'motion_safety_r16'),str(ART/'tools'),str(ROOT.parent),str(ROOT.parent/'fists_r8/aligned')]
import coupled,gear_kit as gk,anim_cookbook as ac,guard_attachment_bindings as bindings
import left_controls as lc,right_controls as rc
from guard import NativeGuard,MotionRejected,equipped_observation
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
SOURCE='a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511';sourcePath=bpy.data.filepath
assert sha(bpy.data.filepath)==SOURCE
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
scene.frame_set(96);bpy.context.view_layer.update();guard=NativeGuard(rig);guard.structural()
cal=json.loads((ROOT.parent/'strike_r15/targets_early_shoulder.json').read_text())['frames'][0]['arms']
models={s:coupled.Arm(rig,cal[s]['setup']) for s in 'lr'}
modules={'l':lc,'r':rc};base=np.r_[models['l'].base,models['r'].base];lo=np.r_[models['l'].lo,models['r'].lo];hi=np.r_[models['l'].hi,models['r'].hi]
weapon=bpy.data.objects['Lord_Drawn_Spathion'];sourceW=weapon.matrix_world.copy();sourceR=np.array(sourceW.to_3x3());sourceR/=np.linalg.norm(sourceR,axis=0)
sourceObjects={o.name:o.hide_viewport for o in bpy.data.objects if o.type=='MESH'}
skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso']
for o in [skin,torso]+[bpy.data.objects['Lord_Varangian_Bracer_'+s.upper()] for s in 'lr']:o.hide_viewport=False
sourceBasis={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
sourceModes={p.name:p.rotation_mode for p in rig.pose.bones}
sourceCape=bpy.data.objects['Lord_R43_Settled_Cape'];capeW=sourceCape.matrix_world.copy()
sourceChest=rig.pose.bones['spine_03'].matrix.copy()
for o in [rig,weapon,sourceCape]:
 if o.animation_data and o.animation_data.action:
  o.animation_data.action.use_fake_user=True;o.animation_data.action=None

def mapped(p):return np.array(bindings.forward_height(Vector(p)))
RW=np.array(rig.matrix_world)
def physical(hand,s):
 H=RW@hand;p=np.array(cal[s]['palm_hand_local_m']);point=H[:3,:3]@p+H[:3,3]
 cols=np.column_stack([mapped(point+H[:3,i]*.005)-mapped(point-H[:3,i]*.005) for i in range(3)])
 u,_,vt=np.linalg.svd(cols);Q=u@vt
 return mapped(point),Q,H
sourceHands={s:physical(np.array(rig.pose.bones['hand_'+s].matrix),s) for s in 'lr'}
sockets={s:np.array(sourceW.inverted()@Vector(sourceHands[s][0])) for s in 'lr'}
channelLimits={}
sourceWidths={}
for s in 'lr':
 H=sourceHands[s][2];p=np.array(cal[s]['palm_hand_local_m']);axis=np.array(cal[s]['palm_axes']['width_hand_local']);p0=H[:3,:3]@p+H[:3,3];d=H[:3,:3]@axis*.005
 width=mapped(p0+d)-mapped(p0-d);width/=np.linalg.norm(width);sourceWidths[s]=width.copy()
 a=math.degrees(math.acos(np.clip(width@sourceR[:,2],-1,1)));channelLimits[s]=min(a,180-a)+2

for s,m in models.items():
 test=m.fk(m.base)['HandDriver'];error=np.max(np.abs(test-np.array(rig.pose.bones[cal[s]['setup']['names']['HandDriver']].matrix)))
 assert error<2e-5,('Native FK calibration mismatch',s,float(error))

vertices,triangles=gk.world_mesh(skin);regions={}
for s in 'lr':
 groups={g.index:g.name for g in skin.vertex_groups};bone=rig.data.bones['upperarm_'+s];end=rig.data.bones['lowerarm_'+s].head_local;axis=end-bone.head_local
 t=np.array([(rig.matrix_world.inverted()@skin.matrix_world@v.co-bone.head_local).dot(axis)/axis.length_squared for v in skin.data.vertices])
 masks={}
 for name in ('upper_arm','forearm','hand'):
  def relevant(n):
   if name=='upper_arm':return n=='upperarm_'+s
   if name=='forearm':return n in ('lowerarm_'+s,'LORD_R7_TwistSkin' if s=='l' else 'LORD_R8_R_TwistSkin')
   return n=='hand_'+s or (n.endswith('_'+s) and any(n.startswith(k+'_') for k in ('thumb','index','middle','ring','pinky')))
  ids={i for i,n in groups.items() if relevant(n)};mask=np.array([sum(w.weight for w in v.groups if w.group in ids)>.6 for v in skin.data.vertices])
  if name=='upper_arm':mask &= t>.3
  masks[name]=triangles[np.all(mask[triangles],axis=1)];assert len(masks[name])>20,(s,name,len(masks[name]))
 regions[s]=masks

# An exact rest-aware linear skin guide for the upper-arm garment. This is
# measured against actual evaluated source vertices before being used. The
# final acceptance still uses Blender's real equipped geometry.
guideIds=np.unique(np.concatenate([regions[s]['upper_arm'].ravel() for s in 'lr']))
# The protected scene corrects donor bind coordinates before its Armature
# modifier. Read that evaluated prefix rather than the uncorrected mesh data.
modifierStates=[m.show_viewport for m in skin.modifiers]
armatureIndex=next(i for i,m in enumerate(skin.modifiers) if m.type=='ARMATURE')
try:
 for m in list(skin.modifiers)[armatureIndex:]:m.show_viewport=False
 bpy.context.view_layer.update()
 obj=skin.evaluated_get(bpy.context.evaluated_depsgraph_get());prefix=obj.to_mesh()
 assert len(prefix.vertices)==len(skin.data.vertices),'Bind prefix changed vertex correspondence'
 restPoints=np.array([(rig.matrix_world.inverted()@skin.matrix_world@prefix.vertices[int(i)].co)[:] for i in guideIds])
 obj.to_mesh_clear()
finally:
 for m,state in zip(skin.modifiers,modifierStates):m.show_viewport=state
 bpy.context.view_layer.update()
restPoints=np.column_stack([restPoints,np.ones(len(restPoints))]);skinFields={};totals=np.zeros(len(guideIds))
for group in skin.vertex_groups:
 if group.name not in rig.data.bones or not rig.data.bones[group.name].use_deform:continue
 weights=np.array([sum(w.weight for w in skin.data.vertices[int(i)].groups if w.group==group.index) for i in guideIds])
 if not np.any(weights):continue
 totals+=weights;skinFields[group.name]=(restPoints@np.array(rig.data.bones[group.name].matrix_local.inverted()).T)*weights[:,None]
assert np.all(totals>.99),'Upper-arm source weights must be nonempty/normalized'
skinFields={n:v/totals[:,None] for n,v in skinFields.items()}
staticSkin={}
def skin_guide(hands):
 dynamic={}
 for s in 'lr':
  M=hands[s][3]
  dynamic.update({'upperarm_'+s:M['UpperDriver'],'lowerarm_'+s:M['LowerDriver'],'hand_'+s:M['HandDriver'],cal[s]['setup']['names']['TwistSkin']:M['TwistDriver']})
 result=np.zeros((len(guideIds),4))
 for n,coeff in skinFields.items():result+=coeff@(dynamic[n] if n in dynamic else staticSkin[n]).T
 result=result@RW.T
 result[:,2]+=bindings.DELTA*np.clip((result[:,2]-bindings.FLOOR)/(bindings.NECK-bindings.FLOOR),0,1)
 return result[:,:3]

def hull(vertices):
 mesh=bmesh.new();vs=[mesh.verts.new(tuple(v)) for v in vertices];bmesh.ops.convex_hull(mesh,input=vs,use_existing_faces=False);mesh.normal_update()
 mesh.verts.ensure_lookup_table();mesh.verts.index_update();v=np.array([v.co[:] for v in mesh.verts]);polys=[[p.index for p in f.verts] for f in mesh.faces]
 assert all(len(e.link_faces)==2 for e in mesh.edges if e.link_faces),'Torso containment hull must be closed'
 tree=BVHTree.FromPolygons(v.tolist(),polys)
 planes=[];center=vertices.mean(axis=0)
 for f in mesh.faces:
  n=np.array(f.normal);p=np.array(f.verts[0].co)
  if n@(p-center)<0:n=-n
  planes.append((n,float(n@p)))
 mesh.free();return tree,np.array([p[0] for p in planes]),np.array([p[1] for p in planes])

def observe(W):
 weapon.matrix_world=W;bpy.context.view_layer.update();tv,tt=gk.world_mesh(torso);tree=BVHTree.FromPolygons(tv.tolist(),tt.tolist(),all_triangles=True)
 if gk.world_bvh(weapon).overlap(tree):raise MotionRejected('Mace intersects actual torso armor')
 hullTree,normals,offsets=hull(tv);av,_=gk.world_mesh(skin);out={}
 for s in 'lr':
  H=rig.matrix_world@rig.pose.bones['hand_'+s].matrix;p=Vector(cal[s]['palm_hand_local_m']);point=bindings.forward_height(H@p)
  axis=Vector(cal[s]['palm_axes']['width_hand_local']).normalized()*.005;width=(bindings.forward_height(H@(p+axis))-bindings.forward_height(H@(p-axis))).normalized()
  d=W.col[2].to_3d().normalized();angle=math.degrees(width.angle(d));angle=min(angle,180-angle)
  current=physical(np.array(rig.pose.bones['hand_'+s].matrix),s)[1];target=np.array(W.to_3x3());target/=np.linalg.norm(target,axis=0);expected=target@sourceR.T@sourceHands[s][1]
  q=Matrix(expected.T@current).to_quaternion();localaxis=expected.T@np.array(d);v=np.array(q)[1:];component=float(v@localaxis);roll=math.degrees(2*math.atan2(component,q.w));roll=(roll+180)%360-180
  rr={}
  for name in ('upper_arm','forearm','hand','bracer'):
   if name=='bracer':v,t=gk.world_mesh(bpy.data.objects['Lord_Varangian_Bracer_'+s.upper()])
   else:v,t=av,regions[s][name]
   regiontree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);ids=np.unique(t)
   inside=np.all(v[ids]@normals.T-offsets < -1e-5,axis=1)
   rr[name]={'triangles':len(t),'visible_evaluated':True,'surface_pairs':len(regiontree.overlap(tree)),
             'containment_clear':not np.any(inside) and not regiontree.overlap(hullTree),
             'containment_method':'closed convex hull containing actual torso geometry, conservative surface and vertex test'}
  out[s]={'profiles':modules[s].measure(rig,cal[s]['setup']),'grip_roll_delta_deg':roll,'palm_error_mm':(point-W@Vector(sockets[s])).length*1000,
          'shaft_channel_deg':angle,'source_channel_limit_deg':channelLimits[s],'regions':rr}
 return out

def current(v):
 result={}
 for i,s in enumerate('lr'):
  M=models[s].fk(v[i*7:(i+1)*7]);result[s]=(*physical(M['HandDriver'],s),M)
 Q=result['r'][1]@sourceHands['r'][1].T@sourceR
 return result,Q,result['r'][0]-Q@sockets['r']

def solve(goal,axis,prior,previous,step=None):
 for m in models.values():m.refresh()
 for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
 left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized()
 out=np.array(left)
 _,hullNormals,hullOffsets=hull(gk.world_mesh(torso)[0])
 def residual(v):
  hands,Q,pos=current(v);closure=hands['l'][0]-(pos+Q@sockets['l']);leftTarget=Q@sourceR.T@sourceHands['l'][1]
  elbow=[];channel=[];leftCos=None
  for i,s in enumerate('lr'):
   M=hands[s][3];d=M['Elbow'][:3,3]-M['Shoulder'][:3,3]
   elbow.append(1600*max(0,-float(d@(out if s=='l' else -out))))
   for fraction in (.35,.6,.85):
    p=M['Shoulder'][:3,3]+fraction*d;p=mapped(RW[:3,:3]@p+RW[:3,3])
    clearance=float(np.max(hullNormals@p-hullOffsets))
    elbow.append(2200*max(0,.035-clearance))
   H=hands[s][2];p=np.array(cal[s]['palm_hand_local_m']);a=np.array(cal[s]['palm_axes']['width_hand_local']);point=H[:3,:3]@p+H[:3,3];width=mapped(point+H[:3,:3]@a*.005)-mapped(point-H[:3,:3]@a*.005);width/=np.linalg.norm(width)
   channel.extend(20000*(width-Q@sourceR.T@sourceWidths[s]))
   if s=='l':leftCos=float(width@Q[:,2])-float(sourceWidths[s]@sourceR[:,2])
  cloth=skin_guide(hands)
  # Three-coordinate dot products without spawning BLAS workers for every
  # finite-difference sample. Clearance has priority over the artistic targets.
  signed=np.max(np.einsum('ij,kj->ik',cloth,hullNormals,optimize=False)-hullOffsets,axis=1)
  clearance=100000*np.maximum(0,.015-signed)
  return np.r_[640000*closure,10000*(hands['r'][0]-goal),20000*(Q[:,2]-axis),180*(hands['l'][1]-leftTarget).ravel(),elbow,channel,clearance,2*(v-prior),.8*(v-previous),640000*leftCos]
 low,high=lo.copy(),hi.copy()
 if step is not None:low=np.maximum(low,previous-math.radians(step));high=np.minimum(high,previous+math.radians(step))
 v,c=coupled.fit_projected(residual,previous,low,high)
 for i,s in enumerate('lr'):models[s].apply(v[i*7:(i+1)*7])
 bpy.context.view_layer.update();hands,Q,pos=current(v);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos)
 return v,W,c

def protract(degrees):
 left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized();up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized()
 for s,sign in [('l',-1),('r',1)]:
  pb=rig.pose.bones['clavicle_'+s];pb.matrix_basis=sourceBasis[pb.name];bpy.context.view_layer.update();M=pb.matrix.copy();q=Quaternion(up,math.radians(degrees*sign))
  pb.matrix=Matrix.Translation(M.translation)@q.to_matrix().to_4x4()@Matrix.Translation(-M.translation)@M
 bpy.context.view_layer.update()

for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
predicted=skin_guide(current(base)[0]);actual=gk.world_mesh(skin)[0][guideIds]
skinError=float(np.max(np.linalg.norm(predicted-actual,axis=1)))
assert skinError<.0001,('Upper-arm linear skin guide does not match actual source geometry',skinError)
print('## Upper-arm skin guide calibrated max error mm',skinError*1000,flush=True)
report={'source_sha256':SOURCE,'skin_guide_source_max_error_m':skinError,'method':'Coupled complete native arm chains, original asymmetric grasp, sealed original limits; no independent shaft-roll guide','preflight':[],'approved':False,'saved_action':None}
valid=None
# Whole shoulder-girdle/hand-target adjustments, not arbitrary individual joints.
entries=[(resumeRecord['entry']['degrees'],resumeRecord['entry']['reach'])] if resumeRecord else [(12,.03),(20,.06),(28,.09)]
for degrees,reach in entries:
 for n,M in sourceBasis.items():rig.pose.bones[n].matrix_basis=M
 bpy.context.view_layer.update();protract(degrees)
 if resumeRecord:
  assert resumeRecord['source_sha256']==SOURCE
  v=np.array(resumeRecord['entry']['values']);W=Matrix(resumeRecord['entry']['weapon_world']);cost=0
  for i,s in enumerate('lr'):models[s].apply(v[i*7:(i+1)*7])
  bpy.context.view_layer.update()
 else:v,W,cost=solve(sourceHands['r'][0]+np.array([0,-reach,0]),sourceR[:,2],base,base)
 observation=observe(W)
 try:guard.structural();equipped_observation(observation)
 except MotionRejected as e:
  report['preflight'].append({'shoulder_protraction_deg':degrees,'forward_hand_target_m':reach,'cost':cost,'failure':str(e),'observation':observation})
 else:
  report['preflight'].append({'shoulder_protraction_deg':degrees,'forward_hand_target_m':reach,'cost':cost,'passed':True,'observation':observation});valid=(degrees,reach,v,W)
 print('## Coupled entry',degrees,report['preflight'][-1].get('failure','PASS'),flush=True)

if valid is None:
 report['status']='Guard rejected equipped entry. No attack keys authored; no limit bypass.'
 (ROOT/'authoring_report.json').write_text(json.dumps(report,indent=2))
 print('## Coupled preflight rejected; inspect actual equipment diagnostics before motion',flush=True)
else:
 report['status']='Equipped entry viable; complete motion authoring in progress'
 report['entry']={'degrees':valid[0],'reach':valid[1],'values':valid[2].tolist(),'weapon_world':[list(r) for r in valid[3]]}
 (ROOT/'authoring_report.json').write_text(json.dumps(report,indent=2))
 print('## Coupled equipped entry viable',flush=True)
 if 'motion' in sys.argv or 'resume' in sys.argv:
  prior=json.loads((ROOT/'body_prior.json').read_text());names=prior['names']
  entryV=valid[2].copy();entryW=valid[3].copy();entryHands=current(entryV)[0];entryRight=entryHands['r'][0].copy()
  entryBody=sourceBasis.copy();entryChest=rig.pose.bones['spine_03'].matrix.copy();entryAnchor=mapped(np.array(rig.matrix_world@entryChest.translation))
  entryQ=entryW.to_quaternion();pitchAxis=entryW.col[2].to_3d().normalized().cross(Vector((0,0,1))).normalized()
  startRelative=Vector(entryRight-entryAnchor);endRelative=Vector((.035,-.46,-.055))
  donor=json.loads((ART/'reference_workflow/renderer/output/kaykit_twohand_chop/joints.json').read_text())['samples']
  def donor_matrix(name,frame):
   for a,b in zip(donor,donor[1:]):
    if a['source_frame']<=frame<=b['source_frame']:
     u=(frame-a['source_frame'])/(b['source_frame']-a['source_frame']);A=Matrix(a['bones'][name]['matrix_world']);B=Matrix(b['bones'][name]['matrix_world'])
     return Matrix.LocRotScale(A.translation.lerp(B.translation,u),A.to_quaternion().slerp(B.to_quaternion(),u),A.to_scale().lerp(B.to_scale(),u))
   return Matrix(donor[-1]['bones'][name]['matrix_world'])
  donorStart=17.15;donorChest0=donor_matrix('chest',donorStart);donorHand0=donor_matrix('hand.r',donorStart)
  donorLocal0=donorChest0.inverted()@donorHand0.translation
  entryRelativeLocal=entryChest.to_quaternion().inverted()@startRelative
  sourceCapeCenter=bindings.forward_height(rig.matrix_world@sourceChest.translation)
  def s5(t):
   t=max(0,min(1,t));return t*t*t*(10+t*(-15+6*t))
  def body_at(t):
   f=8+36*t;i=min(int(f),43);u=f-i
   for n in names:
    A=Matrix(prior['rows'][i]['body'][n]);B=Matrix(prior['rows'][i+1]['body'][n])
    loc=A.translation.lerp(B.translation,u);q=A.to_quaternion().slerp(B.to_quaternion(),u);scale=A.to_scale().lerp(B.to_scale(),u)
    rig.pose.bones[n].matrix_basis=Matrix.LocRotScale(loc,q,scale)
   bpy.context.view_layer.update();protract(valid[0]+(35-valid[0])*s5(3*t))
  keys={};weaponKeys={};capeKeys={};samples=[];previous=guard.pose();vPrevious=entryV.copy();failed=None
  cached={row['frame']:row for row in resumeRecord['samples'] if not row.get('failure')} if resumeRecord else {}
  report['replayed_previously_checked_poses']=len(cached)
  def store(table,path,values,f):
   for i,value in enumerate(values):table.setdefault((path,i),[]).extend((float(f),float(value)))
  for f in range(145):
   descent=s5((f-8)/64) if f<=80 else 1-s5((f-80)/56)
   # Inspected failed pose showed torso drive before the weapon clears its
   # overhead passage. Keep the trunk upright until that clearance phase.
   body_at(s5((descent-.38)/.62))
   chest=rig.pose.bones['spine_03'].matrix.copy();bodyDelta=chest.to_quaternion()@entryChest.to_quaternion().inverted()
   recovery=max(0,min(1,(f-80)/56));extra=math.sin(math.pi*recovery) if f>80 else 0
   # Retain inspected donor chest-relative hand travel. The different cartoon
   # proportions are scaled; this remains an adaptation, not exact retargeting.
   donorFrame=donorStart+(29.4-donorStart)*descent if f<=80 else 29.4+(49-29.4)*s5(recovery)
   donorChest=donor_matrix('chest',donorFrame);donorHand=donor_matrix('hand.r',donorFrame)
   bridge=s5((f-120)/24)
   # The donor's asymmetric hand orientation rotated our rearward mace sideways.
   # Adapt its overhead-to-forward cut into our actual haft/vertical plane.
   Q=Quaternion(pitchAxis,math.radians(190*descent))@entryQ
   anchor=bindings.forward_height(rig.matrix_world@chest.translation)
   displacement=(donorChest.inverted()@donorHand.translation-donorLocal0)*2.0
   relative=entryRelativeLocal+displacement*(1-bridge)
   goal=anchor+chest.to_quaternion()@relative
   axis=np.array(Q@Vector((0,0,1)));axis/=np.linalg.norm(axis)
   if f in cached:
    row=cached[f];v=np.array(row['values']);W=Matrix(row['weapon_world']);cost=row['cost']
    for m in models.values():m.refresh()
    for i,s in enumerate('lr'):models[s].apply(v[i*7:(i+1)*7])
    bpy.context.view_layer.update()
   else:v,W,cost=solve(np.array(goal),axis,entryV,vPrevious,step=8)
   if f==144:
    for i,s in enumerate('lr'):models[s].apply(entryV[i*7:(i+1)*7])
    bpy.context.view_layer.update();v=entryV.copy();W=entryW.copy()
   observation=observe(W)
   row={'frame':f,'descent_phase':descent,'recovery_phase':recovery,'cost':cost,'values':v.tolist(),'weapon_world':[list(r) for r in W],'observation':observation}
   try:
    currentGuard=guard.structural(None if f==0 else previous,1)
    equipped_observation(observation)
    for s,m in models.items():
     predicted=m.fk(v[(0 if s=='l' else 7):(7 if s=='l' else 14)])['HandDriver']
     actual=np.array(rig.pose.bones[cal[s]['setup']['names']['HandDriver']].matrix)
     assert np.max(np.abs(predicted-actual))<2e-5,('FK/native mismatch',f,s)
   except (MotionRejected,AssertionError) as e:
    row['failure']=str(e);samples.append(row);failed=str(e);print('## Coupled motion rejected',f,failed,flush=True);break
   samples.append(row);previous=currentGuard;vPrevious=v.copy();weapon.matrix_world=W
   for pb in rig.pose.bones:
    path=f'pose.bones["{pb.name}"]'
    store(keys,path+'.location',pb.location,f);store(keys,path+'.scale',pb.scale,f)
    prop='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler'
    store(keys,path+'.'+prop,getattr(pb,prop),f)
   store(weaponKeys,'location',W.translation,f);store(weaponKeys,'rotation_quaternion',W.to_quaternion(),f);store(weaponKeys,'scale',W.to_scale(),f)
   delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted();center=bindings.forward_height(rig.matrix_world@chest.translation)
   capeMatrix=Matrix.Translation(center)@delta.to_matrix().to_4x4()@Matrix.Translation(-sourceCapeCenter)@capeW
   store(capeKeys,'location',capeMatrix.translation,f);store(capeKeys,'rotation_quaternion',capeMatrix.to_quaternion(),f);store(capeKeys,'scale',capeMatrix.to_scale(),f)
   if f%8==0:print('## Coupled motion accepted key',f,'roll',round(observation['l']['grip_roll_delta_deg'],2),'palm mm',round(observation['l']['palm_error_mm'],3),flush=True)
   if f%8==0:
    report.update(status='in_progress',samples=samples,last_valid_frame=f)
    (ROOT/'authoring_report.json').write_text(json.dumps(report,indent=2))
  report.update(samples=samples,last_valid_frame=samples[-2]['frame'] if failed and len(samples)>1 else samples[-1]['frame'],complete_authored_cycle=failed is None,failure=failed)
  if failed is None:
   impact=[row for row in samples if row['frame']<=80 and row['descent_phase']>.85]
   down=min(row['weapon_world'][2][2] for row in impact)
   report['semantic_check']={'impact_min_shaft_z':down,'required_max_shaft_z':-.2,'scope':'A held or raised mace passing contact checks is not a downstroke.'}
   if down>=-.2:
    failed='Mace did not descend into a strike: physical contact checks alone are insufficient'
    report.update(complete_authored_cycle=False,failure=failed)
  if failed is None:
   action=ac.write_keys('Lord_R17_Coupled_Overhead_Attack_with_Recovery',rig,keys)
   weapon.rotation_mode='QUATERNION';ac.write_keys('Lord_R17_Mace_Attack_with_Recovery',weapon,weaponKeys)
   sourceCape.rotation_mode='QUATERNION';ac.write_keys('Lord_R17_Cape_Transport_Not_Cloth_Sim',sourceCape,capeKeys)
   for n,visibility in sourceObjects.items():bpy.data.objects[n].hide_viewport=visibility
   scene.frame_start=0;scene.frame_end=144;scene.render.fps=30;scene.frame_set(0);bpy.context.view_layer.update()
   bpy.context.preferences.filepaths.save_version=0;out=ROOT/'Lord_R17_Coupled_Attack_UNAPPROVED.blend'
   bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
   report.update(saved_action=action.name,candidate_sha256=sha(out),status='Authored complete cycle; independent saved-scene/intermediate and visual checks pending',scope='Complete overhead attack/backstep and return to adjusted overhead guard. Original meshes/materials/fists/limits preserved. No game deployment. Cape transported, not rebaked physics. Trunk/leg prior is local adaptation, not exact full human retarget.')
  else:report['status']='Guard rejected motion before keying; no new animation scene saved'
  (ROOT/'authoring_report.json').write_text(json.dumps(report,indent=2))
assert sha(sourcePath)==SOURCE
