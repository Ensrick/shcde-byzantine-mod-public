"""Read-only neck material/UV/color/sharp-edge evidence, no renders/saves."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent),str(H.parents[1])]
import fit,append_authored_neck,neck_collar_fit,neck_normals
fit.open_source();fit.restore_original_neck_and_skull();append_authored_neck.apply(bpy.data.objects[fit.HEAD],1.49);fit.upright_native_neck(.015);o=bpy.data.objects[fit.HEAD];neck_collar_fit.apply(o,bpy.data.objects[fit.TORSO],fit.head_frame());me=o.data;out={'materials':[],'attributes':[],'modifiers':[]}
for m in me.materials:
 if not m:continue
 out['materials'].append(dict(name=m.name,nodes=[dict(name=n.name,type=n.type,inputs={p.name:repr(p.default_value) for p in n.inputs if hasattr(p,'default_value')},image=n.image.filepath if n.type=='TEX_IMAGE' and n.image else None) for n in m.node_tree.nodes] if m.use_nodes else [],links=[dict(from_node=l.from_node.name,from_socket=l.from_socket.name,to_node=l.to_node.name,to_socket=l.to_socket.name) for l in m.node_tree.links] if m.use_nodes else[]))
for a in me.attributes:out['attributes'].append(dict(name=a.name,type=a.data_type,domain=a.domain,count=len(a.data)))
for m in o.modifiers:out['modifiers'].append(dict(name=m.name,type=m.type,render=m.show_render,viewport=m.show_viewport))
out['polygon_materials']=sorted(set(p.material_index for p in me.polygons));out['sharp_face_count']=sum(not p.use_smooth for p in me.polygons);sharp=me.attributes.get('sharp_edge');out['sharp_edges']=sum(d.value for d in sharp.data) if sharp else 0
out['color_attributes']={a.name:dict(domain=a.domain,type=a.data_type,unique=np.unique(np.array([p.color[:] for p in a.data]),axis=0).tolist()) for a in me.color_attributes};(H/'material_probe.json').write_text(json.dumps(out,separators=(',',':')));print('## materialprobe',out['polygon_materials'],out['sharp_face_count'],out['sharp_edges'],flush=True)
