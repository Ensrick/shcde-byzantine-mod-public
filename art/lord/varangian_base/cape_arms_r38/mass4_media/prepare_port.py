"""Create a new diagnostic-only renderer from immutable pattern media bytes."""
from pathlib import Path
import hashlib
import json
import datetime
import ast
import shutil

OWN = Path(__file__).resolve().parent
UPSTREAM = OWN.parent / 'pattern_media'
BANK = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/mass4_media')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write(name, value):
    data = value if isinstance(value, bytes) else value.encode('utf-8')
    with (OWN / name).open('xb') as handle:
        handle.write(data)


def replace(text, old, new):
    assert text.count(old) == 1, ('Port replacement must have one exact source match', old)
    return text.replace(old, new)


def main():
    upstream_freeze = json.loads((UPSTREAM / 'FREEZE.json').read_text())
    for name, digest in upstream_freeze['production_recipes'].items():
        assert sha(UPSTREAM / name) == digest, ('Frozen upstream changed', name)
    provenance = {'upstream_freeze': {'path': str(UPSTREAM / 'FREEZE.json'), 'sha256': sha(UPSTREAM / 'FREEZE.json')},
                  'upstream_production_recipes': upstream_freeze['production_recipes'],
                  'scope': 'Fresh mass4-only diagnostic fork. No upstream bytes changed.'}
    for name in ('cloth_preview.py', 'pixel_guard.py', 'fixed_triangle_connectivity.py'):
        write(name, (UPSTREAM / name).read_bytes())
    common = (UPSTREAM / 'media_common.py').read_text()
    common = replace(common, "BANK_ROOT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/pattern_media')",
                     "BANK_ROOT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/mass4_media')\nNATIVE_BINDING = BANK_ROOT / 'NATIVE_INPUTS.json'")
    common = replace(common, "CANDIDATE = ROOT / 'pattern_v5_native_v2/Lord_R38_Tailored_Cape_Walk.blend'",
                     "CANDIDATE = ROOT / 'pattern_mass4_v1/Lord_R38_Tailored_Cape_Walk.blend'\nBASELINE_SETUP = ROOT / 'pattern_v5_native_v2/setup.json'\nBASELINE_SETUP_SHA256 = '80b64c079e687f968864f78484d17222fe588fcdac7724c1fc120091b1c62113'")
    common = replace(common, "NATIVE_FREEZE = OWN.parent / 'PATTERN_NATIVE_FREEZE_V2.json'", "NATIVE_FREEZE = OWN.parent / 'MASS4_V1_FREEZE.json'")
    common = replace(common, "NATIVE_FREEZE_SHA256 = '4bdcae5002b0e130d6a8486df5893a9c0ca4d54caca8cde6b8c498da88a258ea'",
                     "NATIVE_FREEZE_SHA256 = '7d18756c03dbaf3dc8c01ede12b29bc6649b345fdf16350f133677b53b50e055'")
    common = replace(common, "('media_common.py', 'cloth_preview.py', 'render.py', 'video_io.py', 'package_video.py', 'compose_overview.py', 'DEPENDENCIES.json', 'pixel_guard.py', 'fixed_triangle_connectivity.py')",
                     "('media_common.py', 'cloth_preview.py', 'render.py', 'DEPENDENCIES.json', 'pixel_guard.py', 'fixed_triangle_connectivity.py', 'bind_candidate.py')")
    start = common.index('def require_frozen_inputs(inputs):')
    end = common.index('\ndef candidate_inputs(candidate):', start)
    binding = '''def require_frozen_inputs(inputs):
    """The completed native is bound separately after recipe freeze, before any pixels."""
    require((OWN/'FREEZE.json').exists(), 'Diagnostic recipe must be frozen first')
    require(read_json(OWN/'FREEZE.json')['production_recipes']==recipe_hashes(), 'Frozen diagnostic modules changed')
    require(NATIVE_BINDING.exists() and not NATIVE_BINDING.is_symlink(), 'Completed native input binding must precede pixels')
    binding=read_json(NATIVE_BINDING)
    require(binding['recipe_freeze_sha256']==sha(OWN/'FREEZE.json') and binding['production_recipes']==recipe_hashes(), 'Native binding names another recipe')
    frozen=binding['native_inputs']
    required=('source','source_sha256','actor_source','actor_source_sha256','build_receipt','build_sha256',
              'native_samples','native_samples_sha256','native_setup_receipt','native_setup_sha256',
              'native_actor_phase_receipt','native_actor_phase_sha256','pattern_input','pattern_input_sha256',
              'input_gate','input_gate_sha256','native_dispatch_freeze','native_dispatch_freeze_sha256')
    require(all(key in inputs for key in required), 'Missing actual native binding identity')
    for key in set(inputs).intersection(frozen):
        if key in ('native_wrap_gap_m','native_all_sample_pin_error_m'):
            require(abs(inputs[key]-frozen[key])<1e-12, 'Actual native scalar differs from bound samples: '+key)
        else:
            require(inputs[key]==frozen[key], 'Completed mass4 native input drift: '+key)

'''
    common = common[:start] + binding + common[end:]
    common = replace(common, 'def candidate_inputs(candidate):', 'def candidate_inputs(candidate, require_binding=True):')
    common = replace(common, "sha(OWN.parent/'build_pattern_native_v2.py')", "sha(OWN.parent/'build_pattern_mass_trial.py')")
    marker = "    actor_path=candidate.parent/'source_actor_phases.json';actor_receipt=read_json(actor_path)"
    mass_check = '''    require(native_freeze['mass_scale']==4.0 and setup['mass_scale']==4.0, 'Wrong solver mass trial')
    require(setup['mass_units_note']=='Solver parameter only; not a calibrated wool mass.', 'Mass calibration must not be implied')
    require(sha(BASELINE_SETUP)==BASELINE_SETUP_SHA256, 'Frozen mass1 baseline setup changed')
    baseline=read_json(BASELINE_SETUP)
    require(set(setup)==set(baseline)|{'mass_scale','mass_units_note'}, 'Undeclared setup fields in mass-only trial')
    for key in baseline:
        if key=='freeze_sha256':
            continue
        if key=='profile':
            require(set(setup[key])==set(baseline[key]), 'Solver profile fields changed')
            for parameter,value in baseline[key].items():
                expected=value*4 if parameter=='mass' else value
                require(abs(setup[key][parameter]-expected)<1e-12, 'Mass-only solver profile differs: '+parameter)
        else:
            require(setup[key]==baseline[key], 'Nonmass native setup differs: '+key)
'''
    common = replace(common, marker, mass_check + marker)
    common = replace(common, "            'native_all_sample_pin_error_m':pin_error}",
                     "            'native_all_sample_pin_error_m':pin_error,'solver_mass_scale':4.0,\n            'mass_only_setup_verified':True,'baseline_setup':str(BASELINE_SETUP),'baseline_setup_sha256':BASELINE_SETUP_SHA256}")
    common = replace(common, '    require_frozen_inputs(result)\n    return result', '    if require_binding:require_frozen_inputs(result)\n    return result')
    common = replace(common, "    for key in ('pattern_input','input_gate','native_dispatch_freeze'):", "    for path,digest in read_json(NATIVE_FREEZE)['dependencies'].items():require(sha(path)==digest,'Native dependency drift after binding: '+path)\n    for key in ('pattern_input','input_gate','native_dispatch_freeze','baseline_setup'):")
    write('media_common.py', common)
    render = (UPSTREAM / 'render.py').read_text()
    render = replace(render, "parser.add_argument('--bank', default='media_pattern_v1')", "parser.add_argument('--bank', default='media_mass4_v1')")
    render = replace(render, "    if args.diagnostic_stills:\n        require(args.view == 'all',", "    require(args.diagnostic_stills, 'Only the three requested mass4 diagnostic stills are authorized by this recipe')\n    if args.diagnostic_stills:\n        require(args.view == 'all',")
    render = replace(render, 'intent = dict(inputs, view=view, cape_object=CAPE, frame_numbers=list(FRAMES), dimensions=list(SIZE),',
                     'intent = dict(inputs, view=view, cape_object=CAPE, frame_numbers=[], dimensions=list(STILL_SIZE),')
    render = replace(render, 'playback_fps=FPS, duration_seconds=SECONDS, native_fps=60,', 'playback_fps=None, duration_seconds=None, native_fps=60,')
    render = replace(render, "'completed_frames': len(files), 'expected_frames': 60,", "'completed_frames': len(files), 'expected_frames': 0,")
    render = replace(render, 'image_receipts=image_records, preview_cleanup=cleanup,', 'image_receipts=image_records, preview_cleanup=cleanup, cape_preview_red=red_receipt, cape_preview_blue=None,')
    write('render.py', render)
    dependencies = json.loads((UPSTREAM / 'DEPENDENCIES.json').read_text())
    old_path = 'art/lord/varangian_base/cape_arms_r38/pattern_media/fixed_triangle_connectivity.py'
    digest = dependencies['repo_files'].pop(old_path)
    dependencies['repo_files']['art/lord/varangian_base/cape_arms_r38/mass4_media/fixed_triangle_connectivity.py'] = digest
    for name in ('MASS4_V1_FREEZE.json', 'build_pattern_mass_trial.py', 'MASS_TRIAL_DERIVATION.json'):
        dependencies['repo_files']['art/lord/varangian_base/cape_arms_r38/' + name] = sha(OWN.parent / name)
    write('DEPENDENCIES.json', json.dumps(dependencies, indent=2))
    write('PORT_PROVENANCE.json', json.dumps(provenance, indent=2))
    for path in OWN.glob('*.py'):
        ast.parse(path.read_text(), filename=str(path))
    for name, digest in upstream_freeze['production_recipes'].items():
        assert sha(UPSTREAM / name) == digest, ('Upstream changed during port', name)
    assert shutil.disk_usage(BANK.parent).free > 100_000_000
    print('Mass4 diagnostic-only port prepared; original pattern bytes preserved', flush=True)


if __name__ == '__main__':
    main()
