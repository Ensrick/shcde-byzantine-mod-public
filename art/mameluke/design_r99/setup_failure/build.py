"""Dense native keys and independent saved replay of the fitted scale rider."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
kind=next((x.split('=')[1] for x in sys.argv if x.startswith('kind=')),'idle')
x=a.prepare(kind);r,h,w,sh=[x[k] for k in ['r','h','w','sh']]
tag=next((z.split('=')[1] for z in sys.argv if z.startswith('tag=')),'v2')
assert tag.isalnum()
out=a.O/('Mameluke_R99_Scale_'+kind.title()+'_Saber_Review_'+tag+'.blend');out.parent.mkdir(parents=True,exist_ok=True);assert not out.exists()
samples=[];checks=[]
for i,f in enumerate(x['d']['phases']):
 a.pose(x,i);row=a.audit(x,i);checks.append(row)
 samples.append({'frame':float(f),'world':r.matrix_world.copy(),'rider':{b.name:b.matrix_basis.copy() for b in r.pose.bones},'horse_world':h.matrix_world.copy(),'horse':{b.name:b.matrix_basis.copy() for b in h.pose.bones},'saber':w.matrix_world.copy(),'shield':sh.matrix_world.copy(),'head':a.surface(bpy.data.objects[a.HEAD]),'torso':a.surface(bpy.data.objects[a.TORSO])})
 if (f-1)%24==0:print('## complete scale motion phase',kind,f,flush=True)
seams={k:a.err(samples[0][k],samples[-1][k]) for k in ['world','horse_world','saber','shield','head','torso']}
seams['rider_bases']=max(a.err(samples[0]['rider'][n],samples[-1]['rider'][n]) for n in samples[0]['rider'])
assert max(seams.values())<2e-5,seams
neck=checks[0]['actual_lower_neck_collar_distance_m']['maximum']
assert max(z['actual_lower_neck_collar_distance_m']['maximum'] for z in checks)-neck<.010,'New lower-neck separation exceeds 10mm source-relative bound'
for ob in [r,h,w,sh]:
 ob.animation_data_create();ob.animation_data.action=bpy.data.actions.new('Mameluke_R99_'+kind+'_'+ob.name);ob.animation_data.action.use_fake_user=True
previous={}
for z in samples:
 for ob,k in [(r,'world'),(h,'horse_world'),(w,'saber'),(sh,'shield')]:ob.matrix_world=z[k];a.key(ob,z['frame'],previous)
 for ob,k in [(r,'rider'),(h,'horse')]:
  for n,m in z[k].items():ob.pose.bones[n].matrix_basis=m;a.key(ob.pose.bones[n],z['frame'],previous)
for ob in [r,h,w,sh]:
 for fc in ob.animation_data.action.fcurves:
  for p in fc.keyframe_points:p.interpolation='LINEAR'
  fc.modifiers.new('CYCLES')
s=bpy.context.scene;s.frame_start=1;s.frame_end=int(x['d']['phases'][-1]);s.render.fps=40;s.render.fps_base=1
s['Mameluke_R99_scope']='Approved R97 scale appearance plus complete saved mounted motion; approved attentive torso/elbow delta transfer, original fingers and joint translations fixed, native neck/head fit retained under source rotation deltas.'
s['Mameluke_R99_action']=kind;s['Mameluke_R99_source_sha256']=a.S['scene_sha256'];s['Mameluke_R99_author_review']='pending'
a.frame(1);protected=a.verify_protected(x['before']);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=a.g.sha(out)
# Fresh reopen is independent of the procedural pose setter and its caches.
bpy.ops.wm.open_mainfile(filepath=str(out));x.update({k:bpy.data.objects[n] for k,n in [('r',a.ACTOR),('h',a.HORSE),('w',a.SWORD),('sh',a.SHIELD)]})
replay=[]
for i,z in enumerate(samples):
 a.frame(z['frame']);r,h,w,sh=[x[k] for k in ['r','h','w','sh']]
 row={'frame':z['frame'],'rider_basis_error':max(a.err(r.pose.bones[n].matrix_basis,m) for n,m in z['rider'].items()),'horse_basis_error':max(a.err(h.pose.bones[n].matrix_basis,m) for n,m in z['horse'].items()),'rider_world_error':a.err(r.matrix_world,z['world']),'horse_world_error':a.err(h.matrix_world,z['horse_world']),'saber_error':a.err(w.matrix_world,z['saber']),'shield_error':a.err(sh.matrix_world,z['shield']),'actual_head_surface_error_m':a.err(a.surface(bpy.data.objects[a.HEAD]),z['head']),'actual_torso_surface_error_m':a.err(a.surface(bpy.data.objects[a.TORSO]),z['torso'])}
 assert max(v for k,v in row.items() if k!='frame')<2e-5,row
 row['saved_audit']=a.audit(x,i);replay.append(row)
 if (z['frame']-1)%48==0:print('## reopened actual scale motion',kind,z['frame'],flush=True)
protected=a.verify_protected(x['before']);assert a.g.sha(a.S['scene'])==a.S['scene_sha256']
receipt={'scene':str(out),'scene_sha256':digest,'approved_scale_source_sha256':a.S['scene_sha256'],'motion_source':x['cap'][kind],'frames':[1,int(x['d']['phases'][-1])],'fps':40,'period_seconds':(float(x['d']['phases'][-1])-1)/40,'original_finger_bases_exact':40,'original_rig_rest_geometry_material_image_action_signatures':protected,'display_mapping':x['display'],'hidden_originals':x['hidden'],'relative_mounts':{n:[list(v) for v in m] for n,m in x['mounts'].items()},'loop_seams_m':seams,'captured_checks':checks,'reopened_checks':replay,'author_review':'pending','installed':False,'scope':'Saber loadout, approved ruddy/gold scale appearance; whole saved horse gait and approved attentive torso/elbow rotation deltas; original native constraints/fists and R93 neck seat protected. New moving walking garment copies use exact approved scale shaders; original objects hidden and preserved.'}
(H/(kind+'_scene_receipt.json')).write_text(json.dumps(receipt,indent=2))
print('## complete native scale saved/reopened',kind,digest,flush=True)
