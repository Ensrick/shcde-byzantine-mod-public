"""Six-node native splint gold remap, original boot leather and PBR retained."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_guard as nc
bpy=nc.bpy;out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
plan=json.loads((nc.OWN/'PLAN.json').read_text());base=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/baseline');receipt=json.loads((base/'receipt.json').read_text())
assert nc.sha(nc.SOURCE)==nc.SOURCE_SHA==plan['source_sha256']
assert nc.sha(base/'state.json')==receipt['state_sha256'] and nc.sha(base/'motion.json')==receipt['motion_sha256']
old=json.loads((base/'state.json').read_text());assert nc.digest(nc.state())==nc.digest(old)
obj=bpy.data.objects['Varangian_Armour_BG'];assert len(obj.data.vertices)==5455 and len(obj.data.polygons)==6235
assert obj.data.uv_layers.get(plan['splint_uv_map']) is not None
mat=bpy.data.materials[plan['source_material']].copy();mat.name=plan['new_materials'][0];assert mat.name==plan['new_materials'][0]
nt=mat.node_tree;bsdf=nt.nodes['Principled BSDF'];oldlink=next(l for l in nt.links if l.to_socket==bsdf.inputs['Base Color']);assert oldlink.from_node.name==plan['source_albedo_node'];original=oldlink.from_socket;nt.links.remove(oldlink)
uv=nt.nodes.new('ShaderNodeUVMap');uv.name='R34 native splint atlas';uv.uv_map=plan['splint_uv_map']
sep=nt.nodes.new('ShaderNodeSeparateXYZ');sep.name='R34 original atlas Y';nt.links.new(uv.outputs['UV'],sep.inputs[0])
gate=nt.nodes.new('ShaderNodeMath');gate.name='R34 splint region only';gate.operation='LESS_THAN';gate.inputs[1].default_value=plan['splint_uv_y_less_than'];nt.links.new(sep.outputs['Y'],gate.inputs[0])
mask=nt.nodes.new('ShaderNodeMath');mask.name='R34 original metal within splints';mask.operation='MULTIPLY';nt.links.new(gate.outputs[0],mask.inputs[0]);nt.links.new(nt.nodes[plan['source_metal_mask_node']].outputs['Color'],mask.inputs[1])
tint=nt.nodes.new('ShaderNodeMixRGB');tint.name='R34 matching forearm worn gold';tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=plan['gold_multiplier'];nt.links.new(original,tint.inputs[1])
mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='R34 preserve leather and upper fittings';mix.blend_type='MIX';nt.links.new(mask.outputs[0],mix.inputs[0]);nt.links.new(original,mix.inputs[1]);nt.links.new(tint.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bsdf.inputs['Base Color'])
assert not mat.animation_data and not nt.animation_data and not mat.get('team_colour') and not mat.get('lord_team_colour')
assert bsdf.inputs['Alpha'].default_value==1 and not bsdf.inputs['Alpha'].is_linked
obj.material_slots[0].link='OBJECT';obj.material_slots[0].material=mat
report=nc.protect(old,nc.state(),plan)
bpy.context.preferences.filepaths.save_version=0;native=out/'Lord_R34_Gold_Boot_Splints.blend';bpy.ops.wm.save_as_mainfile(filepath=str(native),compress=True)
nc.write(out/'build.json',{'source':str(nc.SOURCE),'source_sha256':nc.SOURCE_SHA,'candidate':str(native),'candidate_sha256':nc.sha(native),'candidate_bytes':native.stat().st_size,'plan_sha256':nc.sha(nc.OWN/'PLAN.json'),'baseline_receipt_sha256':nc.sha(base/'receipt.json'),'pre_save_preservation':report,'native_saves':1,'scope':'One private boot OBJECT slot0; six new color-mask nodes only, existing boot PBR and all original model state exact'})
print('## R34 saved native boot gold',flush=True)
