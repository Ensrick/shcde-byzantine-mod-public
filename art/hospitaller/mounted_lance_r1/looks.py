"""Fabric-bound order emblems and editable quartering, without generated art."""
import bpy
import numpy as np


def glyph(kind, size=512):
    y, x = np.mgrid[-1:1:complex(size), -1:1:complex(size)]
    if kind == "jerusalem":
        a = ((abs(x) < .085) & (abs(y) < .70)) | ((abs(y) < .085) & (abs(x) < .70))
        a |= ((abs(abs(y)-.68) < .07) & (abs(x) < .26))
        a |= ((abs(abs(x)-.68) < .07) & (abs(y) < .26))
        for sx in (-.43, .43):
            for sy in (-.43, .43):
                a |= ((abs(x-sx)<.038) & (abs(y-sy)<.15)) | ((abs(y-sy)<.038) & (abs(x-sx)<.15))
    elif kind == "hospitaller":
        # Four equal forked arms, kept distinct from the Templar cross.
        a = np.zeros(x.shape, dtype=bool)
        for u, v in ((x,y),(-x,y),(y,x),(-y,x)):
            a |= (u>=0) & (u<=.77) & (abs(v)<u*.55+.045) & (u<.60+abs(v)*.50)
    else:
        a = ((abs(x)<.12+abs(y)*.37) & (abs(y)<.72)) | ((abs(y)<.12+abs(x)*.37) & (abs(x)<.72))
    rgba = np.ones((size,size,4), dtype=np.float32)
    rgba[:,:,:3] = a[:,:,None]
    image = bpy.data.images.new("Mounted " + kind + " own emblem", size, size, alpha=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(rgba.ravel()); image.update(); image.pack()
    return image


def math(nodes, links, operation, a, b=None):
    node = nodes.new("ShaderNodeMath"); node.operation = operation
    for i, value in enumerate((a,b)):
        if value is None:
            continue
        if isinstance(value, (float,int)):
            node.inputs[i].default_value = value
        else:
            links.new(value, node.inputs[i])
    return node.outputs[0]


def quarter(nodes, links, uv_name):
    uv = nodes.new("ShaderNodeUVMap"); uv.uv_map = uv_name
    sep = nodes.new("ShaderNodeSeparateXYZ"); links.new(uv.outputs[0],sep.inputs[0])
    x = math(nodes,links,"GREATER_THAN",sep.outputs["X"],.5)
    y = math(nodes,links,"GREATER_THAN",sep.outputs["Y"],.5)
    return math(nodes,links,"COMPARE",x,y)


def mix(nodes, links, factor, a, b):
    node=nodes.new("ShaderNodeMixRGB"); node.blend_type="MIX"
    if isinstance(factor,(float,int)):
        node.inputs[0].default_value=factor
    else:
        links.new(factor,node.inputs[0])
    for socket,value in ((node.inputs[1],a),(node.inputs[2],b)):
        if hasattr(value,"node"):
            links.new(value,socket)
        else:
            socket.default_value=tuple(value)+(1,) if len(value)==3 else value
    return node.outputs[0]


def rider_material(base, style, rgb, emblem, surface_uv):
    mat=base.copy(); mat.name=base.name+" | mounted "+style
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    original_uv=nodes.new("ShaderNodeUVMap");original_uv.uv_map=surface_uv
    # Added appearance UVs must not retarget implicit donor texture coordinates.
    for node in nodes:
        if node.type=="TEX_IMAGE" and not node.inputs["Vector"].is_linked:
            links.new(original_uv.outputs[0],node.inputs["Vector"])
        elif node.type=="NORMAL_MAP" and node.space=="TANGENT":
            node.uv_map=surface_uv
    shader=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    source=shader.inputs["Base Color"].links[0].from_socket
    cross_node=source.node if source.node.type=="MIX_RGB" else None
    for node in nodes:
        if node.type=="TEX_IMAGE" and node.image and "recovered print" in node.image.name:
            node.image=emblem
    cloth_tex=next(n for n in nodes if n.type=="TEX_IMAGE" and n.image and "cloth UV mask candidate" in n.image.name)
    cloth=cloth_tex.outputs["Color"]
    if "Body" in base.name:
        anatomical=nodes.new("ShaderNodeVertexColor");anatomical.layer_name="Mounted textile anatomy gate"
        cloth=math(nodes,links,"MULTIPLY",cloth,anatomical.outputs["Color"])
    print_mask=math(nodes,links,"MULTIPLY",cross_node.inputs[0].links[0].from_socket,cloth) if cross_node else None
    if style=="hospitaller":
        # R4-like deep dye response; the mounted trial does not overwrite R4.
        colored=mix(nodes,links,1,(0,0,0),(*[v*.07 for v in rgb],1))
        diffuse=cross_node.inputs[1].links[0].from_socket if cross_node else source
        multiply=nodes.new("ShaderNodeMixRGB"); multiply.blend_type="MULTIPLY"; multiply.inputs[0].default_value=1
        links.new(diffuse,multiply.inputs[1]); links.new(colored,multiply.inputs[2])
        dyed=mix(nodes,links,cloth,diffuse,multiply.outputs[0])
        result=mix(nodes,links,print_mask,dyed,(.8,.8,.8,1)) if cross_node else dyed
    elif style=="jerusalem":
        field=quarter(nodes,links,"Jerusalem quarter UV")
        diffuse=cross_node.inputs[1].links[0].from_socket if cross_node else source
        dyed=nodes.new("ShaderNodeMixRGB"); dyed.blend_type="MULTIPLY"; dyed.inputs[0].default_value=1
        links.new(diffuse,dyed.inputs[1]); dyed.inputs[2].default_value=(*rgb,1)
        cloth_result=mix(nodes,links,field,diffuse,dyed.outputs[0])
        result=mix(nodes,links,cloth,diffuse,cloth_result)
        if cross_node:
            opposite=mix(nodes,links,field,(*[v*.8 for v in rgb],1),(.8,.8,.8,1))
            result=mix(nodes,links,print_mask,result,opposite)
    else:
        if cross_node:
            cross_node.inputs[2].default_value=(*[v*.8 for v in rgb],1)
        result=source
    links.new(result,shader.inputs["Base Color"])
    return mat


def textile_gate(obj):
    if obj.name!="Body":
        return
    layer=obj.data.color_attributes.get("Mounted textile anatomy gate") or obj.data.color_attributes.new(
        name="Mounted textile anatomy gate",type="FLOAT_COLOR",domain="CORNER")
    excluded={g.index for g in obj.vertex_groups if any(n in g.name for n in ("Head","Neck","ForeArm","Hand","Arm"))}
    for loop in obj.data.loops:
        vertex=obj.data.vertices[loop.vertex_index]
        value=0.0 if sum(g.weight for g in vertex.groups if g.group in excluded)>.025 else 1.0
        layer.data[loop.index].color=(value,value,value,1)


def fabric(name, style, rgb, emblem=None, mail=False):
    mat=bpy.data.materials.new(name); mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    shader=nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value=.78 if not mail else .55
    shader.inputs["Specular IOR Level"].default_value=.16 if not mail else .35
    shader.inputs["Metallic"].default_value=.65 if mail else 0
    uv=nodes.new("ShaderNodeUVMap"); uv.uv_map="Fabric UV"
    if mail:
        sep=nodes.new("ShaderNodeSeparateXYZ");links.new(uv.outputs[0],sep.inputs[0])
        x=math(nodes,links,"SUBTRACT",math(nodes,links,"FRACT",math(nodes,links,"MULTIPLY",sep.outputs["X"],130)),.5)
        y=math(nodes,links,"SUBTRACT",math(nodes,links,"FRACT",math(nodes,links,"MULTIPLY",sep.outputs["Y"],130)),.5)
        square=math(nodes,links,"ADD",math(nodes,links,"MULTIPLY",x,x),math(nodes,links,"MULTIPLY",y,y))
        distance=math(nodes,links,"SQRT",square)
        ring=math(nodes,links,"MULTIPLY",math(nodes,links,"GREATER_THAN",distance,.27),math(nodes,links,"LESS_THAN",distance,.43))
        color=mix(nodes,links,ring,(.04,.045,.05,1),(.22,.24,.26,1))
        bump=nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=.6;bump.inputs["Distance"].default_value=.0015
        links.new(ring,bump.inputs["Height"]);links.new(bump.outputs[0],shader.inputs["Normal"])
    else:
        white=(.67,.67,.64,1);team=(*rgb,1)
        cross=nodes.new("ShaderNodeTexImage");cross.image=emblem;cross.extension="CLIP"
        emblem_uv=nodes.new("ShaderNodeUVMap");emblem_uv.uv_map="Emblem UV";links.new(emblem_uv.outputs[0],cross.inputs[0])
        if style=="jerusalem":
            field=quarter(nodes,links,"Jerusalem quarter UV")
            base=mix(nodes,links,field,white,team);print_color=mix(nodes,links,field,team,white)
        elif style=="hospitaller":
            base=(*[v*.05 for v in rgb],1);print_color=(.80,.80,.80,1)
        else:
            base=white;print_color=team
        color=mix(nodes,links,cross.outputs["Color"],base,print_color)
        noise=nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=230;noise.inputs["Detail"].default_value=2
        links.new(uv.outputs[0],noise.inputs[0])
        bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.18;bump.inputs["Distance"].default_value=.001
        links.new(noise.outputs["Fac"],bump.inputs["Height"]);links.new(bump.outputs[0],shader.inputs["Normal"])
    links.new(color,shader.inputs["Base Color"])
    return mat
