"""Material-only team depth; preserve approved R35 carry and fixed artwork."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/deeper_team_r36';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
SOURCE=R/'art/cataphract/review/shield_carry_r35/_work/cataphract_shield_carry_r35.blend'
GAIN=.56
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
def setup():
 rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2
 return gk.ensure_camera('Cataphract_Team_R36_Review')
def render(cam,name,center,direction,scale,res):
 gk.aim_camera(cam,Vector(center),direction,scale);gk.render_png(cam,OUT/(name+'.png'),res);print('## render',name,flush=True)
def blue():
 palette=(.109,.29,.80)
 srgb=lambda x:12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055
 linear=lambda x:x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
 cloth=tuple(linear(srgb(.67)*((1-.76)+.76*t)) for t in palette)
 for name in ['Cataphract_Cloak_Team','Cataphract_Plume_Team']:
  m=bpy.data.materials[name];m.diffuse_color=(*tuple(GAIN*t for t in cloth),1)
  if m.use_nodes:
   m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*cloth,1)
   m.node_tree.nodes['R36_Team_Depth'].inputs[0].default_value=cloth
 bpy.data.materials['Varangian_Padded_Team'].node_tree.nodes['Vector Math'].inputs[1].default_value=palette
 for name,node in [('Cataphract_R6_Team_Blanket_Cloth','R6_Team_Tint'),('Cataphract_R10_Team_Leather_Bridle','R10_Team_Tint')]:
  bpy.data.materials[name].node_tree.nodes[node].outputs[0].default_value=(.010023,.060,.31855,1)
 for m in bpy.data.materials:
  if m.get('team_depth_r36') and m.use_nodes and m.node_tree.nodes.get('tint'):
   m.node_tree.nodes['tint'].inputs[7].default_value=(*tuple(GAIN*((1-.76)+.76*t)**2.2 for t in palette),1)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
meshes={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE']}
rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
mats={m.name:c.material_hash(m) for m in bpy.data.materials}
before_cam=setup()
render(before_cam,'before_red',(0,-.02,1.28),(-.72,.7,-.24),3.35,(780,780))
edited=[]
for m in bpy.data.materials:
 if not m.get('team_colour'):continue
 # Scope to visible model's actual assigned team materials; leave all hidden
 # variant/library assets and non-team pattern/metal materials untouched.
 users=[o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(s.material==m for s in o.material_slots)]
 if not users:continue
 entry={'material':m.name,'objects':users,'gain_linear':GAIN}
 if not m.use_nodes:
  col=list(m.diffuse_color);m.diffuse_color=(*(GAIN*x for x in col[:3]),col[3]);entry['control']='diffuse_color'
 elif m.node_tree.nodes.get('tint'):
  n=m.node_tree.nodes['tint'];assert not n.inputs[7].is_linked
  col=list(n.inputs[7].default_value);n.inputs[7].default_value=(*(GAIN*x for x in col[:3]),col[3]);entry['control']='tint.inputs[7] (team multiply carrier)'
 else:
  nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');base=bs.inputs['Base Color']
  gain=nt.nodes.new('ShaderNodeVectorMath');gain.name='R36_Team_Depth';gain.label='Team depth — 0.56 linear';gain.operation='MULTIPLY';gain.inputs[1].default_value=(GAIN,)*3
  if base.is_linked:
   old=base.links[0].from_socket;nt.links.new(old,gain.inputs[0])
  else:gain.inputs[0].default_value=base.default_value[:3]
  nt.links.new(gain.outputs[0],base);entry['control']='R36_Team_Depth color multiply; existing texture branch retained'
 m['team_depth_r36']=GAIN;edited.append(entry)
assert len(edited)==9,len(edited)
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in meshes.items())
assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
changed={x['material'] for x in edited}
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in mats.items() if n not in changed)
work=OUT/'_work';work.mkdir(exist_ok=True);dest=work/'cataphract_deeper_team_r36.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
receipt={'source':str(SOURCE.relative_to(R)),'source_sha256':c.sha(SOURCE),'candidate':str(dest.relative_to(R)),'candidate_sha256':c.sha(dest),'gain_linear':GAIN,'changed_materials':edited,'scope':'3D team materials only. Approved R35 carry retained; no texture repaint, mask or geometry changes; fixed gold Chi Rho untouched.','status':'pending author team-depth review','deployed':False}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2))
render(before_cam,'after_red',(0,-.02,1.28),(-.72,.7,-.24),3.35,(780,780))
render(before_cam,'after_red_back',(0,-.02,1.28),(.68,-.73,-.19),3.35,(720,720))
render(before_cam,'after_red_detail',(.02,-.32,1.92),(-.75,.66,-.12),1.8,(780,780))
# Review-only alternate team: not saved into the candidate.
blue();render(before_cam,'after_blue',(0,-.02,1.28),(-.72,.7,-.24),3.35,(780,780))
print('## team depth saved',receipt,flush=True)
