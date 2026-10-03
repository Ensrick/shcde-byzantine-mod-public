"""Render only the existing alert action from the current immutable model."""
import bpy, sys, json, math, hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent; UNIT=HERE.parent.parent; ART=UNIT.parent
r=json.loads((HERE/'fresh_audit.json').read_text())['report']
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert Path(bpy.data.filepath).resolve()==Path(r['source']).resolve() and sha(r['source'])==r['source_sha256']
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT)]
import anim_cookbook as ac, gear_kit as gk, b1_common as b1, fs_look, team_review_r22 as team
scene=bpy.context.scene; rig=bpy.data.objects[b1.RIG]; prop=bpy.data.objects['Sol_Hand_Siphon']
fs_look.metal_look(); fs_look.review_render(scene,transparent=True); scene.cycles.samples=6; scene.cycles.use_denoising=True; team.apply('red')
for n in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
 if n in bpy.data.objects: bpy.data.objects[n].hide_render=True
cam=gk.three_quarter_camera(name='FS_Current_Alert_Review'); proof='--proof' in sys.argv
views=[('three_quarter',(2.7,5,-.35)),('sprite',(0,math.cos(math.radians(30)),-math.sin(math.radians(30))))]
if proof: views=[('front',(0,1,-.08)),('side',(1,0,-.08)),('back',(0,-1,-.08)),('three_quarter',(2.7,5,-.35))]
ac.play(rig,bpy.data.actions[r['actions'][0]]); ac.play(prop,bpy.data.actions[r['actions'][1]])
for view,d in views:
 scene.cycles.samples=3 if view=='sprite' and not proof else 6
 gk.aim_camera(cam,(-.03,-.22,1.07),d,2.7); folder=HERE/('proof' if proof else 'frames')/view; folder.mkdir(parents=True,exist_ok=True)
 for f in ([1,41] if proof else range(1,81,4)):
  if not proof and (folder/f'{f:03d}.png').exists():
   print('REUSED alert',view,f,flush=True); continue
  scene.frame_set(f); gk.render_png(cam,folder/f'{f:03d}.png',(420,460) if view!='sprite' else (336,368)); print('RENDERED alert',view,f,flush=True)
if proof:
 scene.frame_set(1); prop.hide_render=True
 for view,d in [('front',(0,1,-.08)),('side',(1,0,-.08))]:
  gk.aim_camera(cam,(-.03,-.08,1.25),d,1.55); gk.render_png(cam,HERE/f'alert_arms_{view}.png',(520,560))
assert sha(r['source'])==r['source_sha256']
print('ALERT REVIEW FINISHED',flush=True)
