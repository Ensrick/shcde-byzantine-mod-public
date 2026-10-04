"""Independent saved material scope checks and blue/native-size proof."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/deeper_team_r36'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk,render_sprites as rs
rec=json.loads((OUT/'receipt.json').read_text());SOURCE=R/rec['source'];DEST=R/rec['candidate'];GAIN=rec['gain_linear'];changed={x['material'] for x in rec['changed_materials']}
def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path))
 return {'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'normals':{o.name:c.digest([list(n.vector) for n in o.data.corner_normals]) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE']},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'mats':{m.name:c.material_hash(m) for m in bpy.data.materials},'team_flags':{m.name:m.get('team_colour') for m in bpy.data.materials},'texture_nodes':{m.name:[(n.name,n.image.name if n.image else None) for n in m.node_tree.nodes if n.type=='TEX_IMAGE'] for m in bpy.data.materials if m.use_nodes},'bsdf_noncolor':{m.name:[(n.name,s.name,list(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value,[(l.from_node.name,l.from_socket.identifier) for l in s.links]) for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED' for s in n.inputs if hasattr(s,'default_value') and s.name!='Base Color'] for m in bpy.data.materials if m.use_nodes}}
a=snapshot(SOURCE);b=snapshot(DEST)
assert c.sha(SOURCE)==rec['source_sha256'] and c.sha(DEST)==rec['candidate_sha256']
for k in ['meshes','normals','states','rigs','team_flags','texture_nodes','bsdf_noncolor']:assert a[k]==b[k],k
actual={n for n in a['mats'] if a['mats'][n]!=b['mats'][n]};assert actual==changed,(actual,changed)
assert all(bpy.data.materials[n].get('team_depth_r36')==GAIN for n in changed)
result={'changed_material_count':len(actual),'geometry_normals_weights_uvs_and_pose_exact':True,'equipment_states_exact':True,'team_eligibility_and_texture_nodes_exact':True,'noncolor_bsdf_controls_exact':True,'all_other_materials_exact':True,'candidate_sha256':c.sha(DEST),'native_game_acceptance':'pending; review only'}
(OUT/'verified.json').write_text(json.dumps(result,indent=2));print('## material verification',result,flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
def setup():
 rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2
 return gk.ensure_camera('R36_Proof')
def render(cam,name,target,d,scale,res):
 gk.aim_camera(cam,Vector(target),d,scale);gk.render_png(cam,OUT/(name+'.png'),res);print('## proof',name,flush=True)
# Both native proofs use the same 30-degree camera and 57.37 pixels/metre.
direction=(-math.sqrt(.375),math.sqrt(.375),-.5)
for path,label in [(SOURCE,'native_before'),(DEST,'native_after')]:
 bpy.ops.wm.open_mainfile(filepath=str(path));cam=setup();render(cam,label,(0,0,1.3),direction,384/cfg['px_per_m'],(384,384))
# Alternate palette is changed only in memory. Fixed shield paint is untouched.
palette=(.109,.29,.80)
srgb=lambda x:12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055
linear=lambda x:x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
cloth=tuple(linear(srgb(.67)*(.24+.76*t)) for t in palette)
for name in ['Cataphract_Cloak_Team','Cataphract_Plume_Team']:
 m=bpy.data.materials[name];m.diffuse_color=(*(GAIN*t for t in cloth),1)
 if m.use_nodes:m.node_tree.nodes['R36_Team_Depth'].inputs[0].default_value=cloth
bpy.data.materials['Varangian_Padded_Team'].node_tree.nodes['Vector Math'].inputs[1].default_value=palette
for name,node in [('Cataphract_R6_Team_Blanket_Cloth','R6_Team_Tint'),('Cataphract_R10_Team_Leather_Bridle','R10_Team_Tint')]:bpy.data.materials[name].node_tree.nodes[node].outputs[0].default_value=(.010023,.060,.31855,1)
for name in changed:
 m=bpy.data.materials[name]
 if m.use_nodes and m.node_tree.nodes.get('tint'):m.node_tree.nodes['tint'].inputs[7].default_value=(*(GAIN*(.24+.76*t)**2.2 for t in palette),1)
render(cam,'after_blue',(0,-.02,1.28),(-.72,.7,-.24),3.35,(780,780))
