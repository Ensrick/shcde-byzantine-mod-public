"""Fail closed on physics-recipe drift or omitted baseline evidence dependencies."""
from pathlib import Path
import hashlib
import json

BASE_SHA = '0d2f93aa5fd34cc1e11b4df3c2ff0f0c56e6b37c6d69a9da133ecc17b1a0fc0c'
FREEZE_SHA = '4bdcae5002b0e130d6a8486df5893a9c0ca4d54caca8cde6b8c498da88a258ea'
OLD_MASS = 'cs.quality=16; cs.mass=2.6825/n; cs.air_damping=1554/n'
NEW_MASS = "assert 1 < freeze['mass_scale'] <= 32\n    cs.quality=16; cs.mass=freeze['mass_scale']*2.6825/n; cs.air_damping=1554/n"
OLD_META = "'vertices':n,'pins':pins.tolist(),'warmup':warmup"
NEW_META = "'vertices':n,'mass_scale':freeze['mass_scale'],'mass_units_note':'Solver parameter only; not a calibrated wool mass.','pins':pins.tolist(),'warmup':warmup"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def require_parity(base, mass):
    for before, after in ((OLD_MASS, NEW_MASS), (OLD_META, NEW_META)):
        if mass.count(after) != 1:
            raise ValueError('Declared mass-only substitution is missing or duplicated')
        mass = mass.replace(after, before)
    if mass != base:
        raise ValueError('Undeclared native recipe change')

def dependencies(own):
    own = Path(own)
    base_path = own/'build_pattern_native_v2.py'
    mass_path = own/'build_pattern_mass_trial.py'
    baseline = own/'PATTERN_NATIVE_FREEZE_V2.json'
    if sha(base_path) != BASE_SHA or sha(baseline) != FREEZE_SHA:
        raise ValueError('Frozen baseline drift')
    require_parity(base_path.read_text(), mass_path.read_text())
    derivation_path = own/'MASS_TRIAL_DERIVATION.json'
    derivation = json.loads(derivation_path.read_text())
    if derivation['base_sha256'] != BASE_SHA or derivation['new_sha256'] != sha(mass_path):
        raise ValueError('Derivation does not bind actual recipe bytes')
    original = json.loads(baseline.read_text())['dependencies']
    for path, expected in original.items():
        if sha(path) != expected:
            raise ValueError('Baseline dependency or evidence drift: '+path)
    # Preserve every baseline proof guard, replacing only the physical recipe.
    merged = {path: expected for path, expected in original.items()
              if Path(path).resolve() != base_path.resolve()}
    for path in (mass_path, derivation_path, Path(__file__).resolve()):
        merged[str(path)] = sha(path)
    return merged

if __name__ == '__main__':
    own = Path(__file__).resolve().parent
    deps = dependencies(own)
    base = (own/'build_pattern_native_v2.py').read_text()
    mass = (own/'build_pattern_mass_trial.py').read_text()
    probes = {'headwind_removed': mass.replace('wind.field.strength=2;', 'wind.field.strength=0;'),
              'damping_changed': mass.replace('cs.bending_damping=.02;', 'cs.bending_damping=.1;'),
              'mass_guard_deleted': mass.replace("assert 1 < freeze['mass_scale'] <= 32", 'assert True')}
    for name, damaged in probes.items():
        try:
            require_parity(base, damaged)
        except ValueError:
            continue
        raise AssertionError('Damaged recipe accepted: '+name)
    print(json.dumps({'status':'PASS','baseline_dependencies':len(json.loads((own/'PATTERN_NATIVE_FREEZE_V2.json').read_text())['dependencies']),
                      'future_dependencies':len(deps),'negative_recipe_probes_refused':list(probes),
                      'native_runs':0,'source_writes':0}, indent=2))
