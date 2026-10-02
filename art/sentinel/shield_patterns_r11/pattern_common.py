import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'no_boss_r10'))
import boss_common as r10
h=r10.h;r9=r10.r9
KEYS=['chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross','scalloped_star']
LABELS=['1 Chi-Rho','2 Flower and border','3 Crescent and star','4 Tetragrammatic cross','5 Cross with four discs','6 Eight-point star']
UV='Sentinel_Round_Pattern_R11';MAT='Sentinel_Shield_Pattern_R11'
CENTRE=(-.0000025653280317783356,-.008082055486738682);RADIUS=.407742
def candidate(key):return HERE/key/f'Sentinel_{key}_R11.blend'
def add_uv(o):
    layer=o.data.uv_layers.new(name=UV)
    for p in o.data.polygons:
        for li,vi in zip(p.loop_indices,p.vertices):
            v=o.data.vertices[vi].co;layer.data[li].uv=((v.x-CENTRE[0])/(2*RADIUS)+.5,(v.y-CENTRE[1])/(2*RADIUS)+.5)
    return layer
def texture(nt,path,name,uv,noncolor=False):
    image=bpy.data.images.load(str(path));image.name=name
    if noncolor:image.colorspace_settings.name='Non-Color'
    image.pack();node=nt.nodes.new('ShaderNodeTexImage');node.name=name;node.image=image;node.extension='CLIP';nt.links.new(uv,node.inputs['Vector']);return node
def apply(key):
    o=bpy.data.objects[r9.WOOD];old=bpy.data.materials[r9.PAINT];mat=old.copy();mat.name=MAT
    add_uv(o);nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');field=nt.nodes['SHCDE_Team_Color'].outputs[0]
    uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=UV
    if key=='chi_rho':
        layout=json.loads((HERE/'chi_layout.json').read_text());factor=layout['uv_uniform_scale']
        scale=nt.nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.name='Equal_axis_Chi_Rho_scale';scale.inputs[1].default_value=(factor,factor,1);nt.links.new(uv.outputs['UV'],scale.inputs[0])
        offset=nt.nodes.new('ShaderNodeVectorMath');offset.operation='ADD';offset.inputs[1].default_value=((1-factor)/2,(1-factor)/2,0);nt.links.new(scale.outputs[0],offset.inputs[0])
        tex=texture(nt,HERE/'_source/Red_Chi_Rho_sign.png','Original_Hoplite_Chi_Rho',offset.outputs[0])
        assert hashlib.sha256(tex.image.packed_file.data).hexdigest()=='63f4ea3c9e1feddef0315feb1872fc732e7ce511e23697b4cd3e25061771ffa1'
        split=nt.nodes.new('ShaderNodeSeparateColor');split.mode='RGB';nt.links.new(tex.outputs['Color'],split.inputs[0])
        alpha=nt.nodes.new('ShaderNodeMapRange');alpha.name='Original_Hoplite_red_key';alpha.clamp=True;alpha.inputs['From Min'].default_value=.025;alpha.inputs['From Max'].default_value=.055;nt.links.new(split.outputs['Green'],alpha.inputs['Value']);fixed=alpha.outputs['Result']
    else:
        tex=texture(nt,HERE/'artwork'/f'{key}.png','Hoplite_round_artwork',uv.outputs['UV']);fixed=tex.outputs['Alpha']
    if key=='scalloped_star':
        tone=texture(nt,HERE/'artwork/scalloped_star_tone.png','Team_eligible_border_tone',uv.outputs['UV'],True)
        mul=nt.nodes.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;nt.links.new(field,mul.inputs[1]);nt.links.new(tone.outputs['Color'],mul.inputs[2]);field=mul.outputs[0]
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='Fixed_pattern_over_team_field';nt.links.new(fixed,mix.inputs[0]);nt.links.new(field,mix.inputs[1]);nt.links.new(tex.outputs['Color'],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
    invert=nt.nodes.new('ShaderNodeMath');invert.operation='SUBTRACT';invert.name='Pattern_team_eligibility';invert.inputs[0].default_value=1;nt.links.new(fixed,invert.inputs[1])
    attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_name='sprite_team'
    mask=nt.nodes.new('ShaderNodeMath');mask.operation='MULTIPLY';mask.name='Sprite_Team_Mask_R11';nt.links.new(attr.outputs['Fac'],mask.inputs[0]);nt.links.new(invert.outputs[0],mask.inputs[1])
    mat['sentinel_pattern']=key;mat['team_mask_output']='Sprite_Team_Mask_R11: sprite_team face mask times (1-fixed-art-alpha)'
    index=len(o.data.materials);o.data.materials.append(mat)
    for p in o.data.polygons:
        if p.material_index==o.data.materials.find(r9.PAINT):p.material_index=index
    config={'regions':[{'object':r9.WOOD,'material':MAT,'expected_faces':178}],'pixel_mask_node':'Sprite_Team_Mask_R11','fixed_art':'alpha excludes pattern from team tint; shaded star band remains eligible'}
    (HERE/key/'team_region.json').write_text(json.dumps(config,indent=2));return mat
def team(rgb):
    # R9 sets shared garment/legacy paint nodes; the copied pattern has its own field.
    r9.team(rgb);bpy.data.materials[MAT].node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value=(*(v*.67 for v in rgb),1)
def setup_after(key):
    old=r10.CANDIDATE
    try:r10.CANDIDATE=candidate(key);rig,cam=r10.setup_after()
    finally:r10.CANDIDATE=old
    h.render.HERE=HERE/key;h.render.HERE.mkdir(exist_ok=True)
    (h.render.HERE/'out').mkdir(exist_ok=True)
    return rig,cam
