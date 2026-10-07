"""Same-camera unoccluded grip review; shield hidden only in diagnostic views."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites')];import anim_cookbook as ac,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());label=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'corrected';expected=m['baseline_sha256'] if label=='baseline' else m['sha256'];assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==expected
rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=800;scene.render.resolution_y=800
hand=rig.matrix_world@rig.pose.bones['hand_l'].matrix;palm=hand@Vector(m['palm_fit']['diagnostic_palm_proxy']);shield=bpy.data.objects['Vanguard_Kite_Shield'];normal=shield.matrix_world.to_3x3().col[1].normalized();across=shield.matrix_world.to_3x3().col[0].normalized()
cam=bpy.data.objects.new('R105 Grip Review',bpy.data.cameras.new('R105 Grip Review'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';out=Path(m['raw_render_root'])/'grip_review'/label;out.mkdir(parents=True,exist_ok=True);rows=[]
for view,offset,scale,hidden in [('shield_back',-normal*3+across*.5+Vector((0,0,.25)),.65,False),('unoccluded',-normal*3+across*.9+Vector((0,0,1.2)),.38,True),('top',Vector((0,0,3))-normal*.5,.38,True)]:
    shield.hide_render=hidden;cam.data.ortho_scale=scale;cam.location=palm+offset;cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler();dest=out/f'{view}.png';scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True);rows.append({'view':view,'sha256':expected,'path':str(dest),'camera':list(cam.location),'focus':list(palm),'shield_hidden_for_diagnostic':hidden,'resolution':[800,800],'samples':16});print('## R105 grip view',label,view,flush=True)
(HERE/f'grip_{label}_receipt.json').write_text(json.dumps(rows,indent=2)+'\n')
