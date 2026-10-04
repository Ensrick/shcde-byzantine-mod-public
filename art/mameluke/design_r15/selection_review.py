"""Render selection proof from frozen source before changing saved materials."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import trim_shader,gear_kit as gk,render_sprites as rs
m=json.loads((H.parent/'design_r14/manifest.json').read_text());p=Path(m['candidate']);assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
for name,kind in [('Mameluke_Dark_Metal_Lamellar_R8','torso'),('Cataphract_Varangian_Bracers_Greaves_Boots_R2','limb')]:
 o=bpy.data.objects[name];mat=o.material_slots[0].material.copy();o.material_slots[0].link='OBJECT';o.material_slots[0].material=mat;trim_shader.apply(mat,kind,True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b');cam=gk.ensure_camera('R15_Trim_Selection')
for view,d in [('front',(0,1,-.08)),('quarter',(.6,1,-.08))]:
 gk.aim_camera(cam,Vector((0,-.35,1.82)),Vector(d).normalized(),1.90);gk.render_png(cam,H/'review'/f'selection_{view}.png',(720,820));print('## trim proof',view,flush=True)
