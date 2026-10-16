"""Open approved current idle and select only native materials/coat shaders."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).parent
sys.path.insert(0,str(H));sys.path.insert(0,str(H.parent/'design_r108'))
import adopt
import variant_materials as materials

OPTIONS={'style':['scale','lamellar'],'finish':['warm','blue_grey','ruddy','brass','charcoal'],'trim':['gold','silver'],'weapon':['saber','lance'],'team':['red','blue','orange','yellow','purple','black','light_blue','green'],'coat':['white','chestnut','dark_brown','black','grey']}
def validate(selection):
 assert set(selection)==set(OPTIONS),'Exactly six variant selectors required'
 assert all(selection[k] in v for k,v in OPTIONS.items()),selection
 return selection

def geometry():
 out={}
 for ob in bpy.context.scene.objects:
  if ob.type!='MESH' or ob.hide_render:continue
  m=ob.data;co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',co)
  out[ob.name]=hashlib.sha256(co.tobytes()+str([(g.name,g.index) for g in ob.vertex_groups]).encode()+str([(v.index,[(g.group,g.weight) for g in v.groups]) for v in m.vertices]).encode()).hexdigest()
 return out

def setup(selection):
 validate(selection);bank=json.loads((H.parent/'design_r108/banks_receipt.json').read_text())[selection['style']]
 if selection['style']=='lamellar' and selection['weapon']=='saber':
  # R108 intentionally contains the newly adopted LANCE bank. The original
  # approved current-outfit saber idle remains its R104 source, not an absent
  # R108 preset and not a different weapon's pose.
  bank=json.loads((H.parent/'design_r104/scene_receipt.json').read_text());assert materials.sha(bank['scene'])==bank['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=bank['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 else:
  assert materials.sha(bank['scene'])==bank['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=bank['scene']);preset=next(p for p in bank['presets'].values() if p['idle']=='relaxed' and p['loadout']==selection['weapon']);adopt.activate(preset)
 before=geometry();r=bpy.data.objects[adopt.a.ACTOR];bones=np.array([b.matrix for b in r.pose.bones]);fingers={b.name:np.array(b.matrix_basis).tolist() for b in r.pose.bones if any(v in b.name.lower() for v in ['thumb','index','middle','ring','pinky','finger'])}
 report={'selection':selection,'native':bank['scene'],'native_sha256':bank['scene_sha256'],'palette':materials.palette(selection['style'],selection['finish'],selection['trim']),'team_materials':materials.team(selection['team']),'horse':materials.coat(selection['coat'])}
 bpy.context.view_layer.update();assert before==geometry(),'Material selection must preserve all native vertex positions/weights'
 error=float(abs(bones-np.array([b.matrix for b in r.pose.bones])).max());assert error<2e-6;report.update(geometry_sha256=before,pose_error=error,original_finger_bases=fingers)
 return report

def surface(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
 try:
  co=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',co);q=co.reshape(-1,3);ids=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',ids);q=q[np.unique(ids)];w=np.array(ev.matrix_world);return q@w[:3,:3].T+w[:3,3]
 finally:ev.to_mesh_clear()

def lighting_orbit(camera):
 """Equivalent whole-model facing: inverse rotate camera AND lights, not joints.

 Some retained world-space limb constraints cannot be parent-rotated safely.
 Constant ambient world is invariant under this change of coordinates.
 """
 from mathutils import Matrix
 world=bpy.context.scene.world
 if world and world.use_nodes:
  assert all(n.type in ['OUTPUT_WORLD','BACKGROUND'] for n in world.node_tree.nodes),'Textured environment requires an explicit matching environment rotation'
 baseline={o:o.matrix_world.copy() for o in bpy.context.scene.objects if o.type=='LIGHT'}
 def turn(index):
  rotation=Matrix.Rotation(-index*np.pi/4,4,'Z')
  for ob,matrix in baseline.items():ob.matrix_world=rotation@matrix
  bpy.context.view_layer.update()
 return turn
