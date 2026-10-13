"""One frozen, headless, bounded mass-only cape trial on protected Arm V2."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import re
import subprocess
import time

own = Path(__file__).resolve().parent
repo = own.parents[3]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--scale', type=float, required=True)
parser.add_argument('--trial', required=True)
args = parser.parse_args()
assert 1 < args.scale <= 32
assert re.fullmatch(r'mass[0-9]+_v[0-9]+', args.trial)
source = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
input_path = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5/input.npz')
gate_path = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/pattern_equipped_input_v5/INPUT_GATE.json')
assert sha(source) == '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
assert sha(input_path) == 'cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a'
gate = json.loads(gate_path.read_text())
assert gate['status'] == 'PASS' and gate['source_sha256'] == sha(source) and gate['input_sha256'] == sha(input_path)
deps = [own/'build_pattern_mass_trial.py', own/'MASS_TRIAL_DERIVATION.json',
        repo/'art/tools/gear_kit.py', repo/'art/reference_workflow/checks/compare_preservation.py',
        repo/'art/lord/varangian_base/donor_arms_r30/stable_signature.py',
        repo/'art/lord/varangian_base/skirt_restore_r29/model_signature.py',
        own/'cape_pattern/FREEZE.json', own/'cape_pattern/SELECTED.json', own/'arm_fit/v2/FREEZE.json']
root = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38')
job = root / ('dispatch_' + args.trial)
output = root / ('pattern_' + args.trial)
job.mkdir(parents=True, exist_ok=False)
assert not output.exists()
freeze = {'source': str(source), 'source_sha256': sha(source), 'input': str(input_path),
          'input_sha256': sha(input_path), 'input_gate': str(gate_path),
          'input_gate_sha256': sha(gate_path), 'out': str(output),
          'warmup': 120, 'final_step': 600, 'mass_scale': args.scale,
          'colliders': list(gate['targets']), 'dependencies': {str(p): sha(p) for p in deps},
          'status': 'FROZEN experiment; not a physical-material calibration or accepted cape',
          'scope': 'SameV5 pattern/actor/bindings/clocks/wind/damping. Only solver vertex mass multiplied; no native sample filtering or closure.'}
freeze_path = job/'FREEZE.json'
freeze_path.write_text(json.dumps(freeze, indent=2))
(own / (args.trial.upper() + '_FREEZE.json')).write_text(json.dumps(freeze, indent=2))
command = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe', '--factory-startup', '-b',
           str(source), '-t', '2', '--python-exit-code', '1', '--python',
           str(own/'build_pattern_mass_trial.py'), '--', str(freeze_path)]
start = time.monotonic()
with (job/'stdout.log').open('wb') as out, (job/'stderr.log').open('wb') as err:
    child = subprocess.Popen(command, cwd=repo, stdout=out, stderr=err, creationflags=subprocess.CREATE_NO_WINDOW)
    result = {'command': command, 'pid': child.pid, 'start_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'freeze_sha256': sha(freeze_path)}
    (job/'STARTED.json').write_text(json.dumps(result, indent=2))
    print('R38 frozen mass trial PID', child.pid, flush=True)
    try:
        code = child.wait(timeout=1200)
    except subprocess.TimeoutExpired:
        child.kill()
        code = child.wait()
        result['timeout'] = 'Own native child stopped at20minute bound; evidence retained'
result.update(exit_code=code, elapsed_seconds=time.monotonic()-start)
(job/'COMPLETED.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result), flush=True)
raise SystemExit(code)
