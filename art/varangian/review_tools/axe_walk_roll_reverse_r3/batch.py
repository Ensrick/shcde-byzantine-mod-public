"""Serial owned checks and full review; every failed log remains untouched."""
import subprocess,sys,json
from common import *
PY=sys.executable
guard=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','Check','-ProtectPath',str(M.parent),'-RequiredGiB','0.3']
assert not json.loads((S/'checks.json').read_text())['failures']
subprocess.run(guard,check=True)
for stage in ['proof','render']:
    subprocess.run([PY,str(H/'launch.py'),stage],check=True)
subprocess.run([PY,str(H/'prepare_media.py')],check=True)
subprocess.run([PY,str(H/'launch.py'),'encode'],check=True)
