"""Read actual saved appearance, carry pose and lance sources, with native proofs."""
from pathlib import Path
import json,sys,hashlib
import bpy
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
I=json.loads((H/'intake.json').read_text());O=Path(I['output']);O.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
result={}
for key,ref in I['sources'].items():
 assert sha(ref['scene'])==ref['sha256'];bpy.ops.wm.open_mainfile(filepath=ref['scene']);s=bpy.context.scene
 s.frame_set(0 if key=='static_pose' else 1);bpy.context.view_layer.update()
 rigs=[o for o in s.objects if o.type=='ARMATURE']
 result[key]={'source':ref,'rigs':{o.name:{'matrix':list(map(list,o.matrix_world)),'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'properties':{k:str(o[k]) for k in o.keys() if 'guard' in k or 'MAM' in k},'bones':{b.name:{'basis':list(map(list,b.matrix_basis)),'rest':list(map(list,b.bone.matrix_local)),'rotation_mode':b.rotation_mode,'parent':b.parent.name if b.parent else None,'constraints':[(c.name,c.type) for c in b.constraints]} for b in o.pose.bones}} for o in rigs},'objects':{o.name:{'type':o.type,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'matrix':list(map(list,o.matrix_world)),'visible':not o.hide_render,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers],'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None} for o in s.objects},'actions':{a.name:list(a.frame_range) for a in bpy.data.actions}}
 if key=='static_pose':
  cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,'hoplite-b');s.render.threads=2
  cam=gk.ensure_camera('R74_Protected_Carry_Inventory')
  for name,d in [('game',(.65,1,-.57735)),('right',(1,0,-.25)),('back',(-.7,-.7,-.25))]:
   gk.aim_camera(cam,(0,0,1.6),d,4.9);gk.render_png(cam,O/f'source_carry_{name}.png',(640,640))
 assert sha(ref['scene'])==ref['sha256']
(H/'inventory.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('Read3 frozen sources and rendered protected static carry',flush=True)
