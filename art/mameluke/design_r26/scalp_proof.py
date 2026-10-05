import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')];import gear_kit as gk,render_sprites as rs
m=json.loads((H/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['candidate']);F=Matrix(m['head_frame']);Fi=F.inverted();head=bpy.data.objects['CC0_Head_Only']
for mod in head.modifiers:
 if mod.name=='Hide_scalp_covered_by_helmet_R26':mod.show_viewport=False;mod.show_render=False
bpy.context.view_layer.update();co,tris=gk.world_mesh(head);assert len(co)==len(head.data.vertices)==1603;q=np.array([Fi@Vector(p) for p in co]);ids=np.where((q[:,1]>.02)&(q[:,2]>.06)&(np.abs(q[:,0])<.115))[0].tolist();assert 10<len(ids)<800
head.data=head.data.copy();mat=bpy.data.materials.new('Temporary scalp region proof');mat.use_nodes=True;nt=mat.node_tree;em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(1,.001,.001,1);nt.links.new(em.outputs[0],nt.nodes['Material Output'].inputs['Surface']);head.data.materials.append(mat);chosen=set(ids)
for p in head.data.polygons:
 if any(i in chosen for i in p.vertices):p.material_index=len(head.data.materials)-1
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R26 scalp proof');gk.aim_camera(cam,Vector((.01,-.33,2.27)),Vector((0,-1,-.06)).normalized(),.73);gk.render_png(cam,H/'review/scalp_identification.png',(600,650));record={'source_sha256':m['source_sha256'],'checked_candidate_sha256':m['candidate_sha256'],'object':head.name,'vertices':ids,'count':len(ids),'predicate_head_local':'rear Y > .02 m, Z > .06 m, abs(X) < .115 m; leave face, neck and lateral ears','scope':'Covered scalp only; selection proof is unsaved'};(H/'scalp_selection.json').write_text(json.dumps(record,indent=2));print('## selected covered scalp',len(ids),flush=True)
