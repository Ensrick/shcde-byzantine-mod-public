"""Actual trouser materials and two-team review, no saved pose edits."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();m=json.loads((H/'manifest.json').read_text());path=Path(m['candidate']);assert sha(path)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
for o in sc.objects:
 if o.type=='MESH' and o.name.startswith('Mameluke_Original_Round_'):o.hide_render=True
cam=gk.ensure_camera('Mameluke_Trouser_R20_Review');out=H/'review';out.mkdir(exist_ok=True);receipt=[]
def render(name,target,d,size,res=(700,850)):
 gk.aim_camera(cam,Vector(target),Vector(d).normalized(),size);p=out/f'{name}.png';gk.render_png(cam,p,res);receipt.append({'name':name,'sha256':sha(p)});print('## rendered',name,flush=True)
render('red_mounted',(0,-.05,1.36),(-.6,1,-.08),3.4)
render('red_front',(0,-.35,1.65),(0,1,-.08),2.3)
render('red_detail',(.20,-.20,1.29),(-.6,1,-.14),1.18,(800,800))
render('red_side',(0,-.25,1.65),(-1,0,-.08),2.3)
mat=bpy.data.materials[m['changed_material']];nt=mat.node_tree;output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');old=output.inputs['Surface'].links[0].from_socket
em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(.8,.002,.002,1)
mix=nt.nodes.new('ShaderNodeMixShader');mask=next(n for n in nt.nodes if n.name=='Only verified trouser faces R20').inputs[0].links[0].from_socket;nt.links.new(mask,mix.inputs[0]);nt.links.new(old,mix.inputs[1]);nt.links.new(em.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],output.inputs['Surface'])
render('anatomy_mask',(0,-.35,1.65),(0,1,-.08),2.3);nt.links.new(old,output.inputs['Surface'])
for material in bpy.data.materials:
 if material.use_nodes:
  team=material.node_tree.nodes.get('SHCDE_Team_Color')
  if team:team.outputs[0].default_value=(.045,.09,.32,1)
render('blue_mounted',(0,-.05,1.36),(-.6,1,-.08),3.4)
assert sha(path)==m['candidate_sha256']
(out/'media_receipt.json').write_text(json.dumps({'candidate_sha256':m['candidate_sha256'],'renderer':'Cycles 12 samples, hoplite-b production lights, Standard display','views':receipt,'scope':'Trouser material only; shield hidden only in unsaved review, actual R19 arm preserved; no sprites or game install'},indent=2))
