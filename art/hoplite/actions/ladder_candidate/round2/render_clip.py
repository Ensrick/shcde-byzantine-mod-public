"""Atlas renderer wrapper: low spear carry, stowed shield and preview-only ladder."""
import importlib.util,os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
spec=importlib.util.spec_from_file_location('ladder_atlas_clip',HOPLITE/'review/tools/atlas_clip.py');clip=importlib.util.module_from_spec(spec);spec.loader.exec_module(clip)
original_attach=clip.b2.attach_spear_to_palm
STATE={}
BASELINE='ladder_candidate/round1/climb.json' in sys.argv
SELECTION='--selection-proof' in sys.argv
if SELECTION:sys.argv.remove('--selection-proof')
def attach(ctx,height=None):
 saved={n:q.copy() for n,q in ctx.finger_pose.items()}
 moved=original_attach(ctx,height)
 ctx.finger_pose=saved
 if not STATE:
  stow(ctx,.33 if BASELINE else .37);ladder=guide(ctx)
  STATE.update(ctx=ctx,guide=ladder,start_z=(ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head).z,selection=selection(ctx))
 else:b1.apply_pose(ctx,poses()[1])
 ctx.props[b2.SPEAR].hide_render=BASELINE
 return moved
clip.b2.attach_spear_to_palm=attach
original_render=clip.rs.render_to
def render(path):
 ctx=STATE['ctx'];rise=(ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head).z-STATE['start_z'];cam=ctx.scene.camera
 if SELECTION and 'selected_faces' not in STATE:
  mat=bpy.data.materials.new('Diagnostic_Left_Arm_Yellow');mat.diffuse_color=(1,.7,.015,1);mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(1,.7,.015,1)
  count=0
  for obj in ctx.skinned:
   groups={g.index:g.name for g in obj.vertex_groups};verts={v.index for v in obj.data.vertices if sum(g.weight for g in v.groups if groups[g.group] in ('upperarm_l','lowerarm_l','hand_l'))>.4}
   obj.data.materials.append(mat);idx=len(obj.data.materials)-1
   for poly in obj.data.polygons:
    if sum(v in verts for v in poly.vertices)>=len(poly.vertices)/2:poly.material_index=idx;count+=1
  assert count>0;STATE['selected_faces']=count

 if '--body-close' in sys.argv:
  focus=ctx.rig.matrix_world @ Vector((0,0,1.5));focus.z+=rise
  cam.location=focus+Vector((0,-3,.25));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.2
 else:
  if 'game_camera_z' not in STATE:STATE['game_camera_z']=cam.location.z
  cam.location.z=STATE['game_camera_z']+rise
 # Following the ascent leaves the rung spacing periodic at the loop seam.
 bpy.context.view_layer.update();return original_render(path)
clip.rs.render_to=render
clip.main()
out=Path(sys.argv[sys.argv.index('--out')+1]);report=json.loads((out/'clip.json').read_text(encoding='utf-8'))
report['ladder_review']={'shield_mount':'spine_03','spear_hidden':BASELINE,'visible_guide':True,'camera':'Follows ascent; same reference rung spacing 0.30m. Guide extends beyond frame for periodic cycle.','selection_vertices_per_bone':STATE['selection'],'selection_faces':STATE.get('selected_faces'),'finger_policy':'Current saved fingers retained','preview_cycle_ms':2400,'timing_status':'8 updates/phase at40Hz inherited carrier reference; Hoplite runtime not wired or proven'}
(out/'clip.json').write_bytes(json.dumps(report,indent=2).encode('utf-8'))
