"""Swap only the two fixed trouser accent colors on the accepted R20 scene."""
import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((H.parent/'design_r20/manifest.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0
ob=bpy.data.objects[base['changed_object']];original=ob.material_slots[0].material;mat=original.copy();mat.name='Mameluke_Trouser_Accents_Reversed_R21'
yellow=mat.node_tree.nodes['Muted yellow trouser yarn R20'].inputs[1];white=mat.node_tree.nodes['Warm white trouser yarn R20'].inputs[1]
oldyellow=list(yellow.default_value);oldwhite=list(white.default_value)
yellow.default_value=oldwhite;white.default_value=oldyellow
ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat
dest=H/'_work/Mameluke_Reversed_Trouser_Accents_R21.blend';dest.parent.mkdir(exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
record={'source':str(src),'source_sha256':base['candidate_sha256'],'candidate':str(dest),'candidate_sha256':sha(dest),'changed_object':ob.name,'original_material':original.name,'changed_material':mat.name,'changed_inputs':{'Muted yellow trouser yarn R20':{'input_index':1,'before':oldyellow,'after':oldwhite},'Warm white trouser yarn R20':{'input_index':1,'before':oldwhite,'after':oldyellow}},'team_mask_node':base['team_mask_node'],'scope':'Only the fixed gold/yellow and ivory colors on trousers are exchanged. Team areas, masks, woven finish, torso, rig and all equipment remain R20.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(record,indent=2));print('## R21 saved',record['candidate_sha256'],flush=True)
