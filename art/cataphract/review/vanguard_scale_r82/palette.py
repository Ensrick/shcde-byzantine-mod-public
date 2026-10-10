"""Apply the build recipe's red sample to an already verified neutral fit."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7')];import common as c
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
materials={m for item in rec['outfit_parts'] for m in bpy.data.objects[item['candidate_object']].data.materials if m and m.get('team_colour')}
changed=[]
for m in materials:
 node=m.node_tree.nodes.get('R125_TeamTint');assert node
 strength=float(m.get('team_mask_strength',.94));old=list(node.inputs[2].default_value);value=(*(((1-strength)+strength*v)**2.2 for v in (.80,.109,.219)),1);node.inputs[2].default_value=value
 changed.append({'material':m.name,'old_palette_control':old,'red_sample_palette_control':list(value),'team_mask_strength':strength,'existing_region_gain':.80})
assert changed
assert c.rig_hash(bpy.data.objects['Shared_Humanoid_CC0_Rig'])==rec['original_rig_hash']
assert all(c.mesh_hash(bpy.data.objects[n])==x for n,x in rec['original_mesh_hashes'].items())
assert all(c.material_hash(bpy.data.materials[n])==x for n,x in rec['original_material_hashes'].items())
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
rec['scene_sha256']=c.sha(p);rec['outfit_team_sample']=changed;rec['protected']=rec['protected'].replace('Only two outfit object render flags changed','Only two old outfit objects hidden in render/viewport')
(H/'scene_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf-8')
print('## R82 applied red sample on',len(changed),'original palette controls',flush=True)
