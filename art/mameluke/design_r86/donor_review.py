from pathlib import Path
import bpy,json,sys
from mathutils import Matrix
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
D=json.loads((H/'donor_inventory.json').read_text());assert old.sha(D['scene'])==D['sha256'];bpy.ops.wm.open_mainfile(filepath=D['scene'])
for o in bpy.context.scene.objects:
 if o.type=='MESH':o.matrix_world=Matrix.Translation((0,0,1))@Matrix.Scale(100,4)@o.matrix_world;o.hide_render=o.name=='Helm'
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,10);old.rs.setup_lights(cfg,'hoplite-b');cam=old.gk.ensure_camera('R86_Donor_Review')
for name,d in [('front',(0,1,-.1)),('side',(1,0,-.1)),('back',(0,-1,-.1))]:
 old.gk.aim_camera(cam,(0,0,1),d,2.4);old.gk.render_png(cam,O/f'donor_{name}.png',(640,800));print('## donor review',name,flush=True)
