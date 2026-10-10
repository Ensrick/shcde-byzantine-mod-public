"""Owned serial low-priority headless stages; never restart an existing log."""
import sys,os,subprocess,json
from datetime import datetime,timezone
from common import *
blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
stages=sys.argv[1:] or ['asset_checks','check','proof']
assert all(x in ('initial_shape','bind_replay','orient_bridge','replay_checks','asset_checks','check','structure','proof','render','encode_video') for x in stages)
state=json.loads((OUT/'runner_progress.json').read_text()) if (OUT/'runner_progress.json').exists() else {'revision':REV,'stages':{},'author_review':'pending'}
assert not state.get('runner_pid'),'Verify prior owned runner exit before resuming'
state.update(runner_pid=os.getpid(),status='running')
for stage in stages:
 script='render' if stage=='proof' else stage;log=OUT/(stage+'.log');assert not log.exists(),str(log)
 args=[blender,'--factory-startup','-b','-t','2','--python-exit-code','1','--python',str(H/(script+'.py'))]+(['--','proof'] if stage=='proof' else [])
 with log.open('w',encoding='utf-8') as stream:
  worker=subprocess.Popen(args,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  state.update(child_pid=worker.pid,child_command_line=args);state['stages'][stage]={'status':'running','started_utc':datetime.now(timezone.utc).isoformat()};record('runner_progress.json',state)
  code=worker.wait()
 state['stages'][stage].update(status='complete' if code==0 else 'failed',exit_code=code,log_sha256=sha(log));state.update(child_pid=None,child_command_line=None);record('runner_progress.json',state)
 print(stage,code,flush=True)
 if code:state.update(status='failed',runner_pid=None);record('runner_progress.json',state);sys.exit(code)
state.update(status='stages_complete_review_pending',runner_pid=None);record('runner_progress.json',state)
