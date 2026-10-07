import bpy,json,hashlib,sys
from pathlib import Path
here=Path(__file__).resolve().parent; repo=here.parents[2]; art=repo/'art'
sys.path[:0]=[str(art/'tools'),str(art/'hoplite/actions'),str(here.parent/'finish_r1'),str(here.parent/'carry_candidate'),str(here.parent)]
import finish_common,fs_look,gear_kit as gk,team_review_r22 as team
source=Path(bpy.data.filepath);receipt=json.loads((here.parent/'finish_r1/final_receipt.json').read_text())
assert hashlib.sha256(source.read_bytes()).hexdigest()==receipt['candidate_sha256']
leg=bpy.data.objects['Male_Peasant_Legs']; original=leg.data.materials[0]
before={o.name:hashlib.sha256(b''.join(v.co[:].__repr__().encode() for v in o.data.vertices)).hexdigest() for o in bpy.data.objects if o.type=='MESH'}
mat=original.copy();mat.name='FS_Trousers_Team_Cloth_R1';mat['team_colour']=True;mat['team_mask_strength']=.76;mat['team_neutral_linear']=.20
p=mat.node_tree.nodes.get('Principled BSDF');links=mat.node_tree.links
color=p.inputs['Base Color']; upstream=color.links[0].from_socket if color.is_linked else None
h=mat.node_tree.nodes.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=0;h.inputs['Value'].default_value=2.0
if upstream:links.new(upstream,h.inputs['Color'])
else:h.inputs['Color'].default_value=color.default_value
mul=mat.node_tree.nodes.new('ShaderNodeVectorMath');mul.name='FS_Trousers_Team_Tint';mul.operation='MULTIPLY';mul.inputs[1].default_value=(1,1,1)
links.new(h.outputs['Color'],mul.inputs[0]);links.new(mul.outputs['Vector'],color);mat['team_tint_node']=mul.name
p.inputs['Roughness'].default_value=.88;p.inputs['Metallic'].default_value=0
leg.data.materials[0]=mat
assert before=={o.name:hashlib.sha256(b''.join(v.co[:].__repr__().encode() for v in o.data.vertices)).hexdigest() for o in bpy.data.objects if o.type=='MESH'}
finish_common.pose(receipt,'rest',1)
candidate=here/'fire_siphoner_team_trousers_r1.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
(here/'receipt.json').write_text(json.dumps({'source':str(source),'source_sha256':receipt['candidate_sha256'],'candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'scope':'Leg material only, texture desaturated and team tagged; mesh coordinates, skeleton, keys and boot/glove materials untouched. Runtime sprite scale planned at 0.9.','material':mat.name,'source_material':original.name,'geometry_count_checked':len(before),'author_review':'pending'},indent=2))
scene=bpy.context.scene;fs_look.review_render(scene,transparent=True);scene.cycles.samples=32
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for device in prefs.devices:device.use=device.type=='OPTIX'
scene.cycles.device='GPU'
cam=gk.game_camera(target=(0,-.12,1),ortho=2.5);root=bpy.data.objects['Shared_Humanoid_Height']
for side,z in [('front',0),('side',90),('back',180)]:
 root.rotation_euler.z=z*3.141592653589793/180
 for color in ['red','blue']:
  team.apply(color);gk.render_png(cam,here/f'{side}_{color}.png',(300,340))
print('TR0USERS REVIEW COMPLETE',flush=True)