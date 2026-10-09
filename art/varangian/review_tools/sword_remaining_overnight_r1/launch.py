"""Launch only this owned batch, hidden and below normal priority."""
import subprocess,sys,json,datetime,os
from pathlib import Path
H=Path(__file__).absolute().parent;ROOT=H.parents[3];O=ROOT/'art/varangian/review/sword_remaining_overnight_r1'
revision='--climb-r2' in sys.argv
arrow_revision='--arrow-r2' in sys.argv
loop_revision='--climb-r3' in sys.argv
assert sum((revision,arrow_revision,loop_revision))<=1
for progress in (O/'progress.json',O/'progress_climb_r2.json',O/'progress_arrow_r2.json',O/'progress_climb_r3.json'):
 if progress.exists():
    r=json.loads(progress.read_text())
    if r.get('runner_pid'):
        import ctypes
        pid=r.get('runner_pid');handle=ctypes.windll.kernel32.OpenProcess(0x1000,False,pid) if pid else 0
        if handle:
            code=ctypes.c_ulong();ctypes.windll.kernel32.GetExitCodeProcess(handle,ctypes.byref(code));ctypes.windll.kernel32.CloseHandle(handle)
            assert code.value!=259 or (loop_revision and progress.name!='progress_climb_r3.json'),f'Owned runner {pid} already active'
script='loop_revision_runner.py' if loop_revision else 'arrow_revision_runner.py' if arrow_revision else 'revision_runner.py' if revision else 'runner.py'
log=O/f'{Path(script).stem}_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
with log.open('w',encoding='utf-8') as out:
    p=subprocess.Popen([sys.executable,str(H/script)],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
print(json.dumps(dict(runner_pid=p.pid,log=str(log),launched=True)))
