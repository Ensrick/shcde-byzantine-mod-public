from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert sha(Path(rec['scene']))==rec['sha256'];bpy.ops.wm.open_mainfile(filepath=rec['scene']);s=bpy.context.scene
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'));rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
me=bpy.data.meshes.new('R70 close review ground');me.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)]);floor=bpy.data.objects.new('R70 close review ground',me);s.collection.objects.link(floor)
mat=bpy.data.materials.new('R70 close gray ground');mat.use_nodes=True;p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.085,.09,.095,1);p.inputs['Roughness'].default_value=.9;me.materials.append(mat)
cam=gk.ensure_camera('R70 close camera')
frame(1);p,m=pose(rec['anchor']);gk.aim_camera(cam,p,(1,.25,-.3),1.65);gk.render_png(cam,H/'horse_arrow_close.png',(640,640))
frame(193);pool=bpy.data.objects[rec['rider_pool']];target=pool.location.copy();target.z=.22
gk.aim_camera(cam,target,(-.65,-.5,-.8),1.8);gk.render_png(cam,H/'rider_blood_final_close.png',(640,640));print('## native arrow entry and final rider pool close renders',flush=True)
