"""Serial bounded review rendering and encoding, with storage guards."""
import subprocess,sys,os,json
from common import *
assert not json.loads((S/'native_checks_b.json').read_text())['failures']
assert json.loads((S/'asset_articulation_checks_b.json').read_text())['passed']
env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
for stage in ['render_b','prepare_media','encode_b']:
    if stage!='prepare_media':
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','Check','-ProtectPath',str(M),'-RequiredGiB','0.7'],env=env,check=True)
        cmd=[sys.executable,'-X','utf8',str(H/'launch.py'),stage]
    else:cmd=[sys.executable,'-X','utf8',str(H/'prepare_media.py')]
    subprocess.run(cmd,env=env,check=True)
