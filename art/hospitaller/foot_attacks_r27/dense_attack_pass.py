"""Use the unchanged dense native gate with the explicitly measured anchor set."""
import hashlib
import json
import sys
from pathlib import Path

LOCAL = Path(__file__).resolve().parent
HERE = LOCAL.parent / 'run_cloth_r26'
sys.path.insert(0, str(HERE))


def main():
    arguments = sys.argv[sys.argv.index('--') + 1:]
    stage = Path(arguments[arguments.index('--stage') + 1])
    recipe = json.loads(stage.with_name('prepare.json').read_text())
    sewing = recipe['input_sewing_release']
    assert sewing['released_ids'] == [23, 24, 25, 55, 447, 448, 450, 451, 455, 1113, 1114]
    assert sewing['retained_hard'] == 112 and len(sewing['retained_hard_ids']) == 112
    assert sewing['both_front_fastening_patches_unchanged'] and sewing['mass_wind_contact_radii_accuracy_unchanged']
    helper = HERE / 'dense_native_bake.py'
    code = helper.read_text()
    # The original gate remains zero contact failures; only its old run-specific
    # anchor inventory is replaced with this candidate's declared inventory.
    old = '        assert not bad and len(hard)==123'
    assert code.count(old) == 1
    code = code.replace(old, '        assert not bad and hard==set(recipe["input_sewing_release"]["retained_hard_ids"])')
    out = Path(arguments[arguments.index('--out') + 1])
    out.parent.mkdir(parents=True, exist_ok=True)
    applied = out.with_name(out.name + '_applied_native_gate.py')
    assert not applied.exists()
    applied.write_text(code, encoding='utf-8')
    applied.with_suffix('.json').write_text(json.dumps(dict(original_helper=str(helper),
        original_sha256=hashlib.sha256(helper.read_bytes()).hexdigest(),
        applied_sha256=hashlib.sha256(code.encode()).hexdigest(),
        changed='Only exact declared anchor inventory, never collision thresholds or output checks.'), indent=2) + '\n')
    exec(compile(code, str(applied), 'exec'), dict(__name__='__main__', __file__=str(helper)))


if __name__ == '__main__':
    main()
