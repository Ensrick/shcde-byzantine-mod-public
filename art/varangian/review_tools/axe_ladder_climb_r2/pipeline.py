import subprocess,sys
from common import *
for stage in sys.argv[1:]:
    if stage in ['proof','render']:
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','Check','-ProtectPath',str(M),'-RequiredGiB','0.6'],check=True)
    print('R2_SERIAL_STAGE',stage,flush=True)
    subprocess.run([sys.executable,'-X','utf8',str(H/'launch.py'),stage],check=True)
