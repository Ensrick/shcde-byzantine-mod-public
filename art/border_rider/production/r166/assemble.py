"""Assemble complete verified base and six/seven independent variant layer sets.

Output is a fresh candidate folder, not the live game or the historical assets.
Runtime selection/save integration and review remain mandatory before staging.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

O = Path(__file__).resolve().parent
R = O.parents[3]
S = O.parent / 'r164'
sys.path.insert(0, str(O))
from run_variants import ready_manifest, driver


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    a = parser.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to((R / 'runtime/border-rider-actions').resolve()), 'Package stays in the owned runtime component, matching prepare_art.py'
    assert not out.exists(), 'Use a fresh candidate output; historical/partial assets are protected'
    plan = json.loads((O / 'plan.json').read_bytes())
    export = json.loads((O / 'VARIANT_EXPORT_RECEIPT.json').read_bytes())
    assert export['complete'] and export['changed_layer_jobs'] == 319
    driver.check_frozen(plan)
    # Validate all actual packed variants before creating a package.
    for row in plan['actions']:
        for family, keys in [('coat', plan['coats'][1:]), ('shield', plan['shields'][1:])]:
            for key in keys:
                assert ready_manifest(family, key, row['id'])
    subprocess.run([sys.executable, str(R / 'runtime/border-rider-actions/prepare_art.py'), '--game', str(a.game), '--out', str(out)], cwd=R, check=True)
    entries = []
    for row in plan['actions']:
        action = row['id']
        for family, keys in [('coat', plan['coats']), ('shield', plan['shields'])]:
            layer = 'lower' if family == 'coat' else 'upper'
            for index, key in enumerate(keys):
                if index == 0:
                    folder = out / action / layer
                    packed = json.loads((S / '_work/atlas' / action / layer / 'manifest.json').read_bytes())
                else:
                    original = O / '_work/atlas' / family / key / action / layer
                    packed = ready_manifest(family, key, action)
                    folder = out / 'variants' / family / key / action / layer
                    folder.mkdir(parents=True, exist_ok=False)
                    for name in ['frames.tsv'] + [p[field] for p in packed['pages'] for field in ['file', 'mask']]:
                        shutil.copyfile(original / name, folder / name)
                files = {p.name: driver.sha(p) for p in sorted(folder.iterdir()) if p.is_file()}
                entries.append(dict(axis=family, key=key, action=action, layer=layer,
                                    directory=folder.relative_to(out).as_posix(), alias=index == 0,
                                    frames=row['samples'] * 8, alpha_and_layout_exact=True,
                                    changed_rgb_pixels=packed.get('changed_rgb_pixels', 0), files=files))
    manifest = dict(schema='border-rider-variants-r166/1', complete=True,
                    coats=plan['coats'], shields=plan['shields'], runtime_min_version='0.1.3',
                    selection='independent remaining pools6+7; exact persisted unit choices and future pools',
                    layers=entries, installed=False, export_receipt_sha256=driver.sha(O / 'VARIANT_EXPORT_RECEIPT.json'))
    driver.save(out / 'variants.json', manifest)
    (out / 'variant-catalog.tsv').write_text('axis\tkey\taction\tlayer\tdirectory\n' + ''.join('\t'.join(str(e[k]) for k in ['axis', 'key', 'action', 'layer', 'directory']) + '\n' for e in entries))
    (out / 'variant-contract.tsv').write_text('schema\tborder-rider-variants-r166/1\ncomplete_actions\t29\ncoat_options\t6\nshield_options\t7\nlayer_entries\t377\nlayout\tbase-exact\nselection\tindependent-saved-pools6+7\n')
    package = json.loads((out / 'export-package.json').read_bytes())
    package.update(base_export_package_sha256=driver.sha(out / 'export-package.json'),
                   variants_exported=True, variant_manifest_sha256=driver.sha(out / 'variants.json'),
                   variant_export_receipt_sha256=driver.sha(O / 'VARIANT_EXPORT_RECEIPT.json'))
    driver.save(out / 'export-package.json', package)
    gate = importlib.util.spec_from_file_location('br_variant_contract', R / 'runtime/border-rider-actions/variants_r166/contract.py')
    module = importlib.util.module_from_spec(gate)
    gate.loader.exec_module(module)
    # This is an art-only validation with the REQUIRED future runtime version;
    # stage.py checks the actual committed info.json and refuses0.1.2.
    proof = module.verify_complete(out, '0.1.3')
    (out / 'sha256.tsv').write_text(''.join(driver.sha(p) + '\t' + p.relative_to(out).as_posix() + '\n' for p in sorted(out.rglob('*')) if p.is_file() and p.name != 'sha256.tsv'))
    print('VERIFIED COMPLETE VARIANT ART PACKAGE', proof, 'NOT INSTALLED')


if __name__ == '__main__':
    main()
