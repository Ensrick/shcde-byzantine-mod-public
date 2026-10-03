"""Finish exact aim seams and append checked native death plume samples."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent
sys.path[:0]=[str(HERE),str(UNIT/'transition_cloth_r1'),str(UNIT/'plume_motion_r3')]
from motion_common import Motion,b1,ac,smooth
import preserve,finish_common
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'motion_receipt.json').read_text());c=json.loads((HERE/'death_cloth_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256'];assert c['complete'] and c['source_sha256']==r['candidate_sha256'];before=preserve.manifest();m=Motion();seams={}
for variant in ('low','high'):
 hold=r['pairs']['aim_'+variant];h=m.sample(hold['body'],hold['prop'],1)
 for label in ('rest_to_aim_'+variant,'ready_to_aim_'+variant):
  pair=r['pairs'][label];end=pair['range'][1];a=m.sample(pair['body'],pair['prop'],end);action=bpy.data.actions[pair['body']];bag=ac.channelbag(action)
  for chain in b1.ARMS.values():
   for n in chain:
    q=h['pose'][n][0].copy()
    if q.dot(a['pose'][n][0])<0:q.negate()
    for field,values in (('rotation_quaternion',q),('location',h['pose'][n][1])):
     for i,value in enumerate(values):
      fc=bag.fcurves.find(f'pose.bones["{n}"].{field}',index=i)
      if fc:
       key=next(k for k in fc.keyframe_points if abs(k.co.x-end)<.001);key.co.y=value;fc.update()
  seams[label]='Exact same six arm transforms as the saved held pose at the final key; source trunk/feet/head and fingers preserved.'
plume=bpy.data.objects['IB_Helmet10_plume'];keys=plume.data.shape_keys;native_ready=json.loads((UNIT/'plume_motion_r3/cloth_receipt.json').read_text())['clips']['ready'];canonical=np.load(native_ready['file'])['display'][0]
for label,clip in c['clips'].items():
 r['deaths'][label]['visibility_actions']={key:bpy.data.objects[name].animation_data.action.name for key,name in r['deaths'][label]['objects'].items() if name and key!='drop' and bpy.data.objects[name].animation_data and bpy.data.objects[name].animation_data.action}
 for name in r['deaths'][label]['visibility_actions'].values():bpy.data.actions[name].use_fake_user=True
 assert clip['passes_existing_limits'] and sha(clip['file'])==clip['sha256'];data=np.load(clip['file']);native=data['native'];array=data['display'].copy();delta=canonical-array[0];correction=float(np.linalg.norm(delta*70,axis=1).max()*1000);assert correction<25
 for i in range(min(12,len(array))):array[i]+=delta*(1-smooth(i/11))
 path=HERE/'native'/(label+'_final_display.npz');np.savez_compressed(path,native=native,display=array,base=data['base'],proxy_native=data['proxy_native'],terminal_settle_native=data['terminal_settle_native'])
 times=[]
 for i,co in enumerate(array):
  key=plume.shape_key_add(name=f'Finish {label} {i:03d}',from_mix=False);key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR';times.append(float(key.frame))
 action=ac.write_keys('FS_Finish_Death_'+label.title()+'_Plume_R1',keys,{('eval_time',0):[v for i,t in enumerate(times) for v in (i+1.,t)]});action.use_fake_user=True
 r['deaths'][label].update(plume=action.name,native_file=clip['file'],native_sha256=clip['sha256'],display_file=str(path),display_sha256=sha(path),max_start_seam_correction_mm=correction,actual_absolute_key_frames=times)
 print('CHECKED DEATH PLUME APPENDED',label,correction,flush=True)
after=preserve.manifest();modified={r['pairs'][label]['body'] for label in seams}
for kind in before:assert all(after[kind].get(name)==value for name,value in before[kind].items() if not (kind=='actions' and name in modified)),('Protected master data changed',kind)
scene=bpy.context.scene;scene['FS_Finish_Pairs_R1']=json.dumps(r['pairs']);scene['FS_Finish_Deaths_R1']=json.dumps(r['deaths']);scene['FS_Finish_Registry_R1']=json.dumps({'pairs':r['pairs'],'deaths':r['deaths']});finish_common.pose(r,'rest',1);scene.render.fps=16;scene.frame_end=81
text=bpy.data.texts.new('FS_Select_Final_Clip_R1.py');text.write('''# Change clip; run this manually. Every visible track is selected together.
clip="rest"
import bpy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(bpy.data.filepath).parent))
import finish_common
r=json.loads(bpy.context.scene["FS_Finish_Registry_R1"])
p=finish_common.pose(r,clip,1)
s=bpy.context.scene;s.frame_start=1;s.frame_end=p["range"][1]
s.render.fps=round(p["fps"]);s.render.fps_base=s.render.fps/p["fps"]
''')
bpy.context.preferences.filepaths.save_version=0;path=HERE/'fire_siphoner_final_art_r1.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
out={**r,'motion_source':r['candidate'],'motion_source_sha256':r['candidate_sha256'],'candidate':str(path),'candidate_sha256':sha(path),'phase':'Art assembled; fresh read-back and review pending','aim_seams':seams,'death_physics':c,'installed':False,'fire_effects':'Separate, not included','render_select_helper':'finish_common.py'}
(HERE/'final_receipt.json').write_text(json.dumps(out,indent=2));assert sha(r['candidate'])==r['candidate_sha256'];print('FINAL ART MASTER SAVED',flush=True)
