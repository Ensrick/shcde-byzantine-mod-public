import subprocess,sys,os,json
from common import *
assert not json.loads((S/'native_checks_e.json').read_text())['failures']
assert not json.loads((S/'arm_cloth_checks_e.json').read_text())['new_surface_increases']
env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
stages=['audit_final','proof_final','render_final','prepare_final','encode_final']
if '--resume-after-audit' in sys.argv:
    report=json.loads((S/'asset_articulation_checks_e.json').read_text());assert report['passed'] and report['candidate_sha256']==sha(S/'candidate_e.blend');stages=stages[1:]
if '--resume-after-proof' in sys.argv:
    report=json.loads((S/'proof_receipt_e.json').read_text());assert report['candidate_sha256']==sha(S/'candidate_e.blend');stages=['render_final','prepare_final','encode_final']
for stage in stages:
    if stage in ['proof_final','render_final','encode_final']:
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','Check','-ProtectPath',str(M),'-RequiredGiB','0.7'],env=env,check=True)
    cmd=[sys.executable,'-X','utf8',str(H/'prepare_final.py')] if stage=='prepare_final' else [sys.executable,'-X','utf8',str(H/'launch.py'),stage]
    subprocess.run(cmd,env=env,check=True)
