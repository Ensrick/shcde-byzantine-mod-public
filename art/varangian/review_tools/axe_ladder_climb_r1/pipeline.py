"""Serial owned stages; stop on any native failure, never start duplicates."""
import subprocess,sys
from common import H,R,M
for stage in sys.argv[1:]:
    if stage in ['proof','render','left_quarter']:
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','Check','-ProtectPath',str(M),'-RequiredGiB','0.7'],check=True)
    print('OWNED_SERIAL_STAGE',stage,flush=True)
    subprocess.run([sys.executable,'-X','utf8',str(H/'launch.py'),stage],check=True)
