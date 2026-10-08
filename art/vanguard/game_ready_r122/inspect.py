import bpy, json, sys
from pathlib import Path
repo=Path(__file__).resolve().parents[3]
m=json.loads((repo/'art/vanguard/animation_review/sword_attentive_r121/manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=m['scene'])
out={'rigs':{o.name:len(o.data.bones) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'team':[]}
for mat in bpy.data.materials:
 if mat.get('team_colour'):
  out['team'].append({'name':mat.name,'props':dict(mat.items()),'nodes':[{'name':n.name,'type':n.type,'inputs':{i.name:list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value for i in n.inputs if hasattr(i,'default_value') and i.name in ('Base Color','Color','Color1','Color2')},'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links]} for n in mat.node_tree.nodes]})
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='CUDA';pref.get_devices();out['devices']=[{'name':d.name,'type':d.type} for d in pref.devices]
root=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-game-r122');root.mkdir(parents=True,exist_ok=True)
(root/'scene_inventory.json').write_text(json.dumps(out,indent=2,default=str))
print(json.dumps(out,default=str),flush=True)
