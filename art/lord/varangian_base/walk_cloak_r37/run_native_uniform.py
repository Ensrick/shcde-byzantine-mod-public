"""Run only this frozen headless native trial and retain its real exit/logs."""
from pathlib import Path
import datetime, hashlib, json, subprocess, time

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[3]
ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37')
JOB = ROOT / 'dispatch_uniform_v1'
JOB.mkdir(parents=True, exist_ok=False)
for path, expected in json.loads((OWN/'UNIFORM_NATIVE_DEPENDENCIES.json').read_text(encoding='utf-8')).items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected, path
command = [
    'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe',
    '--factory-startup', '-b',
    'C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend',
    '-t', '2', '--python-exit-code', '1', '--python', str(OWN/'build_native_uniform.py'), '--',
    'C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1',
    str(ROOT/'uniform_v1'),
]
receipt = {'command':command, 'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'scope':'New headless R37 native cape only; preserve original R34 and R36 evidence.'}
start = time.monotonic()
with (JOB/'stdout.log').open('wb') as out, (JOB/'stderr.log').open('wb') as err:
    process = subprocess.Popen(command, cwd=REPO, stdout=out, stderr=err,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    receipt['pid'] = process.pid
    (JOB/'STARTED.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print('Headless R37 native PID', process.pid, flush=True)
    try:
        code = process.wait(timeout=1800)
    except subprocess.TimeoutExpired:
        process.kill()
        code = process.wait()
        receipt['timeout'] = '30 minute dispatcher bound exceeded; own child stopped.'
receipt.update(exit_code=code, elapsed_seconds=time.monotonic()-start,
               ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(JOB/'COMPLETED.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
print('R37 native exit', code, 'elapsed', round(receipt['elapsed_seconds'], 2), flush=True)
raise SystemExit(code)
