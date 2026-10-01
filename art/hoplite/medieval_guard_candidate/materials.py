"""Reconnect the supplied diffuse/normal/spec/gloss maps to their original UVs."""
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
MAPS={0:('Char','Char_Diff.jpg'),1:('Undergarment','Undergarment_Diffuse.jpg'),
      2:('Vambrace','Vambrace_Diffuse.jpg'),3:('Shoulder','Shoulder_Diff.jpg'),
      4:('Helmet','Helmet_Diff.jpg'),5:('Vest','Vest_Diff.jpg'),7:('Boot','Boot_Diff.jpg')}

def apply(obj):
    report=[]
    for index,(stem,diffuse) in MAPS.items():
        material=obj.data.materials[index]
        material.use_nodes=True
        nodes=material.node_tree.nodes;links=material.node_tree.links
        nodes.clear()
        shader=nodes.new('ShaderNodeBsdfPrincipled');output=nodes.new('ShaderNodeOutputMaterial')
        links.new(shader.outputs['BSDF'],output.inputs['Surface'])
        shader.inputs['Metallic'].default_value=.12 if index in (3,4,5,7) else 0
        shader.inputs['Roughness'].default_value=.65
        for role,name in [('diffuse',diffuse),('normal',stem+'_Norm.jpg'),('gloss',stem+'_Gloss.jpg'),('specular',stem+'_Spec.jpg')]:
            path=HERE/'source/unpacked'/name
            image=bpy.data.images.load(str(path),check_existing=True)
            image.colorspace_settings.name='sRGB' if role=='diffuse' else 'Non-Color'
            texture=nodes.new('ShaderNodeTexImage');texture.name=role;texture.image=image
            if role=='diffuse':links.new(texture.outputs['Color'],shader.inputs['Base Color'])
            elif role=='normal':
                normal=nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.7
                links.new(texture.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],shader.inputs['Normal'])
            elif role=='gloss':
                mapping=nodes.new('ShaderNodeMapRange')
                mapping.inputs['From Min'].default_value=0;mapping.inputs['From Max'].default_value=1
                mapping.inputs['To Min'].default_value=.85;mapping.inputs['To Max'].default_value=.35
                links.new(texture.outputs['Color'],mapping.inputs['Value']);links.new(mapping.outputs['Result'],shader.inputs['Roughness'])
            else:links.new(texture.outputs['Color'],shader.inputs['Specular IOR Level'])
        material.name='Guard_'+stem
        report.append({'source_slot':index,'material':material.name,'maps':stem,'metallic_proposal':shader.inputs['Metallic'].default_value})
    return report
