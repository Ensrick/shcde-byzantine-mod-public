"""Actual saved native motion in production Cycles lights, full mounted framing."""
from pathlib import Path
import json,sys,math
import bpy,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r93'),str(H.parent/'design_r96')]
import motion as a,fit,bow_scope
sys.path.insert(0,str(fit.old.R/'art/shared_gear/recurve_bow'));import recurve_bow as bow
kind=next((x.split('=')[1] for x in sys.argv if x.startswith('kind=')),'idle')
stage=next((x.split('=')[1] for x in sys.argv if x.startswith('stage=')),'probe')
tag=next((x.split('=')[1] for x in sys.argv if x.startswith('tag=')),'')
aux=next((x.split('=')[1] for x in sys.argv if x.startswith('aux=')),'')
assert aux in ['','before','arms']
assert not tag or tag.isalnum()
stem=kind+'_'+stage+('_'+tag if tag else '')
S=json.loads((H/(kind+'_scene_receipt.json')).read_text());assert a.g.sha(S['scene'])==S['scene_sha256']
if aux=='before':
 S=json.loads((H.parent/'design_r98/idle_scene_receipt.json').read_text(encoding='utf-8'));assert a.g.sha(S['scene'])==S['scene_sha256']
CFG=fit.old.R/'art/hoplite/sprites/sprite_config.json';CFG_HASH='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087';assert a.g.sha(CFG)==CFG_HASH
bow_inputs={
 'recurve_bow.blend':'c53850dce782b6813a3a75a712cabc8f050328a36acd0fb98eaae48fa5ba2410',
 'recurve_bow.json':'5af6e818e02ba045498de56cf702b196db04054593af93c022a1a44bf2024d56',
}
for name,digest in bow_inputs.items():
 assert a.g.sha(fit.old.R/'art/shared_gear/recurve_bow/_source/prepared'/name)==digest,('Render-only bow input changed',name)
bpy.ops.wm.open_mainfile(filepath=S['scene']);a.frame(1)
obj=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];scope=bow_scope.begin(obj);bow.use_model(obj,'bow','cavalry');bow_scope.capture(scope)
cam=fit.setup_render(6 if stage=='probe' else 4);s=bpy.context.scene;s.cycles.use_denoising=True;s.render.use_persistent_data=True;s.render.threads=1;s.cycles.device='CPU'
if aux=='arms':bpy.data.objects[a.SHIELD].hide_render=True
if stage=='loop':
 s.render.threads_mode='FIXED';s.render.threads=2 if kind=='idle' else 4
s.render.resolution_x=s.render.resolution_y=576 if stage=='probe' else 420
directions={'game':(-.7,1.,-float(np.hypot(.7,1)*math.tan(math.radians(30)))),'side':(1.,0.,-.16),'back':(.7,-1.,-.20),'front':(0.,1.,-.16)}
root=a.O/stem;assert not root.exists();root.mkdir()
def bounds():
 # Curve AABBs include stale/control extents much larger than their render mesh.
 # Use actual evaluated surfaces, not these conservative boxes, for close review.
 surfaces=[]
 for o in s.objects:
  if o.type not in ['MESH','CURVE'] or o.hide_render:continue
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
  try:
   if not m.polygons:continue
   vertices=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',vertices)
   used=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',used)
   vertices=vertices.reshape(-1,3)[np.unique(used)];w=np.array(e.matrix_world)
   surfaces.append(vertices@w[:3,:3].T+w[:3,3])
  finally:e.to_mesh_clear()
 assert surfaces,'No actual mounted surfaces for framing'
 return np.concatenate(surfaces)
union=[]
for f in np.linspace(1,S['frames'][1],17):a.frame(float(f));union.append(bounds())
union=np.concatenate(union);frames={}
for view,d in directions.items():
 target=Vector(tuple((union.min(0)+union.max(0))/2));fit.old.gk.aim_camera(cam,target,d,1);bpy.context.view_layer.update()
 inv=np.array(cam.matrix_world.inverted());local=union@inv[:3,:3].T+inv[:3,3];lo,hi=local[:,:2].min(0),local[:,:2].max(0)
 center=(lo+hi)/2;target+=cam.matrix_world.to_3x3().col[0]*float(center[0])+cam.matrix_world.to_3x3().col[1]*float(center[1])
 frames[view]={'direction':list(d),'target':list(target),'ortho_m':float(max(hi-lo)/.84)}
if aux:frames=json.loads((H/'idle_probe_v2_framing.json').read_text(encoding='utf-8'))
(H/(stem+'_framing.json')).write_text(json.dumps(frames,indent=2))
jobs=[]
if aux:
 for view in directions:jobs.append((view,1.))
elif stage=='probe':
 for view in directions:
  for f in [1.,1+(S['frames'][1]-1)*.25,1+(S['frames'][1]-1)*.625]:jobs.append((view,f))
else:
 # Idle has slow fidgeting: 20fps review sampling; walk retains all40fps source frames.
 phases=list(range(1,S['frames'][1],2 if kind=='idle' else 1))
 for view in ['game','side']:
  for f in phases:jobs.append((view,float(f)))
rows=[]
for view,f in jobs:
 a.frame(f);fr=frames[view];fit.old.gk.aim_camera(cam,fr['target'],fr['direction'],fr['ortho_m']);bpy.context.view_layer.update()
 inv=np.array(cam.matrix_world.normalized().inverted());b=bounds()@inv[:3,:3].T+inv[:3,3];b=b[:,:2]/fr['ortho_m']+.5
 assert b.min()>.015 and b.max()<.985,('Full mounted model cropped',kind,view,f,b.min(),b.max())
 before={n:np.array([q.matrix for q in bpy.data.objects[n].pose.bones]) for n in [a.ACTOR,a.HORSE]}
 dest=root/(view+'_'+str(int(f*2)).zfill(4)+'.png');assert not dest.exists()
 fit.old.gk.render_png(cam,dest,(s.render.resolution_x,s.render.resolution_y));bpy.context.view_layer.update()
 assert max(a.err(np.array([q.matrix for q in bpy.data.objects[n].pose.bones]),m) for n,m in before.items())<2e-5,'Render reset actual motion'
 rows.append({'view':view,'frame':f,'path':str(dest),'sha256':a.g.sha(dest),'projected_bounds':[float(b.min()),float(b.max())]})
 (H/(stem+'_progress.json')).write_text(json.dumps({'images':rows},indent=2))
 print('## actual Cycles scale native',kind,stage,view,f,flush=True)
assert bow_scope.restore(obj,scope,bow);assert a.g.sha(S['scene'])==S['scene_sha256']
(H/(stem+'_render_receipt.json')).write_text(json.dumps({'scene_sha256':S['scene_sha256'],'lighting_sha256':CFG_HASH,'render_only_bow_inputs':bow_inputs,'renderer':'Cycles CPU, production hoplite-b lighting, Standard color management, original node materials','render_threads':s.render.threads,'framing_basis':'Actual evaluated polygon/curve surfaces, no stale/control curve boxes','framing':frames,'images':rows,'original_sources_unchanged':True,'native_pose_before_after_render_checked':True,'author_review':'pending','installed':False},indent=2))
print('## complete native Cycles bank',kind,stage,len(rows),flush=True)
