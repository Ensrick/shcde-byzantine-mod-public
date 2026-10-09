"""R125 shaders with R126 original-proportion paint and reversible boss removal."""
import bpy,sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'appearance_r125'))
import material_adapter as original
TARGET='Vanguard_Kite_Shield';MOD='Vanguard_R126_PatternBoss'
CHI_SIZE=.70;CHI_CENTER_Z=-.18
def install(row):
    result=original.install(row)
    ob=bpy.data.objects[TARGET];assert ob.type=='MESH' and ob.data.materials[0].name=='Kite_Shield_Boss'
    # The donor's leather albedo leaves an untextured pale circle under the
    # physical boss. Resolve it in the 3D shader, sampling nearby actual leather
    # with the original UV. Do not edit the source image or any sprite pixels.
    mat=ob.data.materials[1];nt=mat.node_tree;n=nt.nodes;link=nt.links
    field=n[original.TEAM_NODE].inputs[1].links[0].from_socket
    tex=next(t for t in n if t.type=='TEX_IMAGE' and t.name=='Image Texture')
    uv=n.new('ShaderNodeUVMap');uv.name='R126_OriginalLeatherUV';uv.uv_map=ob.data.uv_layers[0].name
    distance=n.new('ShaderNodeVectorMath');distance.operation='DISTANCE';distance.inputs[1].default_value=(.610,.463,0);link.new(uv.outputs['UV'],distance.inputs[0])
    fade=n.new('ShaderNodeMapRange');fade.clamp=True;fade.inputs['From Min'].default_value=.026;fade.inputs['From Max'].default_value=.029;fade.inputs['To Min'].default_value=1;fade.inputs['To Max'].default_value=0;link.new(distance.outputs['Value'],fade.inputs['Value'])
    enabled=n.new('ShaderNodeMath');enabled.name='R126_NoBossLeather';enabled.operation='MULTIPLY';link.new(fade.outputs['Result'],enabled.inputs[0])
    offset=n.new('ShaderNodeVectorMath');offset.operation='ADD';offset.inputs[1].default_value=(0,.085,0);link.new(uv.outputs['UV'],offset.inputs[0])
    sample=n.new('ShaderNodeTexImage');sample.image=tex.image;link.new(offset.outputs[0],sample.inputs['Vector'])
    patch=n.new('ShaderNodeMixRGB');patch.name='R126_LeatherUnderBoss';link.new(enabled.outputs[0],patch.inputs[0]);link.new(field,patch.inputs[1]);link.new(sample.outputs['Color'],patch.inputs[2])
    link.new(patch.outputs[0],n[original.TEAM_NODE].inputs[1]);link.new(patch.outputs[0],n['R125_PaintGrain'].inputs[1])
    group=bpy.data.node_groups.new(MOD,'GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    n=group.nodes;link=group.links
    entry=n.new('NodeGroupInput');exit=n.new('NodeGroupOutput')
    index=n.new('GeometryNodeInputMaterialIndex');test=n.new('FunctionNodeCompare');test.data_type='INT';test.operation='EQUAL';test.inputs[3].default_value=0;link.new(index.outputs[0],test.inputs[2])
    hide=n.new('FunctionNodeBooleanMath');hide.name='HideNonStripedBoss';hide.operation='AND';link.new(test.outputs[0],hide.inputs[0])
    delete=n.new('GeometryNodeDeleteGeometry');delete.domain='FACE';delete.mode='ALL';link.new(entry.outputs['Geometry'],delete.inputs['Geometry']);link.new(hide.outputs[0],delete.inputs['Selection']);link.new(delete.outputs['Geometry'],exit.inputs['Geometry'])
    modifier=ob.modifiers.new(MOD,'NODES');modifier.node_group=group
    set_pattern(row)
    return {**result,'boss_policy':'only chevrons and diagonal stripes retain boss','new_modifier':MOD}
def set_pattern(row):
    original.set_pattern(row)
    ob=bpy.data.objects[TARGET];nodes=ob.data.materials[1].node_tree.nodes
    if row['key']=='chi_rho_gold':
        nodes['R125_PaintScale'].inputs[1].default_value=(.521019608/CHI_SIZE,1.163746745/CHI_SIZE,1)
        nodes['R125_PaintOffset'].inputs[1].default_value=(.5-.260509759/CHI_SIZE,.5+(-.815146685-CHI_CENTER_Z)/CHI_SIZE,0)
    # This donor's front normal is +Y, so local+X projects to viewer-left.
    # Correct original directional glyphs on the outside face. Approved stripe
    # and moon artwork is deliberately left unchanged.
    if row['key'] in ['cross_bs_gold','four_discs_gold','chi_rho_gold']:
        scale=nodes['R125_PaintScale'].inputs[1];offset=nodes['R125_PaintOffset'].inputs[1]
        sv=list(scale.default_value);ov=list(offset.default_value)
        sv[0]=-sv[0];ov[0]=1-ov[0];scale.default_value=sv;offset.default_value=ov
    ob.modifiers[MOD].node_group.nodes['HideNonStripedBoss'].inputs[1].default_value=not row['keep_boss']
    nodes['R126_NoBossLeather'].inputs[1].default_value=float(not row['keep_boss'])
    bpy.context.view_layer.update()
set_team=original.set_team
apply_mask=original.apply_mask
restore_mask=original.restore_mask
