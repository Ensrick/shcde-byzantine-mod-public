"""Fresh bending-damping-only diagnostic fork; mass4 evidence remains immutable."""
from pathlib import Path
import hashlib
import json
import ast

OWN = Path(__file__).resolve().parent
UPSTREAM = OWN.parent / 'mass4_media'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(name, value):
    with (OWN / name).open('xb') as handle:
        handle.write(value if isinstance(value, bytes) else value.encode('utf-8'))


def replace(text, old, new):
    assert text.count(old) == 1, ('One exact replacement required', old)
    return text.replace(old, new)


def main():
    assert sha(UPSTREAM / 'FREEZE.json') == 'c720265837c933e178b9ca293923063c62466141ed25e0181de2d88c2d40aafd'
    upstream = json.loads((UPSTREAM / 'FREEZE.json').read_text())
    for name, digest in upstream['production_recipes'].items():
        assert sha(UPSTREAM / name) == digest, ('Frozen mass4 module changed', name)
    for name in ('cloth_preview.py', 'pixel_guard.py', 'fixed_triangle_connectivity.py'):
        write(name, (UPSTREAM / name).read_bytes())
    common = (UPSTREAM / 'media_common.py').read_text()
    common = replace(common, "BANK_ROOT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/mass4_media')", "BANK_ROOT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/fold002_media')")
    common = replace(common, "CANDIDATE = ROOT / 'pattern_mass4_v1/Lord_R38_Tailored_Cape_Walk.blend'", "CANDIDATE = ROOT / 'pattern_fold002_v1/Lord_R38_Tailored_Cape_Walk.blend'")
    common = replace(common, "BASELINE_SETUP = ROOT / 'pattern_v5_native_v2/setup.json'", "BASELINE_SETUP = ROOT / 'pattern_mass4_v1/setup.json'")
    common = replace(common, "BASELINE_SETUP_SHA256 = '80b64c079e687f968864f78484d17222fe588fcdac7724c1fc120091b1c62113'", "BASELINE_SETUP_SHA256 = '37afc0a1a095ee8d71b0a800b9a7b358182f12bb162816bf14aea82387d5f7a9'")
    common = replace(common, "NATIVE_FREEZE = OWN.parent / 'MASS4_V1_FREEZE.json'", "NATIVE_FREEZE = OWN.parent / 'FOLD002_V1_FREEZE.json'")
    common = replace(common, "NATIVE_FREEZE_SHA256 = '7d18756c03dbaf3dc8c01ede12b29bc6649b345fdf16350f133677b53b50e055'", "NATIVE_FREEZE_SHA256 = '9cf3841209426dc788ffff1bc6950eaeb748ca01177b74d2f2758b6891a2bd43'")
    common = replace(common, "sha(OWN.parent/'build_pattern_mass_trial.py')", "sha(OWN.parent/'build_pattern_fold_trial.py')")
    common = replace(common, "expected=value*4 if parameter=='mass' else value", "expected=float(np.float32(.002)) if parameter=='bending_damping' else value")
    common = replace(common, "'mass_only_setup_verified':True", "'fold_damping_only_setup_verified':True,'bending_damping':float(np.float32(.002))")
    marker = "    input_path=Path(native_freeze['input'])"
    parity = '''    require(native_freeze['changed_parameter']=={'parent':'mass4_v1','bending_damping_old':.02,'bending_damping_new':.002}, 'Wrong declared fold-only change')
    sys.path.insert(0,str(OWN.parent));import mass_recipe_guard
    baseline_dependencies=mass_recipe_guard.dependencies(OWN.parent)
    require(all(native_freeze['dependencies'].get(path)==digest for path,digest in baseline_dependencies.items()), 'Baseline protection proof guards omitted')
    fold_recipe=(OWN.parent/'build_pattern_fold_trial.py').read_text()
    require(fold_recipe.count('cs.bending_damping=.002;')==1, 'Fold-only recipe replacement missing or duplicated')
    require(fold_recipe.replace('cs.bending_damping=.002;','cs.bending_damping=.02;')==(OWN.parent/'build_pattern_mass_trial.py').read_text(), 'Undeclared native recipe change beyond angular damping')
'''
    common = replace(common, marker, parity + marker)
    common = common.replace('mass4 native', 'fold002 native').replace('Mass-only solver', 'Fold-only solver').replace('Mass-only', 'Fold-only').replace('mass-only', 'fold-only').replace('Frozen mass1 baseline setup', 'Frozen mass4 baseline setup').replace('Wrong solver mass trial', 'Wrong inherited solver mass4 profile')
    write('media_common.py', common)
    render = (UPSTREAM / 'render.py').read_text().replace('media_mass4_v1', 'media_fold002_v1').replace('mass4 diagnostic', 'fold002 diagnostic').replace('mass4 actual saved', 'fold002 actual saved')
    write('render.py', render)
    binder = (UPSTREAM / 'bind_candidate.py').read_text().replace('mass4 native', 'fold002 native').replace('R38 mass4 completed', 'R38 fold002 completed').replace('Mass4 immutable native', 'Fold002 immutable native')
    write('bind_candidate.py', binder)
    dependencies = json.loads((UPSTREAM / 'DEPENDENCIES.json').read_text())
    key = 'art/lord/varangian_base/cape_arms_r38/mass4_media/fixed_triangle_connectivity.py'
    digest = dependencies['repo_files'].pop(key)
    dependencies['repo_files']['art/lord/varangian_base/cape_arms_r38/fold002_media/fixed_triangle_connectivity.py'] = digest
    for name in ('FOLD002_V1_FREEZE.json', 'build_pattern_fold_trial.py', 'mass_recipe_guard.py'):
        dependencies['repo_files']['art/lord/varangian_base/cape_arms_r38/' + name] = sha(OWN.parent / name)
    write('DEPENDENCIES.json', json.dumps(dependencies, indent=2))
    write('PORT_PROVENANCE.json', json.dumps({'upstream_freeze': {'path': str(UPSTREAM / 'FREEZE.json'), 'sha256': sha(UPSTREAM / 'FREEZE.json')},
                                           'upstream_production_recipes': upstream['production_recipes'],
                                           'scope': 'Only new fold002_media files written; mass4/pattern/R36/R37 bytes remain untouched.'}, indent=2))
    for path in OWN.glob('*.py'):
        ast.parse(path.read_text(), filename=str(path))
    for name, digest in upstream['production_recipes'].items():
        assert sha(UPSTREAM / name) == digest
    print('Fold002 diagnostic-only port prepared')


if __name__ == '__main__':
    main()
