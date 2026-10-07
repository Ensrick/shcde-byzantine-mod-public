"""Matched actual left grip views; shield hidden for diagnosis only."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites')];import anim_cookbook as ac,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());label=sys.argv[sys.argv.index('--')+1];assert label in ('baseline','corrected');expected=m['baseline_sha256'] if label=='baseline' else m['sha256'];assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==expected
rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;scene=bpy.context.scene
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=640;scene.render.resolution_y=640
cam=bpy.data.objects.new('R109 Grip Review',bpy.data.cameras.new('R109 Grip Review'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';out=Path(m['raw_render_root'])/'grip_review'/label;out.mkdir(parents=True,exist_ok=True);rows=[]
for f in (1,49,58,121):
 scene.frame_set(f);bpy.context.view_layer.update();hand=rig.matrix_world@rig.pose.bones['hand_l'].matrix;palm=hand@Vector(m['palm_fit']['diagnostic_palm_proxy']);shield=bpy.data.objects['Vanguard_Kite_Shield'];normal=shield.matrix_world.to_3x3().col[1].normalized();across=shield.matrix_world.to_3x3().col[0].normalized()
 for view,offset,hidden in [('shield_back',-normal*3+across*.5+Vector((0,0,.25)),False),('unoccluded',-normal*3+across*.9+Vector((0,0,1.2)),True)]:
  shield.hide_render=hidden;cam.data.ortho_scale=.50;cam.location=palm+offset;cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler();dest=out/f'{view}_{f:03d}.png';scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True);rows.append({'view':view,'frame':f,'sha256':expected,'path':str(dest),'camera':list(cam.location),'focus':list(palm),'shield_hidden_for_diagnostic':hidden,'resolution':[640,640],'samples':12});print('## R109 grip view',label,view,f,flush=True)
 shield.hide_render=False
(HERE/f'grip_{label}_receipt.json').write_text(json.dumps(rows,indent=2)+'\n')
