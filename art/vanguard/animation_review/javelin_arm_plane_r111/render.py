"""Fixed production cameras for close comparisons and complete material action."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites')]
import anim_cookbook as ac,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());args=sys.argv[sys.argv.index('--')+1:];mode=args[0];view=args[1]
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
angles={'front':0,'front_quarter':-25,'sword_side':-90,'rear_quarter':145,'game':-45};elev=cfg['camera'].get('elevation_deg',35) if view=='game' else 8
theta=math.radians(angles[view]);offset=Vector((math.sin(theta),-math.cos(theta),math.tan(math.radians(elev))))*6;q=(-offset).to_track_quat('-Z','Y')
close=mode=='proof';focus=Vector((-.20,0,1.36)) if close else Vector((0,0,1.10));scale=1.36 if close else 3.05
frames=[18,30,49,58,62,65,76,101] if close else list(range(1,101,2));res=640 if close else 512
versions=[('baseline',m['source_scene'],m['source_sha256'],m['source_action']),('candidate',m['scene'],m['sha256'],m['action'])] if close else [('candidate',m['scene'],m['sha256'],m['action'])]
root=Path(m['raw_render_root'])/mode/view;root.mkdir(parents=True,exist_ok=True)
for label,path,digest,action in versions:
 assert sha(path)==digest;bpy.ops.wm.open_mainfile(filepath=path);ac.play(bpy.data.objects[m['rig']],bpy.data.actions[action]);scene=bpy.context.scene
 rs.setup_render(cfg,8 if close else 6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=res;scene.render.resolution_y=res
 bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
 cam=bpy.data.objects.new('R111 Fixed Review Camera',bpy.data.cameras.new('R111 Camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=scale;cam.location=focus+offset;cam.rotation_euler=q.to_euler()
 dest=root/label;dest.mkdir(parents=True,exist_ok=True)
 for f in frames:
  scene.frame_set(f);bpy.context.view_layer.update();scene.render.filepath=str(dest/f'p{f:03d}.png');bpy.ops.render.render(write_still=True);print('## R111 render',mode,view,label,f,flush=True)
 receipt={'label':label,'scene_sha256':digest,'action':action,'frames':frames,'camera_world_matrix':[list(r) for r in cam.matrix_world],'focus':list(focus),'ortho_scale':scale,'elevation_deg':elev,'resolution':[res,res],'samples':8 if close else 6,'render_root':str(dest),'projection':'ORTHO','production_lighting':cfg['lighting'],'preview_fps':20,'fixed_camera':True}
 (HERE/f'{mode}_{view}_{label}_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
