"""Unobstructed shield-arm anatomy and actual shield backing, headless only."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/hoplite/sprites')]
import common as h,render_sprites as rs
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
label=args[0] if args else 'before'
src=json.loads((HERE.parent/'javelin_release_peak_r84/manifest.json').read_text());m=src if label=='before' else json.loads((HERE/'manifest.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset'])
scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=768;scene.render.resolution_y=768
cam=bpy.data.objects.new('R85 left wrist inspection',bpy.data.cameras.new('R85 left wrist camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.05
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-shield-wrist-r85')/'inspection';out.mkdir(parents=True,exist_ok=True)
shield=bpy.data.objects['Vanguard_Kite_Shield'];props=[shield,bpy.data.objects['Vanguard_Javelin_Left_B'],bpy.data.objects['Vanguard_Javelin_Left_C']]
rows=[]
for f in [int(x) for x in args[1:]] or [1,58]:
 scene.frame_set(f);bpy.context.view_layer.update()
 focus=rig.matrix_world@((rig.pose.bones['upperarm_l'].head+rig.pose.bones['hand_l'].head)*.5)
 normal=shield.matrix_world.to_3x3().col[1].normalized();across=shield.matrix_world.to_3x3().col[0].normalized()
 views={'contact':(-normal*4,False),'front':(Vector((0,-4,.35)),True),'side':(Vector((4,0,.35)),True),'quarter':(Vector((3,-4,.6)),True)}
 for view,(offset,hidden) in views.items():
  for p in props:p.hide_render=hidden
  cam.location=focus+offset;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
  scene.render.filepath=str(out/f'{label}_{view}_{f:03d}.png');bpy.ops.render.render(write_still=True)
  rows.append({'frame':f,'view':view,'shield_and_spares_hidden_for_diagnostic':hidden,'path':scene.render.filepath,'camera':list(cam.location),'focus':list(focus)})
  print('## R85 inspect',label,view,f,flush=True)
(HERE/f'{label}_inspection_receipt.json').write_text(json.dumps({'sha256':m['sha256'],'resolution':[768,768],'engine':'CYCLES','renders':rows},indent=2)+'\n')
