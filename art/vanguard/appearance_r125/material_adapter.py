"""Review-gated 3D-only Vanguard appearance adapter.

Reapply to each approved source action before rendering. New geometry is not
required. Exporters must use mask_material(), once per UNIQUE mesh datablock;
clearing materials on repeated instances otherwise erases their team flags.
"""
import bpy,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[3]
UV='Vanguard_R125_PaintProjection'
TEAM_NODE='R125_TeamTint'
MASK_NODE='R125_TeamRegion'
STRENGTH=.94

def artwork_path(artwork):
    """Canonical manifests use repository-relative paths, scratch ones absolute."""
    p=Path(artwork['path'])
    return p if p.is_absolute() else R/p

def install(artwork):
    """Change only existing shield/team/steel materials and shield paint UVs."""
    source=artwork_path(artwork);assert hashlib.sha256(source.read_bytes()).hexdigest()==artwork['sha256']
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    materials={m for o in meshes for m in o.data.materials if m}
    missing={m.get('team_images',{}).get('neutral') for m in materials if m.get('team_colour')}
    missing={n for n in missing if n and n not in bpy.data.images}
    if missing:
        donor=json.loads((R/'art/vanguard/animation_review/approved_guard_thrust_r49/manifest.json').read_text())
        p=Path(donor['scene']);assert hashlib.sha256(p.read_bytes()).hexdigest()==donor['sha256']
        with bpy.data.libraries.load(str(p),link=False) as (src,dst):
            assert missing.issubset(set(src.images));dst.images=sorted(missing)
    replacements={};allowed=[]
    for original in materials:
        isteam=bool(original.get('team_colour'))
        metal=original.name=='Vanguard_Nordwar_Scale_Original_PBR_R17' or original.name.startswith('Vanguard_Bold_Scratches_Helmet_R32_')
        if not (isteam or metal):continue
        mat=original.copy();mat.name=original.name+'_R125';replacements[original]=mat;allowed.append(original.name)
        nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        if isteam:
            neutral=mat.get('team_images',{}).get('neutral');assert neutral in bpy.data.images,(original.name,neutral)
            tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE');tex.image=bpy.data.images[neutral]
            field=bs.inputs['Base Color'].links[0].from_socket
            mul=nt.nodes.new('ShaderNodeMixRGB');mul.name=TEAM_NODE;mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1
            nt.links.new(field,mul.inputs[1]);nt.links.new(mul.outputs[0],bs.inputs['Base Color'])
        if metal:
            # Keep the normal/roughness/wear maps, reducing blue only in color.
            if original.name=='Vanguard_Nordwar_Scale_Original_PBR_R17':
                field=bs.inputs['Base Color'].links[0].from_socket
                hue=nt.nodes.new('ShaderNodeHueSaturation');hue.name='R125_Reduce_Blue_Steel';hue.inputs['Saturation'].default_value=.4
                nt.links.new(field,hue.inputs['Color']);nt.links.new(hue.outputs['Color'],bs.inputs['Base Color'])
            else:
                for n in nt.nodes:
                    if n.type=='MIX_RGB' and 'retain armor-matched steel color' in n.name:
                        old=list(n.inputs[1].default_value);grey=.2126*old[0]+.7152*old[1]+.0722*old[2]
                        n.inputs[1].default_value=(*[grey+.25*(v-grey) for v in old[:3]],old[3])
    # These are mesh datablock slots, not object slots. Touch each once.
    seen=set()
    for ob in meshes:
        data=ob.data
        if data.as_pointer() in seen:continue
        seen.add(data.as_pointer())
        for i,m in enumerate(data.materials):
            if m in replacements:data.materials[i]=replacements[m]
    face=replacements[bpy.data.materials['Kite_Shield_Leather']]
    nt=face.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    teamfield=bs.inputs['Base Color'].links[0].from_socket
    neutralfield=nt.nodes[TEAM_NODE].inputs[1].links[0].from_socket
    image=bpy.data.images.load(str(source),check_existing=False);image.name='Vanguard_R125_Paint';image.pack()
    uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=UV
    scale=nt.nodes.new('ShaderNodeVectorMath');scale.name='R125_PaintScale';scale.operation='MULTIPLY';scale.inputs[1].default_value=(1,1,1);nt.links.new(uv.outputs['UV'],scale.inputs[0])
    offset=nt.nodes.new('ShaderNodeVectorMath');offset.name='R125_PaintOffset';offset.operation='ADD';nt.links.new(scale.outputs[0],offset.inputs[0])
    tex=nt.nodes.new('ShaderNodeTexImage');tex.name='R125_ExistingPaint';tex.image=image;tex.extension='CLIP';nt.links.new(offset.outputs[0],tex.inputs['Vector'])
    grain=nt.nodes.new('ShaderNodeMixRGB');grain.name='R125_PaintGrain';grain.blend_type='MULTIPLY';grain.inputs[0].default_value=1
    nt.links.new(neutralfield,grain.inputs[1]);nt.links.new(tex.outputs['Color'],grain.inputs[2])
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='R125_PaintedLeather';nt.links.new(tex.outputs['Alpha'],mix.inputs[0]);nt.links.new(teamfield,mix.inputs[1]);nt.links.new(grain.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
    mask=nt.nodes.new('ShaderNodeMath');mask.name=MASK_NODE;mask.operation='SUBTRACT';mask.inputs[0].default_value=1;nt.links.new(tex.outputs['Alpha'],mask.inputs[1])
    face['team_mask_node']=MASK_NODE;face['paint_pattern']=artwork['key'];face['team_mask_strength']=STRENGTH
    shield_meshes={o.data for o in meshes if any(m==face for m in o.data.materials)}
    for data in shield_meshes:
        layer=data.uv_layers.get(UV) or data.uv_layers.new(name=UV)
        # Exact front leather bounds measured on the current downloaded kite.
        for i,loop in enumerate(data.loops):
            p=data.vertices[loop.vertex_index].co
            layer.data[i].uv=((p.x+.260509759)/.521019608,(p.z+.815146685)/1.163746745)
    set_team((.80,.109,.219))
    return {'allowed_materials':allowed,'shield_meshes':[m.name for m in shield_meshes],'new_uv':UV,'pattern':artwork['key'],'mask_strength':STRENGTH}

def set_team(rgb):
    """None is neutral export; RGB is approximate palette review, not live proof."""
    color=(1,1,1) if rgb is None else tuple(((1-STRENGTH)+STRENGTH*v)**2.2 for v in rgb)
    for mat in bpy.data.materials:
        if mat.node_tree and TEAM_NODE in mat.node_tree.nodes:mat.node_tree.nodes[TEAM_NODE].inputs[2].default_value=(*color,1)

def set_pattern(artwork):
    p=artwork_path(artwork);assert hashlib.sha256(p.read_bytes()).hexdigest()==artwork['sha256']
    image=bpy.data.images.load(str(p),check_existing=False);image.name='Vanguard_R125_'+artwork['key'];image.pack()
    for mat in bpy.data.materials:
        if mat.node_tree and 'R125_ExistingPaint' in mat.node_tree.nodes:
            nt=mat.node_tree;tex=nt.nodes['R125_ExistingPaint'];tex.image=image;mat['paint_pattern']=artwork['key']
            alpha=tex.outputs['Alpha'];color=tex.outputs['Color']
            nt.nodes['R125_PaintScale'].inputs[1].default_value=(1,1,1);nt.nodes['R125_PaintOffset'].inputs[1].default_value=(0,0,0)
            if artwork.get('shader_key')=='chi_rho_red_background':
                # Identical green-channel key to the accepted original shader.
                split=nt.nodes.get('R125_ChiKeySplit') or nt.nodes.new('ShaderNodeSeparateColor');split.name='R125_ChiKeySplit';split.mode='RGB';nt.links.new(tex.outputs['Color'],split.inputs[0])
                key=nt.nodes.get('R125_ChiKeyRange') or nt.nodes.new('ShaderNodeMapRange');key.name='R125_ChiKeyRange';key.clamp=True;key.inputs['From Min'].default_value=.025;key.inputs['From Max'].default_value=.055;nt.links.new(split.outputs['Green'],key.inputs['Value']);alpha=key.outputs['Result']
                size=.7;nt.nodes['R125_PaintScale'].inputs[1].default_value=(.521019608/size,1.163746745/size,1)
                nt.nodes['R125_PaintOffset'].inputs[1].default_value=(.5-.260509759/size,.5+(-.815146685+.18)/size,0)
                if artwork.get('white_paint'):
                    white=nt.nodes.get('R125_WhiteChi') or nt.nodes.new('ShaderNodeRGB');white.name='R125_WhiteChi';white.outputs[0].default_value=(.84,.833,.715,1);color=white.outputs[0]
            nt.links.new(alpha,nt.nodes['R125_PaintedLeather'].inputs[0]);nt.links.new(alpha,nt.nodes[MASK_NODE].inputs[1]);nt.links.new(color,nt.nodes['R125_PaintGrain'].inputs[2])

def mask_material(original):
    """Production-compatible 3D mask: fixed paint stays black, leather is red."""
    if original and original.node_tree and original.get('team_mask_node'):
        mat=original.copy();mat.name='R125_Mask_'+original.name;nt=mat.node_tree
        node=nt.nodes[original['team_mask_node']]
        mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=float(original.get('team_mask_strength',STRENGTH));nt.links.new(node.outputs[0],mul.inputs[0])
        comb=nt.nodes.new('ShaderNodeCombineColor');nt.links.new(mul.outputs[0],comb.inputs['Red'])
        em=nt.nodes.new('ShaderNodeEmission');nt.links.new(comb.outputs[0],em.inputs['Color'])
        out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');nt.links.new(em.outputs[0],out.inputs['Surface'])
        return mat
    strength=float(original.get('team_mask_strength',STRENGTH)) if original and original.get('team_colour') else 0
    name='R125_ConstantMask_'+str(strength);mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear();em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(strength,0,0,1)
    out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(em.outputs[0],out.inputs['Surface']);return mat

def apply_mask(objects):
    originals={o.data:tuple(o.data.materials) for o in objects}
    for data,mats in originals.items():
        # Clearing the collection silently resets every face's material_index
        # to zero. Replace slots in place, once per unique shared datablock.
        if not mats:data.materials.append(mask_material(None))
        else:
            for i,m in enumerate(mats):data.materials[i]=mask_material(m)
    return originals

def restore_mask(originals):
    for data,mats in originals.items():
        if not mats:data.materials.pop(index=0)
        else:
            assert len(data.materials)==len(mats)
            for i,mat in enumerate(mats):data.materials[i]=mat
