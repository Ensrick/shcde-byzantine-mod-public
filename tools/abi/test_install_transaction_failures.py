"""Actual old/new install() file transactions; external ABI/process/lock journal stubbed.

No tool build, SDK, game, installed dependency or native reader is invoked.
Inputs are explicit preserved source paths, not rewritten copies of install().
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', required=True)
    parser.add_argument('--candidate', required=True)
    parser.add_argument('--fixture', required=True)
    args = parser.parse_args()
    root = Path(args.fixture).absolute()
    if root.exists() or 'steamapps' in str(root).casefold() or 'bepinex' in (p.casefold() for p in root.parts):
        raise SystemExit('Use a fresh owned fixture outside game/scanning paths')
    root.mkdir(parents=True)
    result = []
    for label, path in [('baseline', args.baseline), ('candidate', args.candidate)]:
        inst = load(path, 'transaction_' + label)
        inst.game_closed = lambda: None
        inst.no_other_installer = lambda: None
        inst.broken_set = lambda *a, **k: set()
        original_journal = inst.install_lock.journal
        original_replace, original_copy2 = os.replace, shutil.copy2
        original_copyfileobj = shutil.copyfileobj
        modes = ['final_abi', 'receipt', 'journal', 'replace_then_throw', 'partial_temp', 'foreign_temp']
        for mode in modes:
            case = root / (label + '-' + mode)
            game, bundle, backup = case / 'game', case / 'bundle', case / 'game/BepInEx/plugins_archive/fixture'
            bundle.mkdir(parents=True)
            target = game / 'BepInEx/plugins/A/A.dll'
            target.parent.mkdir(parents=True)
            target.write_bytes(b'old assembly')
            source = bundle / 'A.dll'
            source.write_bytes(b'candidate assembly')
            config = game / 'BepInEx/config/user.cfg'
            config.parent.mkdir(parents=True)
            config.write_bytes(b'keep configuration')
            dependency = game / 'BepInEx/plugins/000shcdese/SHCDESE.dll'
            dependency.parent.mkdir(parents=True)
            dependency.write_bytes(b'controlled ABI boundary')
            before, after = inst.sha(target), inst.sha(source)
            migration_target = game / 'BepInEx/plugins/M/M.dll'
            migration_target.parent.mkdir(parents=True)
            migration_target.write_bytes(b'old migration')
            migration_source = bundle / 'M.dll'
            migration_source.write_bytes(b'candidate migration')
            migration_before, migration_after = inst.sha(migration_target), inst.sha(migration_source)
            migration_receipt = {'input': {'sha256': migration_before}, 'output': {'sha256': migration_after},
                                 'targetSe': {'version': 'fixture', 'sha256': inst.sha(dependency)},
                                 'pluginGuid': 'fixture.M', 'pluginVersion': {'before': '0', 'after': '1'},
                                 'ruleCounts': {}}
            migration_receipt_path = bundle / 'M.receipt.json'
            migration_receipt_path.write_text(json.dumps(migration_receipt), encoding='utf-8')
            items = [{'target': migration_target, 'migrated': migration_source, 'receipt': migration_receipt,
                      'receiptFile': migration_receipt_path, 'verifier': 'fixture', 'abicheck': 'fixture'}]
            entries = [{'source': source, 'target': target,
                        'row': {'target': target.relative_to(game).as_posix(),
                                'sha256': after, 'replaces': before, 'version': 'fixture'}}]
            plan = [{'target': target.relative_to(game).as_posix(), 'version': {'after': 'fixture'}}]
            plan.append({'target': migration_target.relative_to(game).as_posix(), 'version': {'after': '1'}})
            receipt_dir = case / 'receipts'
            if mode == 'receipt':
                receipt_dir.write_bytes(b'not a directory')
            if mode == 'foreign_temp':
                target.with_name(target.name + '.abi-new').write_bytes(b'foreign temporary')
            injected = [False]

            def replace(src, dst):
                original_replace(src, dst)
                if mode == 'replace_then_throw' and not injected[0] and Path(dst) == target:
                    injected[0] = True
                    raise OSError('fixture: replace completed then threw')

            def copy2(src, dst, *a, **kw):
                if mode == 'partial_temp' and str(dst).endswith('.abi-new'):
                    Path(dst).write_bytes(b'partial copy')
                    raise OSError('fixture: partial copy')
                return original_copy2(src, dst, *a, **kw)

            def copyfileobj(src, dst, *a, **kw):
                if mode == 'partial_temp' and str(getattr(dst, 'name', '')).endswith('.abi-new'):
                    dst.write(b'partial copy')
                    raise OSError('fixture: partial copy')
                return original_copyfileobj(src, dst, *a, **kw)

            def journal(*a, **kw):
                if mode == 'journal':
                    raise OSError('fixture: receipt publication journal failure')

            inst.run = lambda *a, **kw: SimpleNamespace(returncode=2 if mode == 'final_abi' else 0,
                                                       stdout='fixture external native ABI', stderr='')
            inst.install_lock.journal = journal
            os.replace, shutil.copy2, shutil.copyfileobj = replace, copy2, copyfileobj
            error = None
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    inst.install(SimpleNamespace(receipt_dir=str(receipt_dir)), game, items, entries, plan,
                                 'fixture', backup, 'fixture-source', Path('unentered-AbiCheck.dll'))
            except (Exception, SystemExit) as failure:
                error = str(failure)
            finally:
                os.replace, shutil.copy2, shutil.copyfileobj = original_replace, original_copy2, original_copyfileobj
                inst.install_lock.journal = original_journal
            old = inst.sha(target) == before and inst.sha(migration_target) == migration_before
            temp = target.with_name(target.name + '.abi-new')
            temp_ok = (temp.exists() and temp.read_bytes() == b'foreign temporary') if mode == 'foreign_temp' else not temp.exists()
            (case / 'OBSERVATION.json').write_text(json.dumps({'variant': label, 'mode': mode, 'capturedInstallError': error, 'oldTargets': old, 'temporaryStatePreserved': temp_ok, 'temporaryExists': temp.exists()}, indent=2) + '\n', encoding='utf-8')
            assert config.read_bytes() == b'keep configuration'
            if label == 'candidate':
                assert error is not None and old and temp_ok, (mode, error, old, temp_ok)
                if mode == 'foreign_temp':
                    assert temp.exists() and temp.read_bytes() == b'foreign temporary'
            else:
                # The old path either leaves candidate bytes or leaves/overwrites an owned/foreign temp.
                assert not (error is not None and old and temp_ok), ('baseline RED not reproduced', mode)
            result.append({'variant': label, 'case': mode, 'expectedBaselineRED': label == 'baseline',
                           'error': error, 'oldTargetRestored': old, 'temporaryStatePreserved': temp_ok,
                           'passed': True})
        if label == 'candidate':
            expected_path = case / 'expected-targets.json'
            expected = {'Game': str(game), 'Rows': [
                {'Target': str(target), 'Before': before, 'Candidate': after},
                {'Target': str(migration_target), 'Before': migration_before, 'Candidate': migration_after}]}
            expected_path.write_text(json.dumps(expected), encoding='utf-8')
            inst.validate_expected_targets(expected_path, game, items, entries)
            result.append({'variant': label, 'case': 'exact_expected_domain', 'passed': True,
                           'boundary': 'Actual pure admission helper; no CLI/build/process path entered'})
            extra = {'source': source, 'target': game / 'BepInEx/plugins/X/X.dll',
                     'row': {'sha256': after, 'target': 'BepInEx/plugins/X/X.dll'}}
            try:
                inst.validate_expected_targets(expected_path, game, items, entries + [extra])
            except SystemExit as refused:
                assert 'domain changed' in str(refused)
            else:
                raise AssertionError('Unsnapshotted child target admitted')
            result.append({'variant': label, 'case': 'unsnapshotted_domain_refused', 'passed': True,
                           'boundary': 'Actual pure admission helper; no CLI/build/process path entered'})
    document = {'schema': 'abi_install_transaction_failure_fixture/1', 'passed': True, 'cases': result,
                'boundary': 'Actual install() and filesystem/hash/publication flow. Process/build/tool/native ABI and journal external boundaries stubbed. No real lock or game/native/SDK claim.'}
    (root / 'RESULT.json').write_text(json.dumps(document, indent=2) + '\n', encoding='utf-8')
    print('PASS', len(result), 'old/new actual-install transaction cases')


if __name__ == '__main__':
    main()
