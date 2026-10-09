import sys,subprocess,json,ctypes
from pathlib import Path
from common import *
progress=OUT/'progress.json'
if progress.exists():
    r=json.loads(progress.read_text())
    for pid in (r.get('runner_pid'),r.get('child_pid')):
        if not pid:continue
        h=ctypes.windll.kernel32.OpenProcess(0x1000,False,pid)
        if h:
            code=ctypes.c_ulong();ctypes.windll.kernel32.GetExitCodeProcess(h,ctypes.byref(code));ctypes.windll.kernel32.CloseHandle(h)
            assert code.value!=259,f'Owned worker {pid} is active; do not duplicate'
log=OUT/'runner.log';assert not log.exists(),'Archive previous launch log before retry'
with log.open('w') as out:
    p=subprocess.Popen([sys.executable,str(H/'runner.py')],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
print(json.dumps(dict(pid=p.pid,log=str(log))))
