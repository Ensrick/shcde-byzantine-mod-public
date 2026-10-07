"""Complete current-material relaxed idle, with fixed per-view cameras."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites')]
import anim_cookbook as ac,render_sprites as rs
args=sys.argv[sys.argv.index('--')+1:];kind=args.pop(0);m=json.loads((HERE/f'manifest_{kind}.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
ac.play(bpy.data.objects[m['rig']],bpy.data.actions[m['action']]);scene=bpy.context.scene
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=512;scene.render.resolution_y=512
cam=bpy.data.objects.new('R106 Review Camera',bpy.data.cameras.new('R106 Camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO'
# Camera-only review normalization; source scene and body stay unchanged.
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
probe='probe' in args;views=[v for v in args if v!='probe'] or ['front_quarter','side','rear_quarter','sword_side']
frames=[m['frames'][0],(m['frames'][0]+m['frames'][1])//2,m['frames'][1]] if probe else list(range(m['frames'][0],m['frames'][1],2));points=[];visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground']
for f in frames:
    scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    for o in visible:
        ev=o.evaluated_get(dg);points.extend(ev.matrix_world@Vector(c) for c in ev.bound_box)
for view in views:
    az={'front_quarter':-25,'side':85,'rear_quarter':145,'sword_side':-85}[view];theta=math.radians(az);offset=Vector((math.sin(theta),-math.cos(theta),math.tan(math.radians(13))))*6
    quat=(-offset).to_track_quat('-Z','Y');right=quat@Vector((1,0,0));up=quat@Vector((0,1,0));forward=quat@Vector((0,0,-1));xs=[p.dot(right) for p in points];ys=[p.dot(up) for p in points];zs=[p.dot(forward) for p in points]
    focus=right*((min(xs)+max(xs))/2)+up*((min(ys)+max(ys))/2)+forward*((min(zs)+max(zs))/2);cam.location=focus+offset;cam.rotation_euler=quat.to_euler();cam.data.ortho_scale=max(2.65,max(max(xs)-min(xs),max(ys)-min(ys))*1.12)
    out=Path(m['raw_render_root'])/('probe' if probe else 'frames')/view;out.mkdir(parents=True,exist_ok=True)
    for f in frames:
        scene.frame_set(f);bpy.context.view_layer.update();scene.render.filepath=str(out/f'p{f:03d}.png');bpy.ops.render.render(write_still=True);print('## R106 render',view,f,flush=True)
    (HERE/f'{kind}_{view}_{"probe_" if probe else ""}receipt.json').write_text(json.dumps({'view':view,'sha256':m['sha256'],'frames':frames,'preview_fps':m['preview_fps'],'render_root':str(out),'camera':list(cam.location),'focus':list(focus),'ortho_scale':cam.data.ortho_scale,'camera_fit':'All visible equipped mesh bounds over sampled poses; frozen per view, >=2.65 ortho scale.','resolution':[512,512],'samples':6},indent=2)+'\n')
