"""One hidden serial render batch; fresh owned logs, copied child environment."""
import json
import os
import subprocess
import sys
from refresh import R, H, S, M, initialize

initialize()
env = os.environ.copy()
temp = S / 'tmp'
temp.mkdir(exist_ok=True)
env.update(TEMP=str(temp), TMP=str(temp), PYTHONDONTWRITEBYTECODE='1')
query = "Get-CimInstance Win32_Process -Filter \"Name='blender.exe'\" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"
raw = subprocess.check_output(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', query], text=True, env=env).strip()
workers = json.loads(raw) if raw else []
if isinstance(workers, dict): workers = [workers]
assert not [w for w in workers if 'axe_ladder_climb_r2' in (w.get('CommandLine') or '')], workers
for stage in ['proof', 'render', 'prepare_media', 'encode']:
    if stage in ['proof', 'render', 'encode']:
        subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(R.parent / '.storage-maintenance/Invoke-AIStorageMaintenance.ps1'), '-Mode', 'Check', '-ProtectPath', str(M), '-RequiredGiB', '0.6'], env=env, check=True)
    out = S / (stage + '.log')
    err = S / (stage + '.stderr.log')
    assert not out.exists() and not err.exists(), 'Preserve prior stage outputs before replay'
    if stage == 'prepare_media':
        cmd = [sys.executable, '-X', 'utf8', str(H / 'refresh.py'), stage]
    else:
        cmd = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe', '--background', '--factory-startup', '--threads', '4', '--python-exit-code', '1', '--python', str(H / 'refresh.py'), '--', stage]
    with out.open('wb') as stdout, err.open('wb') as stderr:
        child = subprocess.Popen(cmd, stdout=stdout, stderr=stderr, env=env, creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        (S / 'worker.json').write_text(json.dumps(dict(pid=child.pid, stage=stage, command=cmd), indent=2))
        print('REFRESH_STAGE_STARTED', stage, child.pid, flush=True)
        code = child.wait()
    print('REFRESH_STAGE_EXIT', stage, code, flush=True)
    if code:
        raise SystemExit(code)
