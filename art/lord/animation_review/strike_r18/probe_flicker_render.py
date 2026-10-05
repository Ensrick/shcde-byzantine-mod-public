"""Compare uncached production frames and count visible body regions."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
ART=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/sprites')]
import gear_kit as gk,render_sprites as rs,anim_cookbook as ac
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19');ROOT.mkdir(exist_ok=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene;ac.play(rig,bpy.data.actions['Lord_R18_Complete_Overhead_Mace_Attack_and_Recovery'])
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset'])
scene.render.use_persistent_data=False;scene.render.threads=2
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
cam=gk.ensure_camera('Lord R19 flicker diagnostic');cam.location=(0,-6,1.7);cam.rotation_euler=(Vector((-.15,-.35,1.28))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.7
MODE=sys.argv[-1]
if MODE=='material_inventory':
 result={}
 for name in ['Lord_R14_Lamellar_Torso','Lord_Guard_R3_Bound_Sleeve_L','Male_Peasant_Body']:
  o=bpy.data.objects[name];result[name]={}
  for m in o.data.materials:
   result[name][m.name]=dict(nodes=[dict(name=n.name,type=n.type,image=getattr(getattr(n,'image',None),'name',None),object=getattr(getattr(n,'object',None),'name',None)) for n in m.node_tree.nodes],links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links])
 (ROOT/'materials.json').write_text(json.dumps(result,indent=2));print('## material inventory saved',flush=True)
else:
 frames=[33,36,39,42,45,72]
 for f in frames:
  scene.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,ROOT/f'fresh_front_{f:03d}.png',(480,640));print('## fresh production frame',f,flush=True)
