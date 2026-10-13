"""Read-only current installation context; original art evidence is immutable.

Capture writes only a fresh private stack and metadata. It never installs,
starts/stops the game, refreshes the original capture, or copies troop art.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys

ORIGINAL_SHA = '43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064'
AUTHORIZATION_SHA = 'beba0b1b266bcca58dc364c3c241ce14a9ff69c5831c1dfd222e0b7d1b6fdad6'
RUNTIME_LOG_AUTHORIZATION_SHA = '87b693754dad54d0353ab1511d7f97af599d63aa22f4dc55bddd22477d328ba8'
RECEIPT_SHA = '9350a6e5198aebd5815230d2904827db5721fc1890cc7aad33c048bc05c11968'
SCHEMA = 'troop_dds_installation_stack_baseline/1'
EXECUTABLE = {'.dll', '.exe', '.so', '.dylib'}
DESIGN_HASHES = {'ASSET_CENSUS.json': 'ee9f1cc707c12f55c08db7394b7ddf4e6e72273c28990b6e50f5e966e8a27197',
                 'MANIFEST_REGISTRY_AUDIT.json': 'a7501cf3ed866d7fcd497a431fb8dd7ccae84727579a5e68a61e478caccb45a9',
                 'PROVIDER_BASELINES.json': '5e056926826e706e482156636aef1300c7172ce318155df89fbf1df21313a8d6'}
TARGET_HASHES = {
 'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll':'4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73',
 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll':'178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec',
 'BepInEx/plugins/ByzantineBorderRiderActions/ByzantineBorderRiderActions.dll':'ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559',
 'BepInEx/plugins/ByzantineIconBearerController/ByzantineIconBearerController.dll':'e3b90f33a454da2423bc1ad935c8319efdf3889c7ef6bfcd7ae684556b71a0c2',
 'BepInEx/plugins/ByzantineTeamHeraldry/ByzantineTeamHeraldry.dll':'cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f'}
RUNTIME_LOG_ADDITIONS = [
 {'target':'BepInEx/plugins/ByzantineIconBearerController/diagnostics/session-20261013T0006342850773Z.log',
  'beforeAbsent':True,'afterSHA256':'05e2661c6bc81bf5d29d6bf6b0b561570f8d003ea8fbb30656073585dd96a9b0','bytes':3343,'encoding':'utf-8'},
 {'target':'BepInEx/plugins/ByzantineIconBearerController/diagnostics/session-20261013T0143481241985Z.log',
  'beforeAbsent':True,'afterSHA256':'b04f62493072cabada559d7ade5a4bbea2609572d3f4befa3b49aa6e4d88c93a','bytes':656037,'encoding':'utf-8'}]


def require(value, message):
    if not value:
        raise RuntimeError(message)


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def no_reparse(path):
    current = Path(path)
    while True:
        try:
            info = current.lstat()
        except FileNotFoundError:
            pass
        else:
            require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                    'Symlink/reparse ancestry refused: ' + str(current))
        if current == current.parent:
            break
        current = current.parent


def canonical(value):
    raw = Path(value)
    require(raw.is_absolute() and '..' not in raw.parts, 'Explicit nonescaping absolute path required')
    no_reparse(raw)  # inspect raw ancestry before resolve can hide a junction
    return raw.resolve()


def relative(value):
    require(isinstance(value, str), 'Relative path must be a string')
    rel = PurePosixPath(value)
    require(value and rel.parts and '\\' not in value and ':' not in value
            and not rel.is_absolute() and '..' not in rel.parts and '.' not in rel.parts
            and rel.as_posix() == value, 'Invalid game-relative path: ' + str(value))
    return Path(value)


def within(root, value):
    path = Path(root) / relative(value)
    no_reparse(path)
    return path


def sha(path):
    no_reparse(path)
    require(Path(path).is_file(), 'Regular file required: ' + str(path))
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=pairs)


def write(path, value):
    no_reparse(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')


def fingerprint(path):
    no_reparse(path)
    first = path.stat()
    require(stat.S_ISREG(first.st_mode), 'Regular file required: ' + str(path))
    value = sha(path)
    last = path.stat()
    require((first.st_size, first.st_mtime_ns) == (last.st_size, last.st_mtime_ns), 'File churn: ' + str(path))
    return {'sha256': value, 'bytes': last.st_size, 'mtimeNs': last.st_mtime_ns}


def paths(root):
    no_reparse(root)
    require(root.is_dir(), 'Inventory root missing: ' + str(root))
    result = set()
    for directory, names, files in os.walk(root, followlinks=False):
        for name in names + files:
            no_reparse(Path(directory) / name)
        for name in files:
            path = Path(directory) / name
            require(path.is_file(), 'Nonregular inventory member')
            result.add(path.relative_to(root).as_posix())
    require(len({p.casefold() for p in result}) == len(result), 'Case-colliding inventory paths')
    return result


def protected_inventory(game, workers):
    members = sorted(prefix + '/' + relative for prefix in ('BepInEx/plugins', 'BepInEx/config')
                     for relative in paths(within(game, prefix)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = dict(zip(members, pool.map(lambda p: fingerprint(within(game, p)), members)))
    fresh = sorted(prefix + '/' + relative for prefix in ('BepInEx/plugins', 'BepInEx/config')
                   for relative in paths(within(game, prefix)))
    require(fresh == members, 'Protected inventory membership churned')
    return rows


def executable_paths(game):
    return {p for p in paths(game) if PurePosixPath(p).suffix.lower() in EXECUTABLE
            and not p.startswith('BepInEx/plugins_archive/')}


def dictionaries(value):
    require(isinstance(value, dict) and len({p.casefold() for p in value}) == len(value), 'Invalid/colliding inventory')
    for path, digest in value.items():
        relative(path)
        require(isinstance(digest, str) and re.fullmatch('[0-9a-f]{64}', digest), 'Invalid inventory hash')
    return value


def original_context(original):
    original = canonical(original)
    require(sha(original / 'index.json') == ORIGINAL_SHA, 'Original art baseline index changed')
    index = read(original / 'index.json')
    require(index['schema'] == 'troop_dds_baseline/1' and index['complete'] is True, 'Incomplete original baseline')
    tables = {}
    for name, field in (('protected-inventory.json', 'protectedInventorySHA256'),
                        ('executable-stack.json', 'executableStackSHA256'), ('art-inventory.json', 'artInventorySHA256')):
        require(sha(original / name) == index[field], 'Original inventory binding changed: ' + name)
        tables[name] = read(original / name)
    protected = dictionaries(tables['protected-inventory.json'])
    stack = dictionaries(tables['executable-stack.json'])
    records = {r['source']: r['sha256'] for r in index['records'] if r['copy'].startswith('stack/')}
    require(records == stack and len(stack) == index['executableFiles'], 'Original executable path/hash set changed')
    art = {p: r['sha256'] for p, r in tables['art-inventory.json'].items()}
    require(len(art) == index['artFiles'] and all(protected.get(p) == h for p, h in art.items()), 'Original art inventory changed')
    require(all(stack.get(p) == h and protected.get(p) == h for p, h in TARGET_HASHES.items()), 'Historical target DLL pin changed')
    return index, protected, stack, art


def reviewed_runtime_logs(value, expected):
    require(value['originalArtBaselineIndexSHA256'] == ORIGINAL_SHA, 'Unreviewed authorization original context')
    if expected == AUTHORIZATION_SHA:
        require(value['schema'] == 'troop_dds_reviewed_unowned_stack_delta/1'
                and not value.get('allowedRuntimeLogAdditions'), 'Historical authorization cannot grant runtime logs')
        return []
    require(expected == RUNTIME_LOG_AUTHORIZATION_SHA and value['schema'] == 'troop_dds_reviewed_unowned_stack_delta/2',
            'Unreviewed authorization hash/schema')
    raw = value['originalReviewedAuthorizationUTF8']
    require(value['originalReviewedAuthorizationSHA256'] == AUTHORIZATION_SHA
            and hashlib.sha256(raw.encode('utf-8')).hexdigest() == AUTHORIZATION_SHA, 'Original reviewed authorization bytes changed')
    base = json.loads(raw)
    require(base['schema'] == 'troop_dds_reviewed_unowned_stack_delta/1'
            and base['originalArtBaselineIndexSHA256'] == ORIGINAL_SHA
            and value['allowedChanges'] == base['allowedChanges'] and value['sourceReceipt'] == base['sourceReceipt'],
            'Original19 reviewed rows/source receipt changed')
    require(value['allowedRuntimeLogAdditions'] == RUNTIME_LOG_ADDITIONS, 'Only exact two reviewed runtime logs allowed')
    provider = value['runtimeLogGenerator']
    require(provider['providerTarget'] == 'BepInEx/plugins/ByzantineIconBearerController/ByzantineIconBearerController.dll'
            and provider['providerSHA256'] == TARGET_HASHES[provider['providerTarget']], 'Runtime log provider identity differs')
    return value['allowedRuntimeLogAdditions']


def authorization_context(repo, path, expected):
    require(expected in (AUTHORIZATION_SHA, RUNTIME_LOG_AUTHORIZATION_SHA) and sha(path) == expected, 'Unreviewed authorization hash')
    value = read(path)
    reviewed_runtime_logs(value, expected)
    receipt = value['sourceReceipt']
    require(receipt['sha256'] == RECEIPT_SHA, 'Source receipt pin changed')
    receipt_path = within(repo, receipt['path'])
    require(sha(receipt_path) == RECEIPT_SHA, 'Source receipt bytes changed')
    installed = read(receipt_path)
    require(installed['schema'] == 'byzantine_abi_migration_install/1', 'Unreviewed installation receipt')
    rows = value['allowedChanges']
    require(len(rows) == 19 and len({r['target'] for r in rows}) == 19, 'Reviewed19-path authorization changed')
    actual = {r['target']: r for r in installed['newFiles']}
    require(set(actual) == {r['target'] for r in rows}, 'Authorization/receipt path set differs')
    for row in rows:
        within(repo, row['target'])
        require(row['target'].startswith('BepInEx/plugins/LandscapeAnimals/'), 'Owned troop/provider drift refused')
        entry = actual[row['target']]
        require(row['version'] == entry['version'] == '0.2.2' and row['sourceCommit'] == entry['sourceCommit']
                and row['beforeSHA256'] == entry['inputSha256'].lower()
                and row['afterSHA256'] == entry['sha256'].lower(), 'Authorization/source receipt identity differs')
    return value, receipt_path


def owned_identity(repo, old_index, art):
    design = repo / 'runtime/troop-dds-20261012/design'
    for name, digest in DESIGN_HASHES.items():
        require(sha(design / name) == digest, 'Historical design pin changed: ' + name)
    census = read(design / 'ASSET_CENSUS.json')
    audit = read(design / 'MANIFEST_REGISTRY_AUDIT.json')
    png = {row['path']: row['sha256'] for row in census['assets']}
    metadata = {row['path']: row['sha256'] for key in ('manifests', 'hashInventories') for row in audit[key]}
    metadata.update({row['path']: row['sha256'] for row in audit['heraldryRegistries'] if not row['path'].endswith('/standing-frames.tsv')})
    require(len(png) == 983 and len(metadata) == 168 and all(art.get(p) == h for p, h in (png | metadata).items()), 'Original983/168 census/art binding differs')
    return {'schema': 'troop_dds_original_owned_identity/1', 'originalArtBaselineIndexSHA256': ORIGINAL_SHA,
            'originalArtInventorySHA256': old_index['artInventorySHA256'], 'designHashes': DESIGN_HASHES,
            'sourcePNGHashes': png, 'sourceMetadataHashes': metadata, 'targetDLLHashes': TARGET_HASHES,
            'originalArtFilesUnchanged': len(art), 'allOriginalOwnedInputsUnchanged': True}


def validate_delta(old_protected, old_stack, art, current_protected, current_stack, allowed, runtime_logs=()):
    dictionaries(current_protected); dictionaries(current_stack)
    require(not runtime_logs or list(runtime_logs) == RUNTIME_LOG_ADDITIONS, 'Unreviewed runtime log paths/identity')
    additions = {r['target']: r for r in runtime_logs}
    require(not set(additions) & set(old_protected)
            and set(current_protected) == set(old_protected) | set(additions), 'Protected path set differs')
    require(all(current_protected[p] == r['afterSHA256'] for p, r in additions.items()), 'Runtime log hash changed')
    require(set(current_stack) == set(old_stack), 'Executable/native path set differs')
    require(all(current_protected.get(p) == h for p, h in art.items()), 'Original troop art drift refused')
    require(all(current_stack.get(p) == h and current_protected.get(p) == h for p, h in TARGET_HASHES.items()), 'Target DLL drift refused')
    expected = {}
    for row in allowed:
        path = row['target']
        require(old_protected.get(path) == row['beforeSHA256'] and current_protected.get(path) == row['afterSHA256'], 'Reviewed before/current hash differs: ' + path)
        if row['beforeSHA256'] != row['afterSHA256']:
            expected[path] = {'target': path, 'beforeSHA256': row['beforeSHA256'], 'afterSHA256': row['afterSHA256']}
    delta = {p: {'target': p, 'beforeSHA256': h, 'afterSHA256': current_protected[p]}
             for p, h in old_protected.items() if h != current_protected[p]}
    require(delta == expected, 'Unlisted/omitted protected drift')
    changed_executables = {p for p, h in current_stack.items() if old_stack[p] != h}
    require(changed_executables == {p for p in expected if p in old_stack}, 'Unlisted executable/native drift')
    require(all(current_stack[p] == current_protected[p] for p in current_stack if p in current_protected), 'Protected/executable hash disagreement')
    result = {'allowedInstalledTargets': len(allowed), 'actualChangedFiles': len(delta),
            'unchangedAuthorizedTargets': len(allowed) - len(delta), 'changes': [delta[p] for p in sorted(delta)],
            'originalArtFilesUnchanged': len(art), 'targetDLLsUnchanged': len(TARGET_HASHES)}
    if runtime_logs:
        result.update({'runtimeLogAdditions': len(runtime_logs), 'runtimeLogFiles':
                       [{'target': r['target'], 'sha256': r['afterSHA256'], 'bytes': r['bytes']} for r in runtime_logs]})
    return result


def runtime_log_file(path, row):
    first = fingerprint(path)
    require(first['sha256'] == row['afterSHA256'] and first['bytes'] == row['bytes'], 'Exact runtime log hash/size differs')
    data = path.read_bytes()
    data.decode('utf-8', errors='strict')
    require(len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['afterSHA256']
            and fingerprint(path) == first, 'Runtime log bytes/stat churned')
    return first


def validate_runtime_log_evidence(root, value, runtime_logs):
    if not runtime_logs:
        require(not value.get('runtimeLogAdditions', 0), 'Unreviewed runtime log evidence')
        return
    require(value['runtimeLogAdditions'] == 2 and sha(root / 'runtime-log-evidence.json') == value['runtimeLogEvidenceSHA256'],
            'Runtime log evidence count/binding differs')
    evidence = read(root / 'runtime-log-evidence.json')
    require(evidence['schema'] == 'troop_dds_runtime_log_evidence/1' and len(evidence['records']) == 2,
            'Runtime log evidence schema/count differs')
    rows = {r['target']: r for r in evidence['records']}
    require(len(rows) == 2 and set(rows) == {r['target'] for r in runtime_logs}, 'Runtime log evidence paths differ')
    for approved in runtime_logs:
        row = rows[approved['target']]
        require(row['copy'] == 'runtime-log-evidence/' + approved['target']
                and row['sha256'] == approved['afterSHA256'] and row['bytes'] == approved['bytes']
                and row['sourceStatBefore'] == row['sourceStatAfter'] and row['sourceStatBefore']['bytes'] == approved['bytes']
                and row['stableDuringCopy'] is True and row['copyMatchesSource'] is True and row['strictUTF8'] is True,
                'Runtime log source/copy contract differs')
        runtime_log_file(within(root, row['copy']), approved)
    require(paths(root / 'runtime-log-evidence') == {r['target'] for r in runtime_logs}, 'Unlisted copied runtime log evidence')


def validate_context(original, current=None, expected=None):
    index, old_protected, old_stack, art = original_context(original)
    if current is None:
        require(expected is None, 'Current SHA supplied without installation stack baseline')
        root = canonical(original)
        selected = old_stack
        context = {'originalArtBaselineIndexSHA256': ORIGINAL_SHA, 'installationStackBaselineIndexSHA256': ORIGINAL_SHA,
                   'installationStackBaselineSchema': 'troop_dds_baseline/1', 'installationStackBaseline': str(root)}
    else:
        require(isinstance(expected, str) and re.fullmatch('[0-9a-f]{64}', expected), 'Explicit current index SHA required')
        root = canonical(current)
        require(sha(root / 'index.json') == expected, 'Installation stack index hash changed')
        value = read(root / 'index.json')
        state = read(root / 'capture-state.json')
        require(state['schema'] == 'troop_dds_stack_capture_state/1' and state['state'] == 'COMPLETE'
                and state['indexSHA256'] == expected, 'Partial/failed current stack capture')
        require(value['schema'] == SCHEMA and value['complete'] is True
                and value['originalArtBaselineIndexSHA256'] == ORIGINAL_SHA, 'Incomplete/wrong current context')
        require(value['sourceAndInventoriesStable'] is True and value['sourceBindingsBefore'] == value['sourceBindingsAfter'], 'Unstable current source bindings')
        require(value['game'] == index['game'] and value['artCopyFiles'] == 0, 'Installation stack/source game or no-art boundary differs')
        for name, field in (('protected-inventory.json', 'protectedInventorySHA256'), ('executable-stack.json', 'executableStackSHA256'),
                            ('drift.json', 'driftSHA256'), ('reviewed-unowned-stack-delta.json', 'reviewedAuthorizationSHA256'),
                            ('source-receipt.json', 'sourceReceiptSHA256'), ('journal.jsonl', 'journalSHA256'),
                            ('original-owned-identity.json', 'originalOwnedIdentitySHA256')):
            require(sha(root / name) == value[field], 'Current context bound artifact changed: ' + name)
        require(value['reviewedAuthorizationSHA256'] in (AUTHORIZATION_SHA, RUNTIME_LOG_AUTHORIZATION_SHA)
                and value['sourceReceiptSHA256'] == RECEIPT_SHA, 'Unreviewed current drift evidence')
        selected = dictionaries(read(root / 'executable-stack.json'))
        protected = dictionaries(read(root / 'protected-inventory.json'))
        identity = read(root / 'original-owned-identity.json')
        require(identity['schema'] == 'troop_dds_original_owned_identity/1' and identity['originalArtBaselineIndexSHA256'] == ORIGINAL_SHA
                and identity['originalArtInventorySHA256'] == index['artInventorySHA256'] and identity['designHashes'] == DESIGN_HASHES
                and identity['targetDLLHashes'] == TARGET_HASHES and len(identity['sourcePNGHashes']) == 983
                and len(identity['sourceMetadataHashes']) == 168 and identity['allOriginalOwnedInputsUnchanged'] is True
                and all(art.get(p) == h == protected.get(p) for p, h in (identity['sourcePNGHashes'] | identity['sourceMetadataHashes']).items()), 'Original-owned identity attestation differs')
        authorization = read(root / 'reviewed-unowned-stack-delta.json')
        runtime_logs = reviewed_runtime_logs(authorization, value['reviewedAuthorizationSHA256'])
        validate_runtime_log_evidence(root, value, runtime_logs)
        drift = validate_delta(old_protected, old_stack, art, protected, selected, authorization['allowedChanges'], runtime_logs)
        require(read(root / 'drift.json') == drift and len(selected) == value['executableFiles']
                and len(protected) == value['protectedFiles'], 'Current drift/count mismatch')
        records = value['records']
        require(len(records) == len(selected) and {r['source']: r['sha256'] for r in records} == selected,
                'Incomplete/colliding current executable records')
        for row in records:
            require(row['copy'] == 'stack/' + row['source'] and row['stableDuringCopy'] is True
                    and row['copyMatchesSource'] is True and row['sourceSha256Before'] == row['sha256'] == row['sourceSha256After']
                    and row['sourceStatBefore'] == row['sourceStatAfter'], 'Unstable/current copy contract differs')
        context = {'originalArtBaselineIndexSHA256': ORIGINAL_SHA, 'installationStackBaselineIndexSHA256': expected,
                   'installationStackBaselineSchema': SCHEMA, 'installationStackBaseline': str(root)}
    require(paths(root / 'stack') == set(selected), 'Copied native stack path set differs')
    for path, digest in selected.items():
        require(sha(within(root / 'stack', path)) == digest, 'Captured native dependency changed: ' + path)
    require(sha(root / 'index.json') == (ORIGINAL_SHA if current is None else expected), 'Selected stack index churned')
    return root / 'stack', selected, context


def stable_copy(source, target, expected):
    first = fingerprint(source)
    require(first['sha256'] == expected and not target.exists(), 'Copy source pin or fresh output differs')
    no_reparse(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as src, target.open('xb') as dst:
        shutil.copyfileobj(src, dst, 1024 * 1024)
    last = fingerprint(source)
    require(first == last and sha(target) == expected, 'Source/copy churned')
    return first


def capture(args):
    require(1 <= args.workers <= 4, 'Worker bound is1..4')
    repo, game, original, out, authorization = (canonical(v) for v in (args.repo, args.game, args.original_art_baseline, args.out, args.authorization))
    require(not out.exists() and all(not out.is_relative_to(p) and not p.is_relative_to(out)
            for p in (game, original, Path(__file__).resolve().parent)), 'Fresh nonoverlapping private output required')
    require(not authorization.is_relative_to(out), 'Authorization/output overlap')
    old_index, old_protected, old_stack, art = original_context(original)
    require(str(game) == old_index['game'], 'Current game path differs from historical baseline')
    auth, receipt = authorization_context(repo, authorization, args.authorization_sha)
    runtime_logs = reviewed_runtime_logs(auth, args.authorization_sha)
    identity = owned_identity(repo, old_index, art)
    journal = within(game, 'BepInEx/byzantine-install-journal.jsonl')
    provenance = {str(p): fingerprint(p) for p in (authorization, receipt, journal, Path(__file__).resolve(), original / 'index.json')}
    for row in runtime_logs:
        log = within(game, row['target'])
        provenance[str(log)] = runtime_log_file(log, row)
    provenance.update({str(repo / 'runtime/troop-dds-20261012/design' / name): fingerprint(repo / 'runtime/troop-dds-20261012/design' / name) for name in DESIGN_HASHES})
    guard_source = within(repo, 'tools/abi/install_abi_migration.py')
    provenance[str(guard_source)] = fingerprint(guard_source)
    lock = within(game, 'BepInEx/byzantine-install.lock')
    require(not lock.exists(), 'Active installer lock')
    sys.path.insert(0, str(repo / 'tools/abi'))
    import install_abi_migration as guard
    guard.no_other_installer()
    out.mkdir(parents=True, exist_ok=False)
    began = now()
    write(out / 'capture-state.json', {'schema': 'troop_dds_stack_capture_state/1', 'state': 'INCOMPLETE', 'beganAtUTC': began, 'gameWrites': False})
    try:
        print('Fingerprinting current protected inventory; no art copy', flush=True)
        protected_before = protected_inventory(game, args.workers)
        current_protected = {p: r['sha256'] for p, r in protected_before.items()}
        members = executable_paths(game)
        require(members == set(old_stack), 'Complete native executable path set changed')
        native_before = {p: fingerprint(within(game, p)) for p in sorted(members)}
        current_stack = {p: r['sha256'] for p, r in native_before.items()}
        drift = validate_delta(old_protected, old_stack, art, current_protected, current_stack, auth['allowedChanges'], runtime_logs)
        for row in runtime_logs:
            require(runtime_log_file(within(game, row['target']), row) == protected_before[row['target']], 'Runtime log initial fingerprint changed')
        required = sum(r['bytes'] for r in native_before.values())
        # The two new evidence files are not native/art copies, but still require
        # physical output capacity. Keep the production1GiB reserve unchanged.
        capture_bytes = required + sum(r['bytes'] for r in runtime_logs) + 16 * 1024 * 1024
        require(shutil.disk_usage(out).free >= capture_bytes + 1024 * 1024 * 1024, 'Insufficient stack-capture disk reserve')
        records = []
        def copy(path):
            info = stable_copy(within(game, path), within(out, 'stack/' + path), current_stack[path])
            require(info == native_before[path], 'Native source changed before copy')
            before_stat = {'bytes': info['bytes'], 'mtimeNs': info['mtimeNs']}
            return {'source': path, 'copy': 'stack/' + path, 'sha256': info['sha256'], 'bytes': info['bytes'],
                'sourceSha256Before': info['sha256'], 'sourceSha256After': info['sha256'],
                'sourceStatBefore': before_stat, 'sourceStatAfter': before_stat, 'stableDuringCopy': True, 'copyMatchesSource': True}
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for number, row in enumerate(pool.map(copy, sorted(members)), 1):
                records.append(row)
                if number % 50 == 0:
                    print('Copied native dependencies ' + str(number) + '/' + str(len(members)), flush=True)
        for source, name in ((authorization, 'reviewed-unowned-stack-delta.json'), (receipt, 'source-receipt.json'), (journal, 'journal.jsonl')):
            stable_copy(source, out / name, provenance[str(source)]['sha256'])
        log_records = []
        for row in runtime_logs:
            info = stable_copy(within(game, row['target']), within(out, 'runtime-log-evidence/' + row['target']), row['afterSHA256'])
            require(info == protected_before[row['target']], 'Runtime log source changed before copy')
            runtime_log_file(within(out, 'runtime-log-evidence/' + row['target']), row)
            source_stat = {'bytes': info['bytes'], 'mtimeNs': info['mtimeNs']}
            log_records.append({'target': row['target'], 'copy': 'runtime-log-evidence/' + row['target'],
                                'sha256': info['sha256'], 'bytes': info['bytes'], 'sourceStatBefore': source_stat,
                                'sourceStatAfter': source_stat, 'stableDuringCopy': True, 'copyMatchesSource': True, 'strictUTF8': True})
        if runtime_logs:
            write(out / 'runtime-log-evidence.json', {'schema': 'troop_dds_runtime_log_evidence/1', 'records': log_records})
        write(out / 'protected-inventory.json', current_protected)
        write(out / 'executable-stack.json', current_stack)
        write(out / 'drift.json', drift)
        write(out / 'original-owned-identity.json', identity)
        print('Rechecking protected membership/hash/stat and every native source/copy', flush=True)
        require(protected_inventory(game, args.workers) == protected_before, 'Protected files churned during capture')
        require(executable_paths(game) == members, 'Native path membership churned')
        require(all(fingerprint(within(game, p)) == r for p, r in native_before.items()), 'Native source hash/stat churned')
        require(all(fingerprint(Path(p)) == r for p, r in provenance.items()), 'Authorization/source/journal churned')
        require(not lock.exists(), 'Installer began during capture')
        guard.no_other_installer()
        value = {'schema': SCHEMA, 'complete': True, 'beganAtUTC': began, 'completedAtUTC': now(),
            'game': str(game), 'originalArtBaseline': str(original), 'originalArtBaselineIndexSHA256': ORIGINAL_SHA,
            'records': records, 'executableFiles': len(records), 'protectedFiles': len(current_protected),
            'copyBytes': required, 'runtimeLogCopyBytes': sum(r['bytes'] for r in runtime_logs),
            'metadataAllowanceBytes': 16 * 1024 * 1024, 'requiredDiskBytesIncludingReserve': capture_bytes + 1024 * 1024 * 1024,
            'artCopyFiles': 0, 'protectedInventorySHA256': sha(out / 'protected-inventory.json'),
            'executableStackSHA256': sha(out / 'executable-stack.json'), 'driftSHA256': sha(out / 'drift.json'),
            'originalOwnedIdentitySHA256': sha(out / 'original-owned-identity.json'),
            'reviewedAuthorizationSHA256': args.authorization_sha, 'sourceReceiptSHA256': RECEIPT_SHA,
            'journalSHA256': sha(out / 'journal.jsonl'), 'collectorSourceSHA256': provenance[str(Path(__file__).resolve())]['sha256'],
            'sourceBindingsBefore': provenance, 'sourceBindingsAfter': provenance,
            'sourceAndInventoriesStable': True, 'gameStartedOrControlled': False, 'gameWrites': False}
        if runtime_logs:
            value.update({'runtimeLogAdditions': 2, 'runtimeLogEvidenceSHA256': sha(out / 'runtime-log-evidence.json')})
        write(out / 'index.json', value)
        digest = sha(out / 'index.json')
        write(out / 'capture-state.json', {'schema': 'troop_dds_stack_capture_state/1', 'state': 'COMPLETE', 'indexSHA256': digest, 'gameWrites': False})
        validate_context(original, out, digest)
        print(json.dumps({'state': 'COMPLETE', 'indexSHA256': digest, 'executableFiles': len(records), 'copyBytes': required, 'drift': drift['actualChangedFiles']}), flush=True)
    except BaseException as error:
        write(out / 'capture-state.json', {'schema': 'troop_dds_stack_capture_state/1', 'state': 'FAILED; preserve evidence', 'error': str(error), 'beganAtUTC': began, 'gameWrites': False})
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    parser.add_argument('--game', required=True)
    parser.add_argument('--original-art-baseline', required=True)
    parser.add_argument('--authorization', required=True)
    parser.add_argument('--authorization-sha', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--workers', type=int, default=2)
    capture(parser.parse_args())
