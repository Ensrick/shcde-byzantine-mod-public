"""Matched Cycles saddle proofs, full mounted review and blanket red/blue."""
import bpy,sys,json,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/saddle_fit_r6'
sys.path[:0]=[str(HERE),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import model,gear_kit as gk,render_sprites as rs
record=json.loads((OUT/'manifest.json').read_text());spec=record['contract'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/record['scene'])==record['sha256']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());frames=OUT/'frames';frames.mkdir(exist_ok=True)
views=[];cameras={}
horse_names={'Kenchoo_Body_CC0_Gaits_PROOF','Kenchoo_Sphere','Kenchoo_Sphere.001','BR_Tack',model.TACK,
 'Cataphract_R3_Full_Croup_Flanks_Tail_Split','Cataphract_R5_Front_Quarter_Armor','Cataphract_R5_Hind_Quarter_Armor',
 model.FRONT,model.HIND,*record['saddle']['new_objects'],
 'Cataphract_R3_Full_Neck_Scale_Hood','Cataphract_R3_Fitted_Brow_Nose_Cheek_Armor'}
def draw(label,facing,horse_only=True,overhead=False,close=False):
 rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b');scene=bpy.context.scene;scene.render.threads=2
 scene.render.use_motion_blur=False;scene.render.use_border=False
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 hidden=[]
 if horse_only:
  for ob in scene.objects:
   if ob.type=='MESH' and not ob.hide_render and ob.name not in horse_names:
    hidden.append((ob,ob.hide_render));ob.hide_render=True
 pixels=(760,640) if horse_only else (640,760)
 direction=Vector((0,0,-1)) if overhead else Vector((0,math.cos(math.radians(14)),-math.sin(math.radians(14))))
 key=(facing,horse_only,overhead,close)
 if key not in cameras:
  pts=[]
  for ob in scene.objects:
   if ob.type=='MESH' and not ob.hide_render and ob.name!='Ground':
    co,tr=gk.world_mesh(ob)
    if len(tr):
     q=co[np.unique(tr)]
     if close:
      q=q[(q[:,2]>1.05)&(q[:,2]<1.58)]
     if len(q):pts.append(q)
  points=np.concatenate(pts);right=Vector((1,0,0));up=Vector((0,1,0)) if overhead else Vector((0,math.sin(math.radians(14)),math.cos(math.radians(14))))
  if close:
   # Center on the real saddle, independent of armor coverage.
   saddle=bpy.data.objects.get(model.TACK) or bpy.data.objects['BR_Tack'];centre=saddle.matrix_world@Vector((0,model.Y0,1.34))
   target=centre;scale=.88
  else:
   xp=points@np.array(right);yp=points@np.array(up);dp=points@np.array(direction)
   target=right*float((xp.min()+xp.max())*.5)+up*float((yp.min()+yp.max())*.5)+direction*float(dp.mean())
   scale=float(max(np.ptp(yp),np.ptp(xp)/(pixels[0]/pixels[1]))*1.09)
  cameras[key]=(target,direction,scale)
 target,direction,scale=cameras[key];cam=gk.ensure_camera('Cataphract_Saddle_Fit_R6_Review');gk.aim_camera(cam,target,direction,scale)
 path=frames/(label+'.png');gk.render_png(cam,path,pixels)
 for ob,state in hidden:ob.hide_render=state
 views.append({'image':str(path.relative_to(R)),'sha256':sha(path),'facing':facing,'pixels':pixels,
  'overhead':overhead,'close':close,'hidden_for_inspection':[o.name for o,s in hidden]})
 print('## saddle fit rendered',label,flush=True)
def draw_blanket_id():
 # Override even legacy non-node materials. Skipping those left brown leather
 # visible in an ID pass, falsely suggesting it belonged to the new mask.
 masks=[]
 for value,label in ((0.,'NonTeam'),(1.,'BlanketOnly')):
  mat=bpy.data.materials.new('R6_Review_ID_'+label);mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear()
  output=nt.nodes.new('ShaderNodeOutputMaterial');emission=nt.nodes.new('ShaderNodeEmission')
  emission.inputs['Color'].default_value=(value,value,value,1);nt.links.new(emission.outputs[0],output.inputs['Surface']);masks.append(mat)
 saved=[]
 for ob in bpy.context.scene.objects:
  if ob.type!='MESH':continue
  for slot in ob.material_slots:
   prior=slot.material;saved.append((slot,slot.link,prior));slot.link='OBJECT'
   slot.material=masks[1] if prior and prior.get('equipment_region')=='saddle_blanket_only' else masks[0]
 try:draw('after_saddle_blanket_id',2,close=True)
 finally:
  for slot,link,mat in saved:slot.material=mat;slot.link=link
  for mat in masks:bpy.data.materials.remove(mat)

if __name__=='__main__':
 draw('after_horse_side',1);draw('after_horse_top',3,overhead=True)
 draw('after_horse_front',3);draw('after_horse_back',7)
 draw('after_full_threequarter',2,horse_only=False)
 draw('after_saddle_close_red',2,close=True)
 bpy.data.objects[model.BLANKET].data.materials[0].node_tree.nodes['R6_Team_Tint'].outputs[0].default_value=(*model.BLUE,1)
 draw('after_saddle_close_blue',2,close=True)
 draw_blanket_id()
 bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']))
 draw('before_horse_side',1);draw('before_horse_top',3,overhead=True);draw('before_saddle_close',2,close=True)
 assert sha(R/record['scene'])==record['sha256'] and sha(R/spec['source'])==spec['source_sha256']
 (OUT/'media_receipt.json').write_text(json.dumps({'render':'Cycles 8 samples, production hoplite-b lights, fixed matched cameras; blanket-only red/blue proof','views':views},indent=2))
 print('## saddle fit review complete',flush=True)
