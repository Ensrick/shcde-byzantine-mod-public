"""Retain source curve corners and densely map protected channels independently."""
import bpy,json,sys,hashlib,bisect
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
def hermite(t,a,b,va,vb):
 u=(t-a[0])/(b[0]-a[0]);d=b[0]-a[0]
 return (2*u**3-3*u*u+1)*a[1]+(u**3-2*u*u+u)*d*va+(-2*u**3+3*u*u)*b[1]+(u**3-u*u)*d*vb
def mapped(f):return f if f<=58 else hermite(f,(58,58),(76,98),1,1) if f<=76 else hermite(f,(76,98),(101,121),1,1)
def inverse(s):
 if s<=58:return s
 lo,hi=58.,101.
 for _ in range(40):
  mid=(lo+hi)*.5
  if mapped(mid)<s:lo=mid
  else:hi=mid
 return (lo+hi)*.5
def apply(source_action,rig,changed,prop_actions):
 modified={f'pose.bones["{n}"].rotation_quaternion' for n in changed}
 pairs=[(rig,source_action,modified)]+[(bpy.data.objects[n],a,set()) for n,a in prop_actions.items() if n!='Vanguard_Javelin_Throw']
 for o,source,exclude in pairs:
  keys={}
  for c in ac.channelbag(source).fcurves:
   if c.data_path in exclude:continue
   # Preserve every source corner as well as dense target-time phases: uniform sampling alone aliases corners.
   anchors=sorted(set(inverse(float(p.co.x)) for p in c.keyframe_points if 1<=p.co.x<=121))
   phases=list(anchors)
   for f in [1+i/16 for i in range(1601)]:
    i=bisect.bisect_left(anchors,f);near=anchors[max(0,i-1):i+1]
    if not near or min(abs(f-a) for a in near)>.011:phases.append(f)
   phases=sorted(set(phases))
   vals=[]
   for f in phases:vals.extend((f,float(c.evaluate(mapped(f)))))
   keys[c.data_path,c.array_index]=vals
  target=o.animation_data.action;ac.replace_keys(target,keys)
  originals={(c.data_path,c.array_index):c for c in ac.channelbag(source).fcurves}
  for c in ac.channelbag(target).fcurves:
   if (c.data_path,c.array_index) in keys:
    original=originals[c.data_path,c.array_index]
    # Blender update merges nearby keys: it can retain the earlier x with the later y.
    # Align values to the actual surviving times, then assert every saved anchor's value.
    for p in c.keyframe_points:
     p.co.y=original.evaluate(mapped(float(p.co.x)));p.interpolation='CONSTANT' if c.data_path=='hide_render' else 'LINEAR'
    c.update()
    assert all(abs(float(p.co.y)-original.evaluate(mapped(float(p.co.x))))<2e-6 for p in c.keyframe_points),(o.name,c.data_path,'source value/time mismatch after merge')
  print('## dense protected curves',o.name,len(keys),flush=True)
if __name__=='__main__':
 m=json.loads((HERE/'manifest.json').read_text());src=json.loads((HERE.parent/'javelin_throw_grip_r109/manifest.json').read_text());rig=bpy.data.objects[m['rig']]
 names=[m['source_action']]+[src['changes'][n]['action'] for n in src['changes']]
 assert hashlib.sha256(Path(m['source_scene']).read_bytes()).hexdigest()==m['source_sha256']
 with bpy.data.libraries.load(m['source_scene'],link=False) as (available,loaded):
  assert all(n in available.actions for n in names);loaded.actions=names
 original=loaded.actions[0];prop_actions={n:a for n,a in zip(src['changes'],loaded.actions[1:])}
 apply(original,rig,m['changed_rotations'],prop_actions)
 bpy.context.scene.frame_set(38);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=m['scene'],compress=True)
 m['sha256']=hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest();m['protected_resampling']='Original source curve corners retained; protected body and independent spares sampled every sixteenth frame. Right-arm and rear-leg changed rotations remain quarter-frame solves.'
 (HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
