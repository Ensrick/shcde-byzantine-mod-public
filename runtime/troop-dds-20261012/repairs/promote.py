"""Promote only reviewed DDS follow-up DLLs; never writes art or launches a game.

Adapts the bounded startup-hash outer transaction to the five installed SourceO
providers. The supported shared installer produces its own real upgrade receipt.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys

REL = 'runtime/troop-dds-20261012'
SESSION = 'Sol DDS follow-up DLL repair 20261018'
SE = 'BepInEx/plugins/000shcdese/SHCDESE.dll'
SE_SHA = '577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175'
BASELINES = {
    'ByzantinePreview': ('6c1ef07483223ef3ab55f36b21edce826f89ba77bd732ee3890cf2ffbd0962da', '0.1.13', '0.1.14'),
    'ByzantineUnits': ('b7015cd7476f0022fdfaed2bcdcac44fdca03caf1cdb7d3842413ceac140ee69', '0.1.72', '0.1.73'),
    'ByzantineBorderRiderActions': ('75aeccb5c996e29ebff5f341ea0f35d2a426de34f3ed6dcf580417026edbfdc1', '0.1.2', '0.1.3'),
    'ByzantineIconBearerController': ('d61ce688d010ec5f8a9cddd4538b45941e6d7ecb59d13c36f8a455c6551e1c5b', '0.1.9', '0.1.10'),
    # Heraldry has no BepInPlugin; these are file versions, not assembly versions.
    'ByzantineTeamHeraldry': ('10a6ea07b64cb28423a2073f50bd1ef31c5906fe7578d91df2a0fd1cca3a6a8f', '0.1.1.0', '0.1.2.0'),
}
TARGETS = {'BepInEx/plugins/' + name + '/' + name + '.dll': value
           for name, value in BASELINES.items()}
EXTRA = ('tools/abi/AbiCheck/AbiCheck.csproj', 'tools/abi/AbiCheck/Program.cs',
         'tools/abi/install_abi_migration.py', 'tools/game_install/install_lock.py',
         'tools/abi/AbiMigrateVerify/AbiMigrateVerify.csproj', 'tools/abi/AbiMigrateVerify/Program.cs',
         'tools/abi/rollback_abi_migration.py', 'tools/dependencies/check_script_extender.ps1')
MANDATORY = tuple(REL + '/' + name for name in (
    'repairs/promote.py', 'repairs/tests/promotion_checks.py', 'repairs/README.md',
    'transform/Program.cs', 'transform/Metadata.cs', 'transform/HelperMerge.cs',
    'transform/Tool.csproj', 'transform/Templates.csproj',
    'loader/DdsHeader.cs', 'loader/DdsTexture.cs', 'loader/ArtEvidence.cs',
    'loader/ArtTimeCapability.cs', 'loader/Helpers.csproj')) + (
    'runtime/startup-hash-20261012/FastHash.cs',)
EXECUTABLE = {'.dll', '.exe', '.so', '.dylib'}


def require(value, message):
    if not value:
        raise RuntimeError(message)


def read(path):
    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=pairs)


def regular(path):
    path = Path(path)
    require(not path.is_symlink() and path.is_file(), 'Regular file required: ' + str(path))
    require(not getattr(path.stat(), 'st_file_attributes', 0) & 0x400,
            'Reparse file refused: ' + str(path))
    return path


def sha(path):
    with regular(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def relative(value):
    require(isinstance(value, str), 'Relative path required')
    path = PurePosixPath(value)
    require(value and not path.is_absolute() and ':' not in value and '\\' not in value
            and '..' not in path.parts and path.as_posix() == value, 'Invalid relative path: ' + value)
    return value


def within(root, value):
    name = relative(value)
    result = root.resolve()
    for part in PurePosixPath(name).parts:
        result = result / part
        require(not result.is_symlink() and (not result.exists() or not
                getattr(result.stat(), 'st_file_attributes', 0) & 0x400),
                'Reparse path refused: ' + str(result))
    require(result.is_relative_to(root.resolve()), 'Path escapes its root')
    return result


def reference(stage, value):
    path = Path(value)
    return (path if path.is_absolute() else stage / path).resolve()


def outside_game(game, path):
    require(not Path(path).resolve().is_relative_to(game.resolve()),
            'Output/staging must be outside the live game')


def source_binding(repo, ref, name, frozen):
    relative(name)
    blob = subprocess.check_output(['git', '-C', str(repo), 'show', ref + ':' + name])
    exported = regular(within(frozen, name)).read_bytes()
    require(blob == exported or (b'\0' not in blob and b'\0' not in exported
            and blob.replace(b'\r\n', b'\n') == exported.replace(b'\r\n', b'\n')),
            'Committed source differs from export: ' + name)
    return {'blobSHA256': hashlib.sha256(blob).hexdigest(),
            'exportSHA256': hashlib.sha256(exported).hexdigest()}


def check_source_bindings(repo, plan, frozen):
    sources = plan['buildSourceHashes']
    require(isinstance(sources, dict) and sources, 'Exact build source hashes required')
    expected = set(MANDATORY) | set(EXTRA) | set(sources)
    require(set(plan['sourceBindings']) == expected, 'Frozen source input inventory differs')
    for path in sorted(expected):
        binding = source_binding(repo, plan['sourceCommit'], path, frozen)
        require(binding == plan['sourceBindings'][path], 'Frozen committed source differs: ' + path)
        if path in sources:
            require(binding['exportSHA256'] == sources[path], 'Actual build source hash differs: ' + path)
    # The supported installer infers its repository. Bind its actual shared tools
    # before importing them, rather than executing an unreviewed working copy.
    for path in EXTRA:
        require(regular(within(repo, path)).read_bytes().replace(b'\r\n', b'\n') ==
                regular(within(frozen, path)).read_bytes().replace(b'\r\n', b'\n'),
                'Current shared tool differs from reviewed export: ' + path)


def check_evidence(stage, plan):
    rows = plan['buildEvidence']
    require(isinstance(rows, list) and rows, 'Exact candidate build/test evidence required')
    require(len({r['path'] for r in rows}) == len(rows), 'Duplicate build evidence')
    for row in rows:
        require(sha(reference(stage, row['path'])) == row['sha256'], 'Candidate evidence changed')


def check_bundle(stage, plan):
    rows = plan['files']
    require(isinstance(rows, list) and 1 <= len(rows) <= len(TARGETS), 'One to five owned DLL repairs required')
    owned = {r['target'] for r in rows}
    require(len(owned) == len(rows) and owned <= set(TARGETS), 'Unexpected or duplicate repair target')
    require(set(plan['baselineVersions']) == owned, 'Exact baseline versions required')
    bundle = stage / 'bundle'
    require({p.name for p in bundle.iterdir()} == {r['source'] for r in rows} | {'new-files.json'},
            'Unexpected bundle entry')
    for entry in bundle.iterdir():
        regular(entry)
    require(read(bundle / 'new-files.json') == rows, 'Install manifest differs from reviewed plan')
    for row in rows:
        before, version, after = TARGETS[row['target']]
        require(row['source'] == Path(row['target']).name and row['replaces'].lower() == before
                and row['version'] == after and plan['baselineVersions'][row['target']] == version
                and row['sourceCommit'] == plan['sourceCommit']
                and row['sha256'] != before and re.fullmatch('[0-9a-f]{64}', row['sha256'])
                and sha(bundle / row['source']) == row['sha256'], 'Provider source, version or hash differs')
    return rows


def check_review(text, commit, plan_sha, rows):
    markers = {'Result': '**PASS**', 'Source commit': '`' + commit + '`',
               'Plan SHA-256': '`' + plan_sha + '`'}
    markers.update({Path(row['target']).stem + ' SHA-256': '`' + row['sha256'] + '`' for row in rows})
    for label, expected in markers.items():
        values = re.findall(r'^\s*' + re.escape(label) + r':\s*(.*?)\s*$', text, re.M | re.I)
        require(len(values) == 1 and values[0].lower() == expected.lower(),
                'Independent review must bind exact ' + label)


def executable_paths(game):
    return {p.relative_to(game).as_posix() for p in game.rglob('*')
            if p.is_file() and p.suffix.lower() in EXECUTABLE
            and not p.relative_to(game).as_posix().startswith('BepInEx/plugins_archive/')}


def check_stack(game, stage, plan, target_hashes):
    expected = plan['buildStack']
    require(isinstance(expected, dict) and set(TARGETS) <= set(expected)
            and expected.get(SE) == SE_SHA and set(target_hashes) == set(TARGETS),
            'Incomplete reviewed executable stack')
    require(all(expected[target] == value[0] for target, value in TARGETS.items()),
            'Reviewed stack does not bind the SourceO provider baselines')
    require(len({p.casefold() for p in expected}) == len(expected), 'Colliding executable inventory')
    require(executable_paths(game) == set(expected), 'Reviewed executable inventory changed')
    root = reference(stage, plan['stackRoot'])
    overrides = plan.get('stackSourceOverrides', {})
    require(set(overrides) <= set(TARGETS), 'Only SourceO provider capture overrides permitted')
    for name, fingerprint in expected.items():
        require(re.fullmatch('[0-9a-f]{64}', fingerprint), 'Invalid executable hash')
        captured = reference(stage, overrides[name]) if name in overrides else within(root, name)
        outside_game(game, captured)
        require(sha(captured) == fingerprint and sha(within(game, name)) == target_hashes.get(name, fingerprint),
                'Reviewed executable stack changed: ' + name)


def check_receipt(rec, game, rows, protected_count):
    require(rec['schema'] == 'byzantine_abi_migration_install/1'
            and Path(rec['game']).resolve() == game and rec['items'] == []
            and len(rec['newFiles']) == len(rows), 'Unexpected actual install receipt')
    actual = {r['target']: r for r in rec['newFiles']}
    require(set(actual) == {r['target'] for r in rows}, 'Receipt target set differs')
    backup = within(game, rec['backup'])
    require(backup.is_relative_to((game / 'BepInEx/plugins_archive').resolve()), 'Receipt backup escapes archive')
    for row in rows:
        result = actual[row['target']]
        require(all(result[key] == row[key] for key in ('sourceCommit', 'version'))
                and result['sha256'].lower() == row['sha256']
                and result['inputSha256'].lower() == row['replaces'].lower()
                and sha(within(backup, row['target'])) == row['replaces'].lower(), 'Receipt identity or backup differs')
    require(rec['seSha256'].lower() == SE_SHA and rec['gameStarted'] is False
            and rec['otherFilesPreserved'] == protected_count and rec['abicheckAfterExit'] == 0,
            'Receipt protected inventory, SE or final ABI failed')


def check_install_temporaries(game, rows):
    # The shared installer uses copy2 before os.replace, so even a successful
    # DLL rollback cannot recover foreign bytes already at its temporary path.
    # Preflight the whole selected set before allowing either installer call.
    for row in rows:
        target = within(game, row['target'])
        temp = target.with_name(target.name + '.abi-new')
        require(not os.path.lexists(temp), 'Existing installer temporary path; no overwrite: ' + str(temp))


def restore_providers(game, rows, backups, protected, guard, abi, verify_stack):
    """Preflight every owned target before any recovery write; preserve foreigners."""
    guard.game_closed()
    guard.no_other_installer()
    hazards = {}
    owned = {row['target'] for row in rows}
    for row in rows:
        target = row['target']
        baseline = row['replaces'].lower()
        require(sha(backups[target]) == baseline, 'Independent rollback backup differs')
        require(sha(within(game, target)) in (baseline, row['sha256']),
                'Unexpected current provider; no recovery overwrite')
        temp = within(game, target).with_name(row['source'] + '.owner-rollback')
        retained = backups[target].with_name('failed-' + row['source'])
        require(not os.path.lexists(temp), 'Unexpected rollback temporary file')
        require(not os.path.lexists(retained) or sha(retained) == row['sha256'],
                'Unexpected retained-candidate output')
        hazards[target] = (temp, retained)
    restored = []
    for row in rows:
        target, baseline, candidate = row['target'], row['replaces'].lower(), row['sha256']
        if sha(within(game, target)) == baseline:
            continue
        require(sha(within(game, target)) == candidate, 'Provider changed during restoration')
        temp, retained = hazards[target]
        if not os.path.lexists(retained):
            with within(game, target).open('rb') as source, retained.open('xb') as output:
                shutil.copyfileobj(source, output)
        require(sha(retained) == candidate and sha(backups[target]) == baseline,
                'Recovery source changed')
        require(not os.path.lexists(temp), 'Unexpected rollback temporary file')
        with backups[target].open('rb') as source, temp.open('xb') as output:
            shutil.copyfileobj(source, output)
        require(sha(temp) == baseline, 'Rollback temporary hash differs')
        guard.game_closed()
        guard.no_other_installer()
        require(sha(within(game, target)) == candidate, 'Provider changed before atomic restoration')
        os.replace(temp, within(game, target))
        require(sha(within(game, target)) == baseline, 'Restored provider hash differs')
        restored.append(target)
    result = abi('root-abi-restored')
    verify_stack()
    require(guard.inventory(game, owned) == protected, 'Protected files differ; no broad recovery attempted')
    return {'restored': restored, 'abi': result}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    parser.add_argument('--plan', required=True)
    parser.add_argument('--game', required=True)
    parser.add_argument('--review', required=True)
    args = parser.parse_args()
    repo, game = Path(args.repo).resolve(), Path(args.game).resolve()
    planfile, review = Path(args.plan).resolve(), Path(args.review).resolve()
    stage, plan = planfile.parent, read(planfile)
    outside_game(game, stage)
    outside_game(game, review)
    require(plan.get('schema') == 'troop_dds_dll_repair_plan/1' and plan.get('promotable') is True
            and re.fullmatch('[0-9a-f]{40}', plan.get('sourceCommit', '')),
            'A reviewed committed DLL repair plan is required')
    dirty = subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--',
        'tools/abi', 'tools/game_install', 'tools/dependencies'], text=True, encoding='utf-8').strip()
    require(not dirty, 'Uncommitted shared deployment tools; preserve other work\n' + dirty)
    frozen = reference(stage, plan['frozenSourceRoot'])
    outside_game(game, frozen)
    rows = check_bundle(stage, plan)
    check_evidence(stage, plan)
    check_source_bindings(repo, plan, frozen)
    require(sha(__file__) == sha(within(frozen, REL + '/repairs/promote.py')),
            'Execute the committed exported promotion guard')
    review_sha, plan_sha = sha(review), sha(planfile)
    check_review(review.read_text(encoding='utf-8'), plan['sourceCommit'], plan_sha, rows)
    sys.path[:0] = [str(repo / 'tools/game_install'), str(repo / 'tools/abi')]
    import install_lock as lock
    import install_abi_migration as guard
    guard.game_closed()
    guard.no_other_installer()
    token = lock.acquire(str(game), SESSION, 'Reviewed SourceO DLL repair; art and nonowned files protected')
    require(token, 'Shared install lock is held; no writes')
    env = dict(os.environ, BYZANTINE_INSTALL_LOCK_TOKEN=token.removeprefix('nested:'), PYTHONUTF8='1',
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true')
    started, backups, protected = False, {}, None
    baseline_hashes = {target: value[0] for target, value in TARGETS.items()}
    candidate_hashes = dict(baseline_hashes, **{r['target']: r['sha256'] for r in rows})
    owned = {r['target'] for r in rows}

    def run(command, name):
        # SDK notification descendants can inherit PIPE handles beyond the
        # build's lifetime. Write directly to the owned evidence file, and bound
        # the direct child's lifetime; do not wait for inherited pipe EOF.
        log = stage / (name + '.log')
        with log.open('xb') as output:
            result = subprocess.run([str(x) for x in command], stdout=output,
                                    stderr=subprocess.STDOUT, env=env, timeout=600)
        require(log.stat().st_size <= 16 * 1024 * 1024, name + ' exceeded bounded log size')
        text = log.read_text(encoding='utf-8', errors='replace')
        require(result.returncode == 0, name + ' failed; see preserved stage log')
        return subprocess.CompletedProcess(result.args, result.returncode, text, '')

    def abi(name, candidates=False):
        command = ['dotnet', repo / 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll',
                   '--game', game, '--native', '--quiet', '--json', stage / (name + '.json')]
        if candidates:
            command += [part for row in rows for part in ('--plugin', stage / 'bundle' / row['source'])]
            command += [part for row in rows for part in ('--env', stage / 'bundle' / row['source'])]
        result = run(command, name)
        report = read(stage / (name + '.json'))
        require((report.get('NativeSha256') or '').lower() == plan['buildStack'].get(
            'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll'),
            'Native ABI check missing or on wrong binary')
        passed = next((line for line in result.stdout.splitlines() if line.startswith('PASS:')), None)
        require(passed, 'Missing ABI PASS')
        return passed

    try:
        guard.game_closed()
        guard.no_other_installer()
        check_stack(game, stage, plan, baseline_hashes)
        currency = stage / 'root-se-currency.json'
        require(not currency.exists(), 'Use a fresh promotion stage; currency evidence already exists')
        run(['pwsh', '-NoProfile', '-NonInteractive', '-File', repo / EXTRA[-1],
             '-GamePath', game, '-OutputPath', currency], 'root-se-currency')
        current = read(currency)
        require(current.get('state') == 'CURRENT' and current.get('passed') is True
                and current.get('installedSha256', '').lower() == SE_SHA,
                'Fresh official Script Extender currency gate failed')
        run(['dotnet', 'build', repo / 'tools/abi/AbiCheck/AbiCheck.csproj', '-c', 'Release',
             '-nologo', '-v', 'q', '-p:TreatWarningsAsErrors=true'], 'root-build-abicheck')
        abi('root-abi-before')
        abi('root-abi-candidates', True)
        protected = guard.inventory(game, owned)
        rollback_dir = stage / 'root-rollback'
        rollback_dir.mkdir(exist_ok=False)
        for row in rows:
            backup = rollback_dir / ('before-' + row['source'])
            shutil.copy2(within(game, row['target']), backup)
            require(sha(backup) == row['replaces'].lower(), 'Independent rollback backup differs')
            backups[row['target']] = backup
        receipts_dir = stage / 'install-receipts'
        require(not receipts_dir.exists(), 'Use a fresh promotion stage; receipt path already exists')
        command = [sys.executable, repo / 'tools/abi/install_abi_migration.py', '--game', game,
                   '--bundle', stage / 'bundle', '--receipt-dir', receipts_dir]
        for dry, name in ((True, 'root-dry-run'), (False, 'root-promotion')):
            guard.game_closed()
            guard.no_other_installer()
            require(sha(review) == review_sha and sha(planfile) == plan_sha, 'Review or plan changed')
            check_bundle(stage, plan)
            check_evidence(stage, plan)
            check_source_bindings(repo, plan, frozen)
            check_stack(game, stage, plan, baseline_hashes)
            require(guard.inventory(game, owned) == protected, 'Protected install changed')
            check_install_temporaries(game, rows)
            if not dry:
                started = True
            run(command + (['--dry-run'] if dry else []), name)
            check_stack(game, stage, plan, baseline_hashes if dry else candidate_hashes)
        receipts = list(receipts_dir.glob('*.json'))
        require(len(receipts) == 1, 'Ambiguous actual install receipt')
        check_receipt(read(receipts[0]), game, rows, len(protected))
        run([sys.executable, repo / 'tools/abi/rollback_abi_migration.py', '--receipt', receipts[0],
             '--dry-run'], 'root-rollback-dry-run')
        result = abi('root-abi-after')
        check_source_bindings(repo, plan, frozen)
        check_evidence(stage, plan)
        check_stack(game, stage, plan, candidate_hashes)
        require(guard.inventory(game, owned) == protected, 'Protected files differ after verification')
        note = {'schema': 'troop_dds_dll_repair_promotion/1', 'state': 'INSTALLED',
                'sourceCommit': plan['sourceCommit'], 'files': rows, 'receipt': str(receipts[0]),
                'otherFilesPreserved': len(protected), 'abi': result, 'rollbackDryRun': 'PASS',
                'planSHA256': plan_sha, 'reviewSHA256': review_sha, 'gameStarted': False,
                'liveAcceptance': 'PENDING; these are installation and offline ABI checks only'}
        path = stage / 'root-promotion.json'
        path.write_text(json.dumps(note, indent=2) + '\n', encoding='utf-8')
        lock.journal(str(game), {'session': SESSION, 'action': 'verified', 'receipt': str(path),
            'summary': 'Reviewed DDS DLL repairs installed; whole native ABI and rollback dry run PASS. Live QA pending.',
            'abicheck': result})
        print(json.dumps(note), flush=True)
    except BaseException as error:
        if started:
            note = {'schema': 'troop_dds_dll_repair_outer_failure/1', 'error': str(error),
                    'files': rows, 'sourceCommit': plan['sourceCommit'], 'reviewSHA256': review_sha}
            try:
                note.update(state='FAILED; prior providers verified', **restore_providers(
                    game, rows, backups, protected, guard, abi,
                    lambda: check_stack(game, stage, plan, baseline_hashes)))
            except BaseException as recovery_error:
                note.update(state='FAILED; recovery incomplete', recoveryError=str(recovery_error))
            path = stage / 'root-promotion-failure.json'
            path.write_text(json.dumps(note, indent=2) + '\n', encoding='utf-8')
            lock.journal(str(game), {'session': SESSION, 'action': 'failure',
                'summary': note['state'], 'receipt': str(path), 'abicheck': note.get('abi')})
            if 'recoveryError' in note:
                raise RuntimeError(str(error) + '\nProvider recovery: ' + note['recoveryError']) from error
        raise
    finally:
        require(lock.release(str(game), token), 'Could not release owned install lock')


if __name__ == '__main__':
    main()
