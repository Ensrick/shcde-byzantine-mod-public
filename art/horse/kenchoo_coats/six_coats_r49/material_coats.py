"""Six opt-in horse coats; two new native shaders, original four UV coats intact."""
import sys
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import apply_coat as original

COATS=(*original.COATS,'Palomino','White')
PARAMETERS={
    'Palomino':{'body_srgb':(.65,.48,.265),'hair_srgb':(.77,.745,.66),'texture_power':.55},
    'White':{'body_srgb':(.735,.745,.75),'hair_srgb':(.48,.495,.505),'texture_power':.50},
}

def linear(color):
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in color)+(1.,)

def smooth(lo,hi,value):
    t=max(0.,min(1.,(value-lo)/(hi-lo)))
    return t*t*(3-2*t)

def semantic_hair(body):
    """Rest-mesh weights and locations identify a mane/tail region, no posing edits."""
    attr=body.data.attributes.get('R49_Horse_HairZone')
    if attr is None:attr=body.data.attributes.new('R49_Horse_HairZone','FLOAT','POINT')
    skin=body.data.attributes.get('R49_Horse_MuzzleZone')
    if skin is None:skin=body.data.attributes.new('R49_Horse_MuzzleZone','FLOAT','POINT')
    hoof=body.data.attributes.get('R49_Horse_HoofZone')
    if hoof is None:hoof=body.data.attributes.new('R49_Horse_HoofZone','FLOAT','POINT')
    groups={g.index:g.name for g in body.vertex_groups};counts={'mane':0,'tail':0,'forelock':0,'muzzle':0,'hooves':0}
    for v in body.data.vertices:
        x,y,z=v.co;w={groups[g.group]:g.weight for g in v.groups}
        center=1-smooth(.025,.080,abs(x))
        neck=sum(w.get(n,0.) for n in ('Neck1','Neck2','Neck3'))
        mane=neck*center
        tail=w.get('Back',0.)*center*smooth(.46,.60,y)
        forelock=w.get('Head',0.)*center*smooth(1.64,1.72,z)
        for key,val in (('mane',mane),('tail',tail),('forelock',forelock)):
            counts[key]+=val>.25
        attr.data[v.index].value=min(1.,max(mane,tail,forelock))
        skin.data[v.index].value=w.get('Head',0.)*smooth(-1.22,-1.30,y)
        hoof.data[v.index].value=min(1.,sum(w.get(n,0.) for n in ('FF.L','FF.R','FFB.L','FFB.R')))
        counts['muzzle']+=skin.data[v.index].value>.5
        counts['hooves']+=hoof.data[v.index].value>.5
    assert counts['muzzle']>10 and counts['hooves']>100,counts
    assert counts['mane']>10 and counts['tail']>10 and counts['forelock']>0,counts
    return counts

def math(nt,operation,a,b=None):
    node=nt.nodes.new('ShaderNodeMath');node.operation=operation;node.label='R49 '+operation
    for i,value in enumerate((a,b)):
        if value is None:continue
        if isinstance(value,(float,int)):node.inputs[i].default_value=value
        else:nt.links.new(value,node.inputs[i])
    return node.outputs[0]

def ramp(nt,value,low,high):
    node=nt.nodes.new('ShaderNodeMapRange');node.interpolation_type='SMOOTHERSTEP';node.clamp=True
    nt.links.new(value,node.inputs['Value']);node.inputs['From Min'].default_value=low
    node.inputs['From Max'].default_value=high
    return node.outputs['Result']

def mix(nt,a,b,factor=1.,mode='MIX'):
    node=nt.nodes.new('ShaderNodeMixRGB');node.blend_type=mode;node.label='R49 '+mode
    for i,value in enumerate((factor,a,b)):
        if isinstance(value,(float,int)):node.inputs[i].default_value=value
        elif isinstance(value,tuple):node.inputs[i].default_value=value
        else:nt.links.new(value,node.inputs[i])
    return node.outputs[0]

def apply_coat(body,coat,baseline):
    if coat not in COATS:raise ValueError(coat)
    # Restore the exact source material on every call, preventing stacked edits.
    body.data.materials[0]=baseline
    if coat in original.COATS:
        original.apply_coat(body,coat)
        return {'coat':coat,'kind':'existing UV coat','source_texture':body.data.materials[0].node_tree.nodes['Image Texture'].image.filepath}
    assert body.name==original.BODY and len(body.data.vertices)==7422
    assert body.data.uv_layers.active.name=='UVMap'
    counts=semantic_hair(body);material=baseline.copy();material.name='Horse_R49_'+coat
    body.data.materials[0]=material;nt=material.node_tree;p=PARAMETERS[coat]
    tex=nt.nodes['Image Texture'];tex.image=baseline.node_tree.nodes['Image Texture'].image
    bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(tex.outputs['Color'],bw.inputs['Color'])
    # The source albedo is sRGB; shader colour sockets carry linear RGB.
    # Keep its muscle/skin texture, compressing contrast enough to avoid chalky whites.
    lum=bw.outputs[0]
    texture=math(nt,'POWER',math(nt,'DIVIDE',lum,.066),p['texture_power'])
    texture=math(nt,'MINIMUM',math(nt,'MAXIMUM',texture,.48),1.35)
    target=mix(nt,linear(p['body_srgb']),texture,mode='MULTIPLY')
    fur=ramp(nt,lum,.007,.023)
    base=mix(nt,tex.outputs['Color'],target,fur)
    region=nt.nodes.new('ShaderNodeAttribute');region.attribute_name='R49_Horse_HairZone'
    hair_weight=math(nt,'MULTIPLY',region.outputs['Fac'],math(nt,'SUBTRACT',1.,ramp(nt,lum,.009,.036)))
    hair_detail=math(nt,'POWER',math(nt,'DIVIDE',lum,.007),.40)
    hair_detail=math(nt,'MINIMUM',math(nt,'MAXIMUM',hair_detail,.55),1.20)
    hair=mix(nt,linear(p['hair_srgb']),hair_detail,mode='MULTIPLY')
    color=mix(nt,base,hair,hair_weight)
    # Fur tint must not colour the exposed nose skin or the keratin hooves.
    skin=nt.nodes.new('ShaderNodeAttribute');skin.attribute_name='R49_Horse_MuzzleZone'
    color=mix(nt,color,tex.outputs['Color'],skin.outputs['Fac'])
    hoof=nt.nodes.new('ShaderNodeAttribute');hoof.attribute_name='R49_Horse_HoofZone'
    hoof_detail=math(nt,'POWER',math(nt,'DIVIDE',lum,.13),.3)
    hoof_detail=math(nt,'MINIMUM',math(nt,'MAXIMUM',hoof_detail,.55),1.20)
    hoof_color=mix(nt,linear((.28,.27,.25)),hoof_detail,mode='MULTIPLY')
    color=mix(nt,color,hoof_color,hoof.outputs['Fac'])
    bsdf=nt.nodes['Principled BSDF'];nt.links.new(color,bsdf.inputs['Base Color'])
    material['r49_coat']=coat;material['r49_source']='Original packed horse albedo; material-only colour remap'
    return {'coat':coat,'kind':'native shader, no painted sprites','parameters':p,'hair_region_vertices':counts,
        'protected':'source albedo, normal/specular nodes, UVs, topology, weights, rigs, tack, rider and team colour'}
