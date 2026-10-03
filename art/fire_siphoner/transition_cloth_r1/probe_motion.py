"""Separate whole-body rest/ready bridge and current walking-grip probe."""
import bpy,json,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion_common import Motion,ac,b1
source=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(source)=='d58ef56f4eb9e9987cbab7a957690706a298e1986794433a1ae28a5ac0353732'
m=Motion();a=m.sample('FS_Relaxed_Idle_Downward_R2','FS_Relaxed_Idle_Downward_R2_Prop',1);b=m.sample('FS_Alert_Idle_R1','FS_Alert_Idle_R1_Prop',1)
trials=[]
for mode,clearance,bias in [(mode,0.,p) for mode in ('prop','forearm') for p in [(0.,0.),(0.,4.),(0.,8.),(4.,8.),(-4.,8.),(0.,12.)]]:
 result,r=m.bridge(a,b,count=17,clearance=clearance,palm_bias=bias,palm_mode=mode)
 trials.append({'palm_mode':mode,'clearance':clearance,'palm_bias':bias,'success':result is not None,'failure':r if result is None else None});print('BRIDGE PROBE',json.dumps(trials[-1]),flush=True)
 if result is not None:
  result,r=m.bridge(a,b,clearance=clearance,palm_bias=bias,palm_mode=mode)
  if result is None:trials.append({'dense_failure':r});continue
  pair=m.write('FS_Rest_To_Ready_Probe_R1',*result);ac.play(m.rig,bpy.data.actions[pair['body']]);ac.play(m.prop,bpy.data.actions[pair['prop']]);m.scene.frame_set(25);bpy.context.preferences.filepaths.save_version=0
  dest=HERE/'rest_ready_probe.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);(HERE/'probe_bridge.json').write_text(json.dumps({'source':str(source),'source_sha256':sha(source),'candidate':str(dest),'candidate_sha256':sha(dest),'pair':pair,'trials':trials,'samples':r},indent=2));break
else:(HERE/'probe_bridge.json').write_text(json.dumps({'trials':trials},indent=2));raise AssertionError('No safe rest/ready bridge')
print('BRIDGE PROBE SAVED',flush=True)
