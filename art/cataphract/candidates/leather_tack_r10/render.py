import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/leather_tack_r10'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import model,common as c,gear_kit as gk,render_sprites as rs
spec=json.loads((HERE/'contract.json').read_text());rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
frames=OUT/'frames';frames.mkdir(exist_ok=True);views=[];cameras={}
def draw(label,facing,kind='head'):
 rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2
 sc.render.use_motion_blur=False;sc.render.use_border=False
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 elevation=18;direction=Vector((0,math.cos(math.radians(elevation)),-math.sin(math.radians(elevation))))
 if (facing,kind) not in cameras:
  rig=bpy.data.objects['AnimalArmature']
  if kind=='full':
   pts=[]
   for o in sc.objects:
    if o.type=='MESH' and not o.hide_render and o.name!='Ground':
     co,tr=gk.world_mesh(o)
     if len(tr):pts.append(co[np.unique(tr)])
   p=np.concatenate(pts);up=Vector((0,math.sin(math.radians(elevation)),math.cos(math.radians(elevation))))
   yp=p@np.array(up);xp=p[:,0];dp=p@np.array(direction)
   target=Vector((float((xp.min()+xp.max())*.5),0,0))+up*float((yp.min()+yp.max())*.5)+direction*float(dp.mean())
   scale=float(max(np.ptp(yp),np.ptp(xp)/(720/850))*1.09)
  elif kind=='hem':target=rig.matrix_world@Vector((0,-.08,.68));scale=1.68
  else:target=rig.matrix_world@Vector((0,-1.09,1.52));scale=.91
  cameras[(facing,kind)]=(target,scale)
 target,scale=cameras[(facing,kind)];cam=gk.ensure_camera('Cataphract_R10_Leather_Review');gk.aim_camera(cam,target,direction,scale)
 path=frames/(label+'.png');gk.render_png(cam,path,(720,850) if kind=='full' else ((1100,650) if kind=='hem' else (800,800)))
 views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'facing':facing,'kind':kind});print('## leather tack rendered',label,flush=True)
draft='--draft' in sys.argv
def draw_bridle_id():
 masks=[];saved=[]
 for value,label in [(0,'NonTeam'),(1,'BridleOnly')]:
  mat=bpy.data.materials.new('R10_ID_'+label);mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear()
  output=nt.nodes.new('ShaderNodeOutputMaterial');emission=nt.nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=(value,value,value,1)
  nt.links.new(emission.outputs[0],output.inputs['Surface']);masks.append(mat)
 for ob in bpy.context.scene.objects:
  if ob.type!='MESH':continue
  for slot in ob.material_slots:
   prior=slot.material;saved.append((slot,slot.link,prior));slot.link='OBJECT'
   slot.material=masks[1] if prior and prior.get('equipment_region')=='horse_head_bridle_only' else masks[0]
 try:draw('after_bridle_material_id',1)
 finally:
  for slot,link,mat in saved:slot.material=mat;slot.link=link
  for mat in masks:bpy.data.materials.remove(mat)
if not draft:
 bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']));draw('before_head_side',1);draw('before_full',2,'full');draw('before_hem',1,'hem')
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));draw('after_head_side_red',1);draw('after_head_front_red',3);draw('after_full_red',2,'full')
if not draft:
 draw('after_full_side',1,'full');draw('after_full_back',7,'full');draw('after_hem',1,'hem')
 team=bpy.data.materials[rec['fitting']['team_material']];team.node_tree.nodes['R10_Team_Tint'].outputs[0].default_value=(*model.BLUE,1)
 draw('after_head_side_blue',1)
 draw_bridle_id()
 assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
(OUT/('draft_media_receipt.json' if draft else 'media_receipt.json')).write_text(json.dumps({'scene_sha256':rec['sha256'],'render':'Cycles12 / production hoplite-b lights / matched source/candidate and red/blue bridle proof','views':views},indent=2))
