"""Actual updater/shared-transaction filesystem regression, no SDK or game calls.

The process census, install-lock service, Git provenance and external ABI process
are controlled boundaries. Archive, replacement, hashes, receipts and undo use
real temporary files through the selected production source, not a copied model.
"""
import argparse
import contextlib
import datetime
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace
import zipfile


def load(path, name, abi_directory, game_install):
    sys.modules.pop('install_abi_migration', None)
    sys.path[:0] = [str(abi_directory), str(game_install)]
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def package(module, version):
    p = module.PLUGIN
    publisher = 'BepInEx/tools/APISharedWorkshopPublisher/'
    bootstrap = 'BepInEx/patchers/APIShared.DependencyBootstrap.dll'
    entries = {p + 'APIShared.dll': ('runtime ' + version).encode(),
               p + 'APIShared.Content.dll': ('content ' + version).encode(),
               bootstrap: ('bootstrap ' + version).encode(),
               p + 'info.json': json.dumps({'Version': version}).encode(),
               publisher + 'PublisherText.ps1': ('publisher ' + version).encode()}
    pair = {'Version': version, 'RuntimeSHA256': module.sha_bytes(entries[p + 'APIShared.dll']),
            'ContentSHA256': module.sha_bytes(entries[p + 'APIShared.Content.dll']),
            'BootstrapSHA256': module.sha_bytes(entries[bootstrap])}
    entries[p + 'dependency-bootstrap-pair.json'] = json.dumps(pair).encode()
    for prefix, name in [(p, 'apishared-workshop-files.json'), (publisher, 'publisher-files.json')]:
        rows = [{'Path': key[len(prefix):], 'Sha256': module.sha_bytes(data)}
                for key, data in entries.items() if key.startswith(prefix)]
        entries[prefix + name] = json.dumps({'Files': rows, 'Version': version}).encode()
    return entries


def reader_races(module, root, candidate):
    """Rewrite an authenticated file after read_bytes returns, before any reopen.

    The source readers must parse the already authenticated buffer. This uses
    their actual production functions; the swap is the controlled boundary.
    """
    root.mkdir(parents=True)
    payloads = [package(module, '0.73.4'), package(module, '0.74.0')]
    archives = []
    for entries in payloads:
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as output:
            for name, data in entries.items():
                output.writestr(name, data)
        archives.append(stream.getvalue())
    path = root / 'package.zip'
    path.write_bytes(archives[0])
    original_read = Path.read_bytes
    changed = [False]

    def read_swapping(current):
        raw = original_read(current)
        if current == path and not changed[0]:
            changed[0] = True
            path.write_bytes(archives[1])
        return raw

    try:
        Path.read_bytes = read_swapping
        _, parsed, _ = module.read_package(path, module.sha_bytes(archives[0]))
    finally:
        Path.read_bytes = original_read
    stable = parsed == '0.73.4'
    assert changed[0] and stable == candidate, ('package reader swap', parsed, candidate)
    results = [{'mode': 'package_reader_swap', 'candidate': candidate, 'parsedVersion': parsed,
                'authenticatedVersion': '0.73.4', 'swapOccurred': True, 'contractPassed': stable}]
    if candidate:
        old = payloads[0]
        receipt = {'files': {name: module.sha_bytes(data) for name, data in old.items()},
                   'previousPluginFiles': {name[len(module.PLUGIN):]: module.sha_bytes(data)
                                           for name, data in old.items() if name.startswith(module.PLUGIN)}}
        proof = {'PluginGuid': 'APIShared_Serp',
                 'Package': {'Files': [{'Path': name, 'Sha256': module.sha_bytes(data)} for name, data in old.items()]}}
        path = root / 'old-provenance.json'
        raw = json.dumps(proof).encode()
        path.write_bytes(raw)
        changed[0] = False
        proof['PluginGuid'] = 'foreign rewritten proof'
        replacement = json.dumps(proof).encode()

        def proof_swapping(current):
            data = original_read(current)
            if current == path and not changed[0]:
                changed[0] = True
                path.write_bytes(replacement)
            return data

        try:
            Path.read_bytes = proof_swapping
            rows = module.legacy_originals(receipt, path, module.sha_bytes(raw))
        finally:
            Path.read_bytes = original_read
        assert changed[0] and rows == receipt['files']
        results.append({'mode': 'provenance_reader_swap', 'candidate': True, 'swapOccurred': True,
                        'contractPassed': True})
    (root / 'OBSERVATION.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    return results


def matches(game, entries):
    return all((game / name).is_file() and (game / name).read_bytes() == data for name, data in entries.items())


def combat_audio_bundle(module, root, game, old, new, stale):
    """Stage only the two existing companion files as a hash-pinned ABI bundle."""
    prefix = 'BepInEx/plugins/ByzantineCombatAudio/'
    dll, info = prefix + 'ByzantineCombatAudio.dll', prefix + 'info.json'
    installed = {dll: b'old companion DLL',
                 info: json.dumps({'GUID': 'ByzantineCombatAudio', 'Version': '0.2.0.1'}).encode()}
    replacement = {dll: b'new companion DLL',
                   info: json.dumps({'GUID': 'ByzantineCombatAudio', 'Version': '0.2.0.2'}).encode()}
    (game / prefix).mkdir()
    bundle = root / 'combination'
    bundle.mkdir()
    rows = []
    for target, content in replacement.items():
        (game / target).write_bytes(installed[target])
        source = Path(target).name
        (bundle / source).write_bytes(content)
        rows.append({'target': target, 'source': source, 'sha256': module.sha_bytes(content),
                     'version': '0.2.0.2',
                     'replaces': '0' * 64 if stale and target == info else module.sha_bytes(installed[target])})
    manifest = bundle / 'new-files.json'
    manifest.write_text(json.dumps(rows), encoding='utf-8')
    old.update(installed)
    new.update(replacement)
    return ['--combat-audio-bundle', str(bundle), '--combat-audio-sha256', module.sha(manifest)], set(replacement), info


def case(module, root, mode, candidate):
    game = root / 'game'
    game.mkdir(parents=True)
    old, new = package(module, '0.73.4'), package(module, '0.74.0')
    for name, data in old.items():
        path = game / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    dependency = game / 'BepInEx/plugins/000shcdese/SHCDESE.dll'
    dependency.parent.mkdir(parents=True)
    dependency.write_bytes(b'controlled installed dependency')
    protected = {game / (module.PLUGIN + 'user.note'): b'author data',
                 game / 'BepInEx/config/APIShared_Serp.cfg': b'author config',
                 game / 'BepInEx/patchers/Foreign.dll': b'foreign patcher',
                 game / 'BepInEx/tools/Foreign/tool.txt': b'foreign tool'}
    for path, data in protected.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    if mode == 'unsupported_addition':
        new['BepInEx/tools/APISharedWorkshopPublisher/extra.txt'] = b'new member'
    elif mode == 'unsupported_removal':
        del new['BepInEx/tools/APISharedWorkshopPublisher/PublisherText.ps1']
    elif mode == 'changed_owned_member':
        name = module.PLUGIN + 'APIShared.dll'
        old[name] = b'author-modified package file'
        (game / name).write_bytes(old[name])
    archive = root / 'package.zip'
    with zipfile.ZipFile(archive, 'w') as output:
        for name, data in new.items():
            output.writestr(name, data)
    audio_args, audio_targets, audio_info = [], set(), None
    if mode.startswith('combined_'):
        audio_args, audio_targets, audio_info = combat_audio_bundle(
            module, root, game, old, new, stale=mode == 'combined_stale_preimage')
        bow = (game / audio_info).with_name('BowShots.dat')
        protected[bow] = b'author bow asset'
        bow.write_bytes(protected[bow])
    module.RECEIPTS = root / 'receipts'
    module.REPO = root / 'repo'
    module.REPO.mkdir()
    state = {'held': False, 'injected': False, 'release': 0}
    released = []
    g = module.guarded
    lock = module.install_lock
    saved = {name: getattr(lock, name) for name in ['acquire', 'release', 'read_lock', 'paths', 'journal']}
    original_replace, original_move = os.replace, shutil.move
    original_copy, original_write, original_open = shutil.copyfileobj, Path.write_bytes, Path.open
    original_datetime = module.datetime.datetime
    class FixedDate(datetime.datetime):
        @classmethod
        def now(cls, *args, **kwargs):
            return original_datetime(2026, 11, 30, 12, 0, 0, 123456)
    module.datetime.datetime = FixedDate

    def closed():
        if mode == 'game_after_lock' and state['held']:
            raise SystemExit('fixture: foreign game appeared after lock')

    def acquire(*args, **kwargs):
        state['held'] = True
        return 'fixture-token'

    def release(*args, **kwargs):
        if audio_targets:
            released.append('original' if matches(game, old) else 'candidate' if matches(game, new) else 'mixed')
        state['held'] = False
        state['release'] += 1
        return True

    def journal(*args, **kwargs):
        if mode == 'journal':
            raise OSError('fixture: journal publication failure')

    target = game / 'BepInEx/patchers/APIShared.DependencyBootstrap.dll'
    if mode == 'foreign_temp':
        target.with_name(target.name + '.abi-new').write_bytes(b'foreign temporary')
    foreign_receipt = module.RECEIPTS / ('20261130-120000-123456-install.json' if candidate else '20261130-120000-install.json')
    if mode == 'foreign_receipt':
        foreign_receipt.parent.mkdir()
        foreign_receipt.write_bytes(b'foreign receipt')

    def replace(source, destination):
        if mode == 'combined_second_write' and Path(destination) == game / audio_info:
            # The APIShared package and the first Audio file have changed by this point.
            mixed = {**new, audio_info: old[audio_info]}
            assert state['held'] and matches(game, mixed)
            state['injected'] = True
            raise OSError('fixture: second companion write failed')
        original_replace(source, destination)
        if mode in ('rename_then_throw', 'foreign_target') and Path(destination) == target and not state['injected']:
            state['injected'] = True
            if mode == 'foreign_target':
                Path(destination).write_bytes(b'foreign target edit')
            raise OSError('fixture: replacement completed then threw')

    def move(source, destination, *args, **kwargs):
        value = original_move(source, destination, *args, **kwargs)
        if mode == 'rename_then_throw' and Path(source) == game / module.PLUGIN and not state['injected']:
            state['injected'] = True
            raise OSError('fixture: old folder move completed then threw')
        return value

    def copyfileobj(source, destination, *args, **kwargs):
        if mode == 'partial_write' and str(getattr(destination, 'name', '')).endswith('.abi-new') and not state['injected']:
            state['injected'] = True
            destination.write(b'partial candidate')
            raise OSError('fixture: partial temporary write')
        return original_copy(source, destination, *args, **kwargs)

    def write_bytes(path, data):
        if mode == 'partial_write' and path.is_relative_to(game) and not state['injected']:
            state['injected'] = True
            original_write(path, b'partial candidate')
            raise OSError('fixture: partial live write')
        return original_write(path, data)

    class FailingReceipt:
        def __init__(self, stream):
            self.stream = stream
        def __enter__(self):
            self.stream.__enter__()
            return self
        def __exit__(self, *args):
            return self.stream.__exit__(*args)
        def __getattr__(self, name):
            return getattr(self.stream, name)
        def write(self, text):
            self.stream.write(text)
            self.stream.flush()
            raise OSError('fixture: receipt persisted then threw')

    def opened(path, *args, **kwargs):
        mode_text = kwargs.get('mode', args[0] if args else 'r')
        stream = original_open(path, *args, **kwargs)
        if mode == 'receipt_persist' and path.parent == module.RECEIPTS and any(x in mode_text for x in ['w', 'x']):
            return FailingReceipt(stream)
        return stream

    g.game_closed, g.no_other_installer, g.tools_commit = closed, lambda: None, lambda: 'controlled-source'
    g.broken_set = lambda *args, **kwargs: set()
    def external_run(argv, **kwargs):
        if argv[0] == 'git':
            text = (' M tools/dependencies/update_apishared.py' if mode == 'dirty_updater' else '') if 'status' in argv else 'f' * 40
            return SimpleNamespace(returncode=0, stdout=text, stderr='')
        return SimpleNamespace(returncode=2 if mode == 'final_abi' else 0, stdout='controlled whole-install ABI', stderr='')
    g.run = external_run
    if hasattr(module, 'abicheck'):
        module.abicheck = lambda *args: (2 if mode == 'final_abi' else 0, 'controlled whole-install ABI')
    lock.acquire, lock.release = acquire, release
    lock.read_lock = lambda *args: {'token': 'fixture-token'} if state['held'] else None
    lock.paths = lambda *args: (root / 'controlled.lock',)
    lock.journal = journal
    if candidate and mode == 'adapter':
        module.PackageTransaction.adapt_receipt = lambda *args: (_ for _ in ()).throw(OSError('fixture: receipt adapter failed'))
    legacy_path = root / 'legacy-install.json'
    provenance_path = root / 'trusted-old-official-provenance.json'
    provenance_digest = None
    if candidate and mode.startswith('legacy_'):
        kept = game / 'BepInEx/plugins_archive/legacy-package'
        for name, data in old.items():
            source = kept / 'APIShared_Serp' / name[len(module.PLUGIN):] if name.startswith(module.PLUGIN) else kept / 'replaced' / name
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(data)
        for name, data in new.items():
            (game / name).write_bytes(data)
        previous = {name[len(module.PLUGIN):]: module.sha_bytes(data) for name, data in old.items() if name.startswith(module.PLUGIN)}
        if mode == 'legacy_missing_preimage':
            del previous['APIShared.dll']
        legacy_path.write_text(json.dumps({'schema': 'apishared_install/1', 'action': 'install', 'archive': str(kept),
                                         'files': {name: module.sha_bytes(data) for name, data in new.items()},
                                         'previousPluginFiles': previous}))
        provenance = {'PluginGuid': 'APIShared_Serp', 'Version': '0.73.4',
                      'Package': {'Files': [{'Path': name, 'Sha256': module.sha_bytes(data)} for name, data in old.items()]}}
        if mode == 'legacy_incomplete_proof':
            provenance['Package']['Files'].pop()
        provenance_path.write_text(json.dumps(provenance))
        provenance_digest = module.sha(provenance_path)
        if mode == 'legacy_wrong_proof_hash':
            provenance_digest = '0' * 64
        if mode == 'legacy_corrupt_backup':
            (kept / 'APIShared_Serp/APIShared.dll').write_bytes(b'foreign backup edit')
    old_argv = sys.argv
    error = None
    try:
        os.replace, shutil.move, shutil.copyfileobj = replace, move, copyfileobj
        Path.write_bytes, Path.open = write_bytes, opened
        sys.argv = ['update_apishared.py', 'install', '--game', str(game), '--zip', str(archive), '--sha256', module.sha(archive), *audio_args]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            if candidate and mode.startswith('legacy_'):
                sys.argv = ['update_apishared.py', 'rollback', '--game', str(game), '--receipt', str(legacy_path)]
                if mode != 'legacy_missing_proof':
                    sys.argv += ['--provenance', str(provenance_path), '--provenance-sha256', provenance_digest]
            module.main()
            if candidate and mode in ('roundtrip', 'new_corrupt_backup', 'combined_roundtrip'):
                receipt = next(module.RECEIPTS.glob('*-install.json'))
                if mode == 'combined_roundtrip':
                    recorded = json.loads(receipt.read_text(encoding='utf-8'))
                    assert recorded['combatAudio']['files'] == {name: module.sha_bytes(new[name]) for name in audio_targets}
                    assert set(recorded['files']) == set(new) - audio_targets
                    rows = recorded['transaction']['newFiles']
                    assert {row['target']: row['inputSha256'] for row in rows} == {
                        name: module.sha_bytes(data) for name, data in old.items()}
                    assert len(rows) == len(old) and released == ['candidate']
                if mode == 'new_corrupt_backup':
                    recorded = json.loads(receipt.read_text())
                    (Path(recorded['archive']) / 'BepInEx/patchers/APIShared.DependencyBootstrap.dll').write_bytes(b'foreign backup edit')
                sys.argv = ['update_apishared.py', 'rollback', '--game', str(game), '--receipt', str(receipt)]
                module.main()
    except (Exception, SystemExit) as failure:
        error = str(failure)
    finally:
        os.replace, shutil.move, shutil.copyfileobj = original_replace, original_move, original_copy
        Path.write_bytes, Path.open = original_write, original_open
        module.datetime.datetime = original_datetime
        sys.argv = old_argv
        for name, value in saved.items():
            setattr(lock, name, value)
    restored = matches(game, old)
    preserved = all(path.is_file() and path.read_bytes() == data for path, data in protected.items())
    candidate_present = matches(game, new)
    receipts = list(module.RECEIPTS.glob('*.json'))
    if mode == 'new_corrupt_backup' or (mode.startswith('legacy_') and mode != 'legacy_rollback'):
        good = error is not None and candidate_present and preserved and not state['held']
        if mode == 'new_corrupt_backup':
            good = good and len(receipts) == 1
        else:
            good = good and not receipts
    elif mode in ('roundtrip', 'legacy_rollback', 'combined_roundtrip'):
        receipt_count = 1 if mode == 'legacy_rollback' else 2
        good = error is None and restored and preserved and not state['held'] and len(receipts) == receipt_count
        if mode == 'combined_roundtrip':
            good = good and released == ['candidate', 'original']
    elif mode in ('combined_stale_preimage', 'combined_second_write'):
        expected_release = ['original'] if mode == 'combined_second_write' else []
        good = (error is not None and restored and preserved and not state['held'] and not receipts
                and released == expected_release and state['injected'] == (mode == 'combined_second_write'))
        if mode == 'combined_stale_preimage':
            good = good and 'CombatAudio preimage' in error
    elif mode == 'success':
        good = error is None and candidate_present and preserved and not state['held'] and len(receipts) == 1
    elif mode == 'foreign_target':
        good = error is not None and target.read_bytes() == b'foreign target edit' and state['held'] and preserved
    else:
        good = error is not None and restored and preserved and not state['held']
        if mode == 'foreign_receipt':
            good = good and foreign_receipt.read_bytes() == b'foreign receipt'
        else:
            good = good and not receipts
        if mode == 'foreign_temp':
            good = good and target.with_name(target.name + '.abi-new').read_bytes() == b'foreign temporary'
    observation = {'mode': mode, 'candidate': candidate, 'error': error, 'originalPackageRestored': restored,
                   'userDataPreserved': preserved, 'candidatePackagePresent': candidate_present,
                   'lockRetained': state['held'], 'liveReceipts': [str(p) for p in receipts], 'contractPassed': good}
    if audio_targets:
        observation['statesAtRelease'] = released
        observation['mixedWriteObservedUnderLease'] = state['injected']
    (root / 'OBSERVATION.json').write_text(json.dumps(observation, indent=2) + '\n', encoding='utf-8')
    if candidate:
        assert good, observation
    else:
        assert not good, ('baseline RED not reproduced', observation)
    return observation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--baseline-abi', type=Path, required=True)
    parser.add_argument('--candidate-abi', type=Path, required=True)
    parser.add_argument('--game-install-tools', type=Path, required=True)
    parser.add_argument('--fixture', type=Path, required=True)
    args = parser.parse_args()
    root = args.fixture.resolve()
    if root.exists() or 'steamapps' in str(root).casefold():
        raise SystemExit('Use a fresh owned fixture outside the real game')
    root.mkdir(parents=True)
    results = []
    shared_modes = ['final_abi', 'receipt_persist', 'journal', 'rename_then_throw', 'partial_write',
                    'game_after_lock', 'foreign_temp', 'foreign_receipt', 'unsupported_addition', 'unsupported_removal',
                    'changed_owned_member', 'dirty_updater', 'success']
    for candidate, source, abi in [(False, args.baseline, args.baseline_abi),
                                   (True, args.candidate, args.candidate_abi)]:
        reader = load(source, 'reader_' + str(candidate), abi, args.game_install_tools)
        results.extend(reader_races(reader, root / (('candidate-' if candidate else 'baseline-') + 'reader-races'), candidate))
        modes = shared_modes + (['adapter', 'foreign_target', 'roundtrip', 'legacy_rollback', 'new_corrupt_backup',
                                   'legacy_corrupt_backup', 'legacy_missing_proof', 'legacy_wrong_proof_hash',
                                   'legacy_incomplete_proof', 'legacy_missing_preimage', 'combined_roundtrip',
                                   'combined_stale_preimage', 'combined_second_write'] if candidate else [])
        for index, mode in enumerate(modes):
            module = load(source, 'updater_' + str(candidate) + '_' + str(index), abi, args.game_install_tools)
            results.append(case(module, root / (('candidate-' if candidate else 'baseline-') + mode), mode, candidate))
    report = {'schema': 'apishared-real-file-transaction-regression/1', 'passed': True, 'cases': results,
              'boundary': 'Production updater and shared transaction; real filesystem and byte/hash verification. Git, game census, lock service, ABI/native child and journal controlled. No installed-game or native behavior acceptance.'}
    (root / 'RESULT.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('PASS', len(results), 'actual old/new package transaction cases')


if __name__ == '__main__':
    main()
