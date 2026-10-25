import subprocess,sys,os,json
from common import *
assert not json.loads((S/'native_checks_c.json').read_text())['failures']
assert not json.loads((S/'arm_cloth_checks_c.json').read_text())['new_surface_increases']
env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
for stage in ['audit_c','proof_c','render_c','prepare_c','encode_c']:
    if stage in ['proof_c','render_c','encode_c']:
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','Check','-ProtectPath',str(M),'-RequiredGiB','0.7'],env=env,check=True)
    if stage=='prepare_c':cmd=[sys.executable,'-X','utf8',str(H/'prepare_c.py')]
    else:cmd=[sys.executable,'-X','utf8',str(H/'launch.py'),stage]
    subprocess.run(cmd,env=env,check=True)
