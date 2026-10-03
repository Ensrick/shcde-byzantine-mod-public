"""Bounded aim edits and exact approved death tracks on the current model."""
import bpy,sys,json,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'plume_motion_r3')]
from motion_common import Motion,b1,cc,ac,smooth
import preserve
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((UNIT/'plume_motion_r3/final_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256']
before=preserve.manifest();m=Motion();pairs=dict(r['pairs']);targets=json.loads((HERE/'aim_targets.json').read_text());reports={}
armnames=[n for chain in b1.ARMS.values() for n in chain]
for label,variant in targets['variants'].items():
 pose={n:(Quaternion(q),Vector(l)) for n,(q,l) in variant['pose'].items()};basis=Matrix(variant['prop_basis'])
 pair=m.write('FS_Hipfire_Aim_'+label.title()+'_Finish_R1',[pose],[basis]);pair['plume']=pairs['aim']['plume'];pair['plume_reuse']='Identical head/helmet/torso; only arms and held prop differ.';pairs['aim_'+label]=pair
 for source in ('rest_to_aim','aim_to_rest','ready_to_aim','aim_to_ready'):
  spec=r['pairs'][source];poses=[];mounts=[];rows=[];previous=None
  for frame in range(1,spec['range'][1]+1):
   a=m.sample(spec['body'],spec['prop'],frame);t=(frame-1)/(spec['range'][1]-1)
   # Preserve the approved broad lift first; pitch only after the elbows have
   # entered their final supported firing fit, then undo pitch before lowering.
   weight=smooth((t-.65)/.35) if source.endswith('_to_aim') else smooth((.35-t)/.35)
   if weight<1e-8:pose=a['pose'];report={'grips':a['grip_diagnostics'],'contacts':{}}
   else:
    axis=a['world'].to_3x3().col[2].normalized();side=axis.cross(Vector((0,0,1))).normalized();pivot=a['world']@((cc.GRIPS['r']+cc.GRIPS['l'])*.5 if variant['pivot']=='middle' else cc.GRIPS['r'])
    q=Quaternion(side,math.radians(variant['pitch_delta_deg']*weight));world=Matrix.Translation(pivot)@q.to_matrix().to_4x4()@Matrix.Translation(-pivot)@a['world']
    palms={s:Quaternion(side,math.radians(variant['pitch_delta_deg']*weight*variant['palm_fraction'])).to_matrix()@a['palms'][s] for s in 'lr'}
    pose,report=m.arms(a['pose'],world,palms,a['poles'],a['refs'],previous,limit=20.)
    assert pose is not None,(label,source,frame,report)
    assert not any(report['contacts'].values()),(label,source,frame,report['contacts'])
   assert max(g['grip_error_mm'] for g in report['grips'].values())<.02
   assert all(pose[n]==a['pose'][n] for n in pose if n not in armnames),('Non-arm pose changed',source,frame)
   poses.append(pose);mounts.append(m.prop.matrix_basis.copy());rows.append({'frame':frame,'weight':weight,'report':report})
   previous={s:{n:m.rig.pose.bones[n+'_'+s].matrix.to_3x3().normalized().copy() for n in ('upperarm','lowerarm')} for s in 'lr'}
  name=source.replace('aim','aim_'+label);pair=m.write('FS_Finish_'+name.title()+'_R1',poses,mounts,spec['fps']);pair['plume']=spec['plume'];pair['plume_reuse']='Head/helmet/torso/lower body exactly equal to source at every key.';pairs[name]=pair;reports[name]=rows
  print('BOUNDED AIM JOIN',name,flush=True)
# Append only the approved tracks and dropped-device/arrow/blood objects. The
# imported dependency rig is discarded; the original bind and live body stay.
deaths={}
for kind in ('arrow','forward'):
 receipt=json.loads((UNIT/'death_candidate/r2'/(kind+'_receipt.json')).read_text());path=Path(receipt['candidate']);assert sha(path)==receipt['candidate_sha256']
 oldobjs=set(bpy.data.objects);want=[receipt['objects'][key] for key in ('drop','blood','arrow') if receipt['objects'].get(key)]
 keys=('body','held','drop')
 with bpy.data.libraries.load(str(path),link=False) as (src,dst):
  dst.actions=[receipt['actions'][key] for key in keys];dst.objects=want
 acts=dict(zip(keys,dst.actions));objs={key:next((o for o in dst.objects if o.name.split('.')[0]==receipt['objects'].get(key)),None) for key in ('drop','blood','arrow')}
 for key,action in acts.items():action.name='FS_Finish_Death_'+kind.title()+'_'+key.title()+'_R1';action.use_fake_user=True
 for key,obj in objs.items():
  if obj is None:continue
  obj.name='FS_Finish_Death_'+kind+'_'+key
  if not obj.users_collection:bpy.context.scene.collection.objects.link(obj)
  if obj.parent and obj.parent.type=='ARMATURE':obj.parent=m.rig
  for mod in obj.modifiers:
   if mod.type=='ARMATURE':mod.object=m.rig
  obj.hide_render=True;obj.hide_viewport=True
 selected=set(o for o in objs.values() if o)
 for obj in list(set(bpy.data.objects)-oldobjs-selected):bpy.data.objects.remove(obj,do_unlink=True)
 ac.play(objs['drop'],acts['drop'])
 deaths[kind]={'body':acts['body'].name,'prop':acts['held'].name,'drop_action':acts['drop'].name,'objects':{key:obj.name if obj else None for key,obj in objs.items()},'range':[1,90],'fps':30,'source':str(path),'source_sha256':receipt['candidate_sha256'],'release':receipt['release'],'blood_from':receipt['blood']['visible_from'],'source_range':receipt['range'],'trim':'Source 1–90 retained for all tracks; terminal preview hold 91–120 omitted, final corpse and blood retained.'}
 print('APPENDED APPROVED DEATH',kind,flush=True)
after=preserve.manifest()
for key in before:assert all(after[key].get(n)==v for n,v in before[key].items()),('Protected source changed',key)
bpy.context.scene['FS_Finish_Pairs_R1']=json.dumps(pairs);bpy.context.scene['FS_Finish_Deaths_R1']=json.dumps(deaths)
pair=pairs['rest'];ac.play(m.rig,bpy.data.actions[pair['body']]);ac.play(m.prop,bpy.data.actions[pair['prop']]);ac.play(bpy.data.objects['IB_Helmet10_plume'].data.shape_keys,bpy.data.actions[pair['plume']]);m.scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0;path=HERE/'fire_siphoner_finish_motion_r1.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
(HERE/'motion_receipt.json').write_text(json.dumps({'source':r['candidate'],'source_sha256':r['candidate_sha256'],'candidate':str(path),'candidate_sha256':sha(path),'pairs':pairs,'deaths':deaths,'preserved':{key:len(values) for key,values in before.items()},'aim_reports':reports,'installed':False,'phase':'Aiming/death consolidation; final death plume pending'},indent=2))
assert sha(r['candidate'])==r['candidate_sha256'];print('CURRENT MODEL FINISH MOTION SAVED',flush=True)
