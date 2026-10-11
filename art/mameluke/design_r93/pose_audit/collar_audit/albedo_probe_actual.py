"""Correct actual OBJECT-linked skin material diagnostic; no saved candidate."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent),str(H.parents[1])]
import fit,append_authored_neck,neck_collar_fit
fit.open_source();fit.restore_original_neck_and_skull();append_authored_neck.apply(bpy.data.objects[fit.HEAD],1.49);fit.upright_native_neck(.015);head=bpy.data.objects[fit.HEAD];tor=bpy.data.objects[fit.TORSO];neck_collar_fit.apply(head,tor,fit.head_frame())
slot=head.material_slots[0];assert slot.link=='OBJECT';source=slot.material;m=source.copy();m.name='DIAGNOSTIC actualOBJECT material constant/unlit';slot.material=m;nodes=m.node_tree.nodes;links=m.node_tree.links;bs=nodes.get('Principled BSDF');output=nodes.get('Material Output');assert bs and output
original_color=tuple(bs.inputs['Base Color'].default_value);original_links=[l.from_socket for l in bs.inputs['Base Color'].links]
for link in list(bs.inputs['Base Color'].links):links.remove(link)
bs.inputs['Base Color'].default_value=(.28,.15,.085,1)
for ob in bpy.context.scene.objects:
 if ob.type in ['MESH','CURVE'] and ob not in [head,tor]:ob.hide_render=True
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/pose_audit/collar_audit/albedo_actual');O.mkdir(parents=True,exist_ok=True);cam=fit.setup_render(10);rows=[]
rows.append(fit.render(cam,O/'constant_albedo_back.png',(0,-1,-.05),.56,(0,-.29,2.07),600))
for link in list(output.inputs['Surface'].links):links.remove(link)
em=nodes.new('ShaderNodeEmission');em.inputs['Strength'].default_value=1
if original_links:links.new(original_links[0],em.inputs['Color'])
else:em.inputs['Color'].default_value=original_color
links.new(em.outputs['Emission'],output.inputs['Surface']);rows.append(fit.render(cam,O/'original_albedo_unlit_back.png',(0,-1,-.05),.56,(0,-.29,2.07),600));(H/'albedo_actual_receipt.json').write_text(json.dumps(dict(diagnostic_only=True,source_actual_material=source.name,slot_link=slot.link,source_data_material=head.data.materials[0].name,original_base_color=original_color,original_color_socket_names=[s.node.name+':'+s.name for s in original_links],source_geometry_unchanged=True,no_native_save=True,renders=rows),indent=2));print('## actualOBJECT albedo proof',source.name,original_color,flush=True)
