"""Compare all source shader nodes and edges, permitting the declared gamma."""
from audit import c
def value(s):
    x=getattr(s,'default_value',None)
    if isinstance(x,(str,int,float,bool)) or x is None:return x
    try:return list(x)
    except TypeError:return str(x)
def normalized_shader(m,strip_gamma=False):
    tree=m.node_tree;g=tree.nodes.get('R108_Steel_Dark_Midtone_Lift');nodes=[]
    for n in tree.nodes:
        if strip_gamma and n==g:continue
        entry={'name':n.name,'type':n.bl_idname,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None,
               'inputs':[value(s) for s in n.inputs],'outputs':[value(s) for s in n.outputs],
               'attributes':{k:getattr(n,k) for k in ['blend_type','data_type','operation','clamp','clamp_factor','clamp_result','invert','space','uv_map','interpolation','extension','projection','noise_dimensions','normalize'] if hasattr(n,k)}}
        if n.type=='VALTORGB':entry['ramp']={'mode':n.color_ramp.color_mode,'interpolation':n.color_ramp.interpolation,
            'hue':n.color_ramp.hue_interpolation,'elements':[(e.position,list(e.color)) for e in n.color_ramp.elements]}
        nodes.append(entry)
    links=[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in tree.links if not(strip_gamma and (l.from_node==g or l.to_node==g))]
    if strip_gamma:
        assert g and len(g.inputs['Color'].links)==len(g.outputs['Color'].links)==1
        assert abs(g.inputs['Gamma'].default_value-.85)<1e-7
        a=g.inputs['Color'].links[0];b=g.outputs['Color'].links[0]
        assert a.from_node.name=='R33_Keep_Native_Texture' and b.to_node.name=='Principled BSDF' and b.to_socket.name=='Base Color'
        links.append((a.from_node.name,a.from_socket.identifier,b.to_node.name,b.to_socket.identifier))
    return c.digest({'use_nodes':m.use_nodes,'diffuse':list(m.diffuse_color),'nodes':sorted(nodes,key=lambda n:n['name']),'links':sorted(links)})
