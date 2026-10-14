"""Preserve refused V1; correct nested helper path in a new derivative only."""
from pathlib import Path
import ast
import sys

OWN = Path(__file__).resolve().parent
MEDIA = OWN.parent
V1 = MEDIA / 'inspection_missing_first_v1'
sys.path.insert(0, str(MEDIA))
from common import read, sha, require, write_new


def create(path, content):
    with path.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(content)


def main():
    require(sha(V1 / 'FREEZE.json') == '6f827e266944047ba1d31699c4a80edad24d484cc406c5a0de8ee9d4c5243b9a', 'Refused V1 freeze drift')
    for path, digest in read(V1 / 'FREEZE.json')['inputs'].items():
        require(sha(path) == digest, 'Refused V1 input changed: ' + path)
    source = (V1 / 'run_missing_first_v1.py').read_text()
    old = 'sys.path[:0] = [str(MONITOR), str(SUPPORT), str(OWN.parent)]'
    new = 'sys.path[:0] = [str(MONITOR), str(SUPPORT), str(OWN), str(OWN.parent)]'
    require(source.count(old) == 1, 'Exact diagnosed locator missing')
    fixed = source.replace(old, new)
    require(fixed.replace(new, old) == source, 'Unexpected V2 launcher change')
    ast.parse(fixed)
    create(OWN / 'run_missing_first_v2.py', fixed)
    create(OWN / 'render_missing_first_v1.py', (V1 / 'render_missing_first_v1.py').read_text())
    require(sha(OWN / 'render_missing_first_v1.py') == sha(V1 / 'render_missing_first_v1.py'), 'Renderer bytes changed during locator correction')
    create(OWN / 'README.md', (V1 / 'README.md').read_text().replace('inspection_missing_first_v1/run_missing_first_v1.py', 'inspection_missing_first_v2/run_missing_first_v2.py').replace('`run_missing_first_v1.py`', '`run_missing_first_v2.py`') +
        '\nV1 remains frozen and refused: moving its launcher to a nested directory\n'
        'omitted the original helper directory from Python imports. V2 adds only\n'
        'that explicit directory and checks actual import resolution before freeze.\n')
    checker = (V1 / 'check_and_freeze.py').read_text().replace("'run_missing_first_v1.py'", "'run_missing_first_v2.py'")
    marker = "    write_new(OWN / 'TEST_RECEIPT.json', test)\n"
    require(checker.count(marker) == 1, 'Test extension anchor drift')
    extension = """    # Validate relocation through real imports, without calling main or creating
    # any Windows/process/native object. Function AST equality alone missed V1.
    import importlib.util
    launcher_spec = importlib.util.spec_from_file_location('r39_missing_first_import_only', OWN / 'run_missing_first_v2.py')
    launcher = importlib.util.module_from_spec(launcher_spec)
    launcher_spec.loader.exec_module(launcher)
    expected_gate = MEDIA / 'guarded_dispatch_r1/launch_gate_media_v3.py'
    expected_monitor = MEDIA.parents[0] / 'cloth_pipeline/dispatch_v5/owned_process.py'
    require(Path(sys.modules['launch_gate_media_v3'].__file__).resolve() == expected_gate.resolve(), 'Gate import resolves to an unexpected file')
    require(Path(sys.modules['owned_process'].__file__).resolve() == expected_monitor.resolve(), 'Owned process import resolves to an unexpected file')
    require(launcher.OWN.resolve() == (MEDIA / 'guarded_dispatch_r1').resolve(), 'Original dispatcher directory lost')
    test['real_import_only_check'] = {'status': 'PASS; no main/native/process creation',
        'gate_path': str(expected_gate), 'gate_sha256': sha(expected_gate),
        'monitor_path': str(expected_monitor), 'monitor_sha256': sha(expected_monitor)}
    write_new(OWN / 'TEST_RECEIPT.json', test)
"""
    checker = checker.replace(marker, extension)
    # Freeze the entire refused predecessor alongside the new exact inputs.
    anchor = "    for path in [MEDIA / 'render_v3.py', MEDIA / 'common.py', MEDIA / 'pixel_guard.py', MEDIA / 'package.py',\n"
    require(checker.count(anchor) == 1, 'Freeze extension anchor drift')
    checker = checker.replace(anchor, "    inputs[str(MEDIA / 'inspection_missing_first_v1/FREEZE.json')] = sha(MEDIA / 'inspection_missing_first_v1/FREEZE.json')\n" + anchor)
    ast.parse(checker)
    create(OWN / 'check_and_freeze.py', checker)
    write_new(OWN / 'V1_REFUSAL_AND_V2_DERIVATION.json', {
        'v1_freeze': str(V1 / 'FREEZE.json'), 'v1_freeze_sha256': sha(V1 / 'FREEZE.json'),
        'v1_status': 'REFUSED BEFORE NATIVE LAUNCH; nested launcher misses helper import directory',
        'v1_no_native_launch': True, 'v1_bytes_preserved': True,
        'v2_only_launcher_delta': 'sys.path adds explicit original guarded_dispatch_r1 directory; inverse text comparison exact',
        'v1_launcher_sha256': sha(V1 / 'run_missing_first_v1.py'), 'v2_launcher_sha256': sha(OWN / 'run_missing_first_v2.py'),
        'renderer_bytes_identical_sha256': sha(OWN / 'render_missing_first_v1.py'),
        'process_hardening': 'When relocating a launcher, test actual import-only module resolution and expected helper origins in addition to protected-call AST comparison.',
        'v2_peer_review_required': True, 'native_launches': 0, 'source_writes': 0})
    print('Prepared V2 import-path correction only; original V1 and renderer bytes preserved.')


if __name__ == '__main__':
    main()
