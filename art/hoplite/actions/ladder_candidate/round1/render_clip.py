"""Atlas renderer wrapper: back shield, hidden spear and visible review ladder."""
import importlib.util,os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
spec=importlib.util.spec_from_file_location('ladder_atlas_clip',HOPLITE/'review/tools/atlas_clip.py');clip=importlib.util.module_from_spec(spec);spec.loader.exec_module(clip)
original_attach=clip.b2.attach_spear_to_palm
STATE={}
def attach(ctx,height=None):
 saved={n:q.copy() for n,q in ctx.finger_pose.items()}
 moved=original_attach(ctx,height)
 ctx.finger_pose=saved
 if not STATE:
  stow(ctx);ladder=guide(ctx)
  STATE.update(ctx=ctx,guide=ladder,start_z=(ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head).z,selection=selection(ctx))
 else:b1.apply_pose(ctx,poses()[1])
 ctx.props[b2.SPEAR].hide_render=True
 return moved
clip.b2.attach_spear_to_palm=attach
original_render=clip.rs.render_to
def render(path):
 ctx=STATE['ctx'];rise=(ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head).z-STATE['start_z'];cam=ctx.scene.camera
 if '--body-close' in sys.argv:
  focus=ctx.rig.matrix_world @ Vector((0,0,1.20));focus.z+=rise
  cam.location=focus+Vector((0,-3,.25));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.5
 else:
  if 'game_camera_z' not in STATE:STATE['game_camera_z']=cam.location.z
  cam.location.z=STATE['game_camera_z']+rise
 # Following the ascent leaves the rung spacing periodic at the loop seam.
 bpy.context.view_layer.update();return original_render(path)
clip.rs.render_to=render
clip.main()
out=Path(sys.argv[sys.argv.index('--out')+1]);report=json.loads((out/'clip.json').read_text(encoding='utf-8'))
report['ladder_review']={'shield_mount':'spine_03','spear_hidden':True,'visible_guide':True,'camera':'Follows ascent; same reference rung spacing 0.30m. Guide extends beyond frame for periodic cycle.','selection_vertices_per_bone':STATE['selection'],'finger_policy':'Current saved fingers retained','preview_cycle_ms':2400,'timing_status':'8 updates/phase at40Hz inherited carrier reference; Hoplite runtime not wired or proven'}
(out/'clip.json').write_bytes(json.dumps(report,indent=2).encode('utf-8'))
