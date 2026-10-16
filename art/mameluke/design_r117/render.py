from pathlib import Path
import sys,json,importlib.util,hashlib
import bpy,numpy as np
from mathutils import Vector
H=Path(__file__).parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r117');case=sys.argv[sys.argv.index('--')+1];style,kind=case.split(':');n=json.loads((H/f'{style}_{kind}_native_palette.json').read_text())
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(n['scene'])==n['sha256'];bpy.ops.wm.open_mainfile(filepath=n['scene']);s=bpy.context.scene;actor=bpy.data.objects[n['actor']];source=bpy.data.objects['Shared_Humanoid_CC0_Rig']
def frame(f):s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update()
def bounds():
 boxes=[]
 for ob in s.objects:
  if ob.type!='MESH' or ob.hide_render or not ob.visible_camera:continue
  ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
  try:
   if not len(m.polygons):continue
   co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',co);ids=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',ids);q=co.reshape(-1,3)[np.unique(ids)];matrix=np.array(ev.matrix_world);q=q@matrix[:3,:3].T+matrix[:3,3];boxes.append([q.min(0),q.max(0)])
  finally:ev.to_mesh_clear()
 assert boxes;return np.array([np.array(boxes)[:,0].min(0),np.array(boxes)[:,1].max(0)])
end=n['frames'][1];phases=list(range(1,end if kind.startswith('cheer') else end+1,4));probe=np.linspace(1,end,17);boxes=[]
for phase in probe:frame(float(phase));boxes.append(bounds())
bb=np.array([np.array(boxes)[:,0].min(0),np.array(boxes)[:,1].max(0)]);target=bb.mean(0)
spec=importlib.util.spec_from_file_location('r117_native_render',H.parent/'design_r93/fit.py');renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer);cam=renderer.setup_render(4);s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True;s.render.image_settings.compression=15
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';folder=Path('C:/CodexArtReviews/shcde-mameluke-r117')/'frames'/f'{style}_{kind}';assert not folder.exists();folder.mkdir(parents=True);images=[];checks=[];views={'game':[-.7,1,-.704745817],'quarter':[.72,.7,-.24]}
for phase in phases:
 frame(phase);errs=[float(np.abs(np.array(b.matrix)-np.array(source.pose.bones[b.name].matrix)).max()) for b in actor.pose.bones if b.name not in ['neck_01','Head']];assert max(errs)<2e-5;checks.append({'frame':phase,'non_head_source_pose_max_error':max(errs)})
 for view,direction in views.items():
  renderer.old.gk.aim_camera(cam,target,direction,1);bpy.context.view_layer.update();corners=[Vector((a,b,c)) for a in bb[:,0] for b in bb[:,1] for c in bb[:,2]];q=np.array([cam.matrix_world.inverted()@v for v in corners]);ortho=float(max(np.ptp(q[:,0]),np.ptp(q[:,1]))*1.12);renderer.old.gk.aim_camera(cam,target,direction,ortho);path=folder/f'{view}_{phase:03d}.png';renderer.old.gk.render_png(cam,path,(512,512));images.append({'frame':phase,'view':view,'path':str(path),'sha256':sha(path)})
 if (phase-1)%40==0:print('## render',case,phase,end,flush=True)
(H/f'{style}_{kind}_render.json').write_text(json.dumps({'native':n,'images':images,'pose_checks':checks,'bounds':bb.tolist(),'fps':10,'source_fps':40,'source_frames':n['frames'],'loop':kind.startswith('cheer'),'duration_ms':(180/40*1000 if kind.startswith('cheer') else 233/40*1000),'scope':'Two complete native material views; unchanged source horse/drop/arrow/blood and new approved outfit. Fixed cameras include union of actual rendered-face bounds across17 source probes; not a game export.'},indent=2)+'\n');print('## complete action render',case,flush=True)
