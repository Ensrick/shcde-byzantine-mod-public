"""Steer released kite shield outside the foot path; retain its Bullet rotation/landing."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());o=bpy.data.objects['Vanguard_R95_Death_shield'];scene=bpy.context.scene;rows=[]
assert o.rotation_mode=='QUATERNION'
for i in range(449):
 f=i*.25;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();w=max(0,min(1,(f-4)/10));w=w*w*(3-2*w)
 rows.append((f,o.location.copy()+Vector((.4*w,0,0)),o.rotation_quaternion.copy(),o.scale.copy()))
keys={};last=None
for f,loc,q,s in rows:
 if last:q.make_compatible(last)
 last=q.copy()
 for field,val in [('location',loc),('rotation_quaternion',q),('scale',s)]:
  for j,v in enumerate(val):keys.setdefault((field,j),[]).extend((f,float(v)))
ac.write_keys('Vanguard_R95_Guided_Shield_Drop',o,keys)
out=Path(m['raw_render_root'])/'shield_clearance';out.mkdir(exist_ok=True);dest=out/'vanguard_arrow_death_r95.blend';scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
checks=json.loads((HERE/'saved_checks.json').read_text());(HERE/'pre_shield_guidance_checks.json').write_text(json.dumps(checks,indent=2)+'\n')
m.update(pre_guidance=dict(scene=m['scene'],sha256=m['sha256']),scene=str(dest),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),raw_render_root=str(out),shield_guidance='Post-release outward translation grows smoothly to +0.4m by physical frame 14, outside the falling foot path; original Bullet rotation and floor landing retained.')
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R95 released shield guided clear of feet',m['sha256'],flush=True)
