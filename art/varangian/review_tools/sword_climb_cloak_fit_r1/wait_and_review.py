"""One guarded owned build wait, then serial native review; no duplicate bakes."""
import os,json,time,sys,subprocess,ctypes
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
pid=int(sys.argv[1]);probe=subprocess.run(['powershell','-NoProfile','-Command',f'Get-CimInstance Win32_Process -Filter "ProcessId={pid}" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress'],capture_output=True,text=True,check=True)
owned=json.loads(probe.stdout);assert owned['ProcessId']==pid;cmd=owned['CommandLine'].replace('\\','/')
assert 'sword_climb_cloak_fit_r1/build_cloth.py' in cmd and 'blender.exe' in cmd.lower(),cmd
k=ctypes.windll.kernel32;k.OpenProcess.restype=ctypes.c_void_p;k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_ulong];k.CloseHandle.argtypes=[ctypes.c_void_p]
handle=k.OpenProcess(0x00100000|0x1000,False,pid);assert handle,'Owned process handle unavailable'
os.environ['VARANGIAN_CLOAK_REVISION']=REVISION
record('wait_review_receipt.json',dict(waiter_pid=os.getpid(),build_pid=pid,verified_build_command=cmd,status='waiting_for_owned_build',author_review='pending'))
while k.WaitForSingleObject(handle,0)==258:time.sleep(3)
k.CloseHandle(handle)
assert (OUT/'manifest.json').exists(),'Owned build exited without a completed candidate; preserve its failure'
progress=OUT/'review_progress.json'
assert not progress.exists(),'Existing review stage records must be preserved before another runner'
code=subprocess.call([sys.executable,str(H/'review_driver.py')],cwd=ROOT,creationflags=subprocess.CREATE_NO_WINDOW)
record('wait_review_receipt.json',dict(waiter_pid=None,build_pid=pid,verified_build_command=cmd,status='review_driver_exited',exit_code=code,author_review='pending'))
sys.exit(code)
