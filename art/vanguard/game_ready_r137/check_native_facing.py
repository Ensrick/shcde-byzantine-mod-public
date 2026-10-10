"""Headless source-only audit: no GPU rendering, source save or game write."""
import argparse, hashlib, json, math, sys
from pathlib import Path
import bpy, numpy as np

H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(H));import facing
sys.path.insert(0,str(H.parent/'game_ready_r135'));import resources
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);p=json.loads(a.plan.read_text());out=Path(p['output'])
resources.require(out,minimum_commit=20*2**30,minimum_disk=2**30)
g=p['groups'][0];source=Path(g['scene']);sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
assert sha(source)==g['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;rig=bpy.data.objects[g['rig']];table=bpy.data.objects['Shared_Humanoid_Height']
def error(a,b):return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
def action_snapshot():
 # Hash only actual receiving body/prop motion, one native channel at a time.
 # Building nested Python tuples for every unrelated library action grew the
 # previous audit to10.49GiB. Never materialize that entire scene key library.
 objects=[rig]+[bpy.data.objects[name] for name in facing.PROPS]
 actions={o.animation_data.action for o in objects if o.animation_data and o.animation_data.action}
 result={}
 for action in actions:
  h=hashlib.sha256()
  for fc in action.fcurves:
   h.update((fc.data_path+':'+str(fc.array_index)).encode())
   for field in ('co','handle_left','handle_right'):
    values=np.empty(len(fc.keyframe_points)*2,dtype=np.float32)
    fc.keyframe_points.foreach_get(field,values);h.update(values.tobytes())
   for key in fc.keyframe_points:h.update(key.interpolation.encode())
  result[action.name]=h.hexdigest()
 return result
def set_frame(frame):
 s.frame_set(math.floor(frame),subframe=frame%1);table.rotation_euler.z=0;bpy.context.view_layer.update()
before_keys=action_snapshot();native=[]
print('Loaded source; hashed',len(before_keys),'relevant native actions',resources.snapshot(out),flush=True)
for frame in g['samples']:
 resources.require(out,minimum_commit=2*2**30,minimum_disk=2**30)
 set_frame(frame)
 native.append({'root':table.matrix_world.copy(),
                'props':{name:bpy.data.objects[name].matrix_world.copy() for name in facing.PROPS},
                'bones':{b.name:rig.matrix_world@b.matrix for b in rig.pose.bones}})
# RED: evaluate the unmodified source under a facing-root rotation.
set_frame(g['samples'][0]);table.rotation_euler.z=math.pi/2;bpy.context.view_layer.update()
t=table.matrix_world@native[0]['root'].inverted()
red={name:error(bpy.data.objects[name].matrix_world,t@m) for name,m in native[0]['props'].items()}
assert max(red.values())>.1,'Counterexample not reproduced; inspect the actual hierarchy before changing it'
set_frame(g['samples'][0]);changed=facing.bind(table);rows=[]
for frame,ref in zip(g['samples'],native):
 resources.require(out,minimum_commit=2*2**30,minimum_disk=2**30)
 for direction in range(8):
  s.frame_set(math.floor(frame),subframe=frame%1);table.rotation_euler.z=math.radians((3-direction)*45);bpy.context.view_layer.update()
  t=table.matrix_world@ref['root'].inverted()
  props={name:error(bpy.data.objects[name].matrix_world,t@m) for name,m in ref['props'].items()}
  bones=max(error(rig.matrix_world@rig.pose.bones[name].matrix,t@m) for name,m in ref['bones'].items())
  assert max(props.values())<2e-5 and bones<2e-5,(frame,direction,props,bones)
  rows.append({'source_frame':frame,'direction':direction,'prop_error':max(props.values()),'body_error':bones})
assert action_snapshot()==before_keys,'Relevant receiving native action keys changed'
assert sha(source)==g['sha256'],'Source bytes changed'
receipt={'schema':'vanguard-r137-native-facing/1','sourceSha256':sha(source),'planSha256':sha(a.plan),
         'redUnboundPropErrors':red,'boundProps':changed,'samples':rows,'relevantNativeActionKeysUnchanged':True,
         'protectedActionHashes':before_keys,
         'facingScriptSha256':sha(H/'facing.py'),'passed':True,
         'auditScriptSha256':sha(Path(__file__)),
         'limits':'Actual16 props and all66 native bone world matrices at15 phases/eight directions; no GPU/pixel/full-frame collision/native game claim.'}
(out/'native_facing.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS native facing RED/GREEN:120 complete-pose cases, original actions unchanged',flush=True)
