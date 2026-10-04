"""Matched actual Cycles material review and red/blue model tint proof."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());(H/'review').mkdir(exist_ok=True);receipt=[]
for state in (('after',) if '--after-only' in sys.argv else ('before','after')):
 path=Path(m['source'] if state=='before' else m['candidate']);assert sha(path)==m['source_sha256' if state=='before' else 'candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(path));rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False;sc.render.threads=2;cam=gk.ensure_camera('R17_Textile_Material_Review')
 # Rejected shield hidden only in unsaved cloth-review scenes; replacement/grip pending asset identification.
 for ob in sc.objects:
  if ob.type=='MESH' and ob.name.startswith('Mameluke_Original_Round_'):ob.hide_render=True
 def render(name,center,d,size,res=(650,760)):
  gk.aim_camera(cam,Vector(center),Vector(d).normalized(),size);p=H/'review'/f'{state}_{name}.png';gk.render_png(cam,p,res);receipt.append({'state':state,'name':name,'path':str(p),'sha256':sha(p)});print('## render',state,name,flush=True)
 if state=='before':
  render('quarter',(0,-.35,1.82),(-.6,1,-.08),1.9)
  render('detail',(0,-.35,2.01),(-.6,1,-.08),1.1,(800,800));continue
 for name,d in [('front',(0,1,-.08)),('quarter',(-.6,1,-.08)),('side',(-1,0,-.08)),('rear',(0,-1,-.08))]:render(name,(0,-.35,1.82),d,1.9)
 render('detail',(0,-.35,2.01),(-.6,1,-.08),1.1,(800,800))
 render('mounted',(0,-.05,1.36),(-.6,1,-.08),3.4,(760,860))
 mat=bpy.data.materials[m['changed_material']];nt=mat.node_tree
 # Selection proof drawn by the shader on actual 3D cloth faces, not on sprites.
 output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');old=output.inputs['Surface'].links[0].from_socket
 emission=nt.nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=(.8,.004,.002,1)
 proof=nt.nodes.new('ShaderNodeMixShader');nt.links.new(nt.nodes['Verified padded fabric mask R17'].outputs[0],proof.inputs[0]);nt.links.new(old,proof.inputs[1]);nt.links.new(emission.outputs[0],proof.inputs[2]);nt.links.new(proof.outputs[0],output.inputs['Surface'])
 render('selection',(0,-.35,1.82),(-.6,1,-.08),1.9);nt.links.new(old,output.inputs['Surface'])
 for material in bpy.data.materials:
  if not material.use_nodes:continue
  n=material.node_tree.nodes.get('SHCDE_Team_Color')
  if n:n.outputs[0].default_value=(.045,.09,.32,1)
 render('blue',(0,-.35,1.82),(-.6,1,-.08),1.9)
 assert sha(path)==m['candidate_sha256']
if '--after-only' in sys.argv:
 receipt=[{'state':'before','name':p.stem[7:],'path':str(p),'sha256':sha(p),'source_sha256':m['source_sha256']} for p in (H/'review').glob('before_*.png')]+receipt
(H/'review/media_receipt.json').write_text(json.dumps({'views':receipt,'renderer':'Cycles 12 samples, hoplite-b production lights, Standard transform; saved scenes untouched','review_scope':'Cloth material only. Rejected wooden shield hidden in unsaved review; correct Seljuk shield and grip pending asset identification.'},indent=2))
