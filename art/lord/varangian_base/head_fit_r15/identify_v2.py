import bpy,sys,json
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod'); out=Path('C:/CodexArtBackups/lord-varangian/head_fit_r15')
scene=bpy.context.scene; scene.frame_set(660)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; H=rig.matrix_world@rig.pose.bones['Head'].matrix
head=bpy.data.objects['CC0_Head_Only']; rows={}
for name in ['CC0_Head_Only','Male_Peasant_Body','Varangian_Armour_Torso']:
 ob=bpy.data.objects[name]; masks=[m for m in ob.modifiers if m.type in ('MASK','NODES')]; flags=[(m,m.show_viewport,m.show_render) for m in masks if m.type=='MASK']
 for m in masks: m.show_viewport=False;m.show_render=False
 bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
 assert len(mesh.vertices)==len(ob.data.vertices),(name,len(mesh.vertices),len(ob.data.vertices))
 rows[name]=dict(world=[list(ev.matrix_world@v.co) for v in mesh.vertices],head_local=[list(H.inverted()@ev.matrix_world@v.co) for v in mesh.vertices],groups=[g.name for g in ob.vertex_groups],weights=[[ [g.group,g.weight] for g in v.groups] for v in ob.data.vertices],masks=[dict(name=m.name,group=m.vertex_group,invert=m.invert_vertex_group) for m in masks if m.type=='MASK'],faces=[list(p.vertices) for p in ob.data.polygons])
 ev.to_mesh_clear()
 for m,a,b in flags:m.show_viewport=a;m.show_render=b
(out/'anatomy.json').write_text(json.dumps(rows))
# False-colour inspection only, source never saved.
for name,col in [('Male_Peasant_Body',(0,1,0,1)),('Varangian_Armour_Torso',(1,0,1,1)),('CC0_Head_Only',(0,.3,1,1))]:
 ob=bpy.data.objects[name];mat=bpy.data.materials.new('Diagnostic '+name);mat.use_nodes=True;n=mat.node_tree.nodes;n.clear();em=n.new('ShaderNodeEmission');em.inputs[0].default_value=col;output=n.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs[0],output.inputs[0])
 for s in ob.material_slots:s.link='OBJECT';s.material=mat
src=Path('C:/CodexArtBackups/lord-varangian/head_closeup_2026-10-10/render_head_closeup.py').read_text()
src=src.replace("out=Path('C:/CodexArtBackups/lord-varangian/head_closeup_2026-10-10')","out=Path('C:/CodexArtBackups/lord-varangian/head_fit_r15')").replace('rs.setup_render(config,64)','rs.setup_render(config,4)').replace('(1200,1200)','(640,640)').replace("out/'Lord_Head_Helmet_Closeup.png'","out/'identification.png'")
exec(compile(src,'diagnostic_render','exec'))

