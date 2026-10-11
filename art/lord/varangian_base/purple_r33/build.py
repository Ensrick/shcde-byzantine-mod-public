"""Material-only purple on exactly five cloth objects; one compressed native."""
import sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_check as nc
bpy=nc.bpy
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
plan=json.loads((nc.OWN/'PLAN.json').read_text())
base=Path('C:/CodexArtBackups/lord-varangian/purple_r33/baseline_v2')
receipt=json.loads((base/'receipt.json').read_text())
assert nc.sha(nc.SOURCE)==nc.SOURCE_SHA==plan['source_sha256']
assert nc.sha(base/'state.json')==receipt['state_sha256']
assert nc.sha(base/'motion.json')==receipt['motion_sha256']
old=json.loads((base/'state.json').read_text());assert nc.digest(nc.state())==nc.digest(old)
for n,r in plan['objects'].items():
    o=bpy.data.objects[n];assert len(o.material_slots)==1
    assert len(o.data.vertices)==r['vertices'] and len(o.data.polygons)==r['faces']
    assert all(p.material_index==0 for p in o.data.polygons)
    assert old['slots'][n]==r['source_slots']

purple=plan['linear_purple'];pants=bpy.data.materials['MI_Peasant'].copy();pants.name=plan['new_materials'][0]
assert pants.name==plan['new_materials'][0]
tree=pants.node_tree;bsdf=tree.nodes['Principled BSDF'];old_link=next(l for l in tree.links if l.to_socket==bsdf.inputs['Base Color'])
input_socket=old_link.from_socket;tree.links.remove(old_link)
lum=tree.nodes.new('ShaderNodeRGBToBW');lum.name='R33 original cloth luminance';tree.links.new(input_socket,lum.inputs[0])
add=tree.nodes.new('ShaderNodeMath');add.name='R33 luminance plus reference';add.operation='ADD';add.inputs[1].default_value=plan['pants_luminance_reference'];tree.links.new(lum.outputs[0],add.inputs[0])
divide=tree.nodes.new('ShaderNodeMath');divide.name='R33 softly bounded cloth texture';divide.operation='DIVIDE';tree.links.new(lum.outputs[0],divide.inputs[0]);tree.links.new(add.outputs[0],divide.inputs[1])
mul=tree.nodes.new('ShaderNodeMath');mul.name='R33 texture amplitude';mul.operation='MULTIPLY';mul.inputs[1].default_value=plan['pants_luminance_remap']['amplitude'];tree.links.new(divide.outputs[0],mul.inputs[0])
floor=tree.nodes.new('ShaderNodeMath');floor.name='R33 texture floor';floor.operation='ADD';floor.inputs[1].default_value=plan['pants_luminance_remap']['floor'];tree.links.new(mul.outputs[0],floor.inputs[0])
tint=tree.nodes.new('ShaderNodeMixRGB');tint.name='R33 purple fabric';tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[1].default_value=purple;tree.links.new(floor.outputs[0],tint.inputs[2]);tree.links.new(tint.outputs[0],bsdf.inputs['Base Color'])
pants.diffuse_color=purple
arm=bpy.data.materials['Lord_R30_Proximal_Shoulder_Leather'].copy();arm.name=plan['new_materials'][1];assert arm.name==plan['new_materials'][1]
arm.diffuse_color=purple;arm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=purple
for m in [pants,arm]:
    assert not m.animation_data and not m.node_tree.animation_data
    assert not m.get('team_colour') and not m.get('lord_team_colour')
    b=m.node_tree.nodes['Principled BSDF'];assert not b.inputs['Alpha'].is_linked and b.inputs['Alpha'].default_value==1
for n,r in plan['objects'].items():
    slot=bpy.data.objects[n].material_slots[0];slot.link='OBJECT';slot.material=bpy.data.materials[r['purple_material']]
report=nc.protect(old,nc.state(),plan)
bpy.context.preferences.filepaths.save_version=0
native=out/'Lord_R33_Purple_Cloth.blend';bpy.ops.wm.save_as_mainfile(filepath=str(native),compress=True)
nc.write(out/'build.json',{'source':str(nc.SOURCE),'source_sha256':nc.SOURCE_SHA,'candidate':str(native),'candidate_sha256':nc.sha(native),'candidate_bytes':native.stat().st_size,'plan_sha256':nc.sha(nc.OWN/'PLAN.json'),'baseline_receipt_sha256':nc.sha(base/'receipt.json'),'pre_save_preservation':report,'native_saves':1,'scope':'Only private OBJECT material slots; no geometry/deformation/UV/image/alpha edits; opaque fabric retaining original PBR branches'})
print('## R33 single compressed candidate saved',native.stat().st_size,flush=True)
