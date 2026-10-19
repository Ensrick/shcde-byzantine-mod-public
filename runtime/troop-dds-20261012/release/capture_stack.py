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
GENERATED_AUTHORIZATION_SHA = '1136937b9e04592272b931dce16fe30d33601958771e9b712c261202bb4fd7bd'
LATE_AUTHORIZATION_SHA = 'acbb9f1a3b03424eec07eb46342a74e56cd1ad7e0ed0aaac00181a45641ba7df'
PRESERVATION_AUTHORIZATION_SHA = '5cf6b52a49f078838b4ddc568c63a3d0d6fda93a927c9d103ecac328bef5225e'
OFFICIAL_UPDATE_SHA = 'a577d18dfc4eef470c12ce778d3d8012f654b03b289b3e3d4e00f519b10e835b'
LATE_RECEIPTS = ((
 'runtime/abi/receipts/20261013-155247.json', '2acf0eec08a47f54ddeeac0f96e2bf662863136205e93b840ab2300733ff5ad5',
 '0.2.3', 'abfb7d063e1fec54e92667874089870f6b0d8337', 'BepInEx/plugins/LandscapeAnimals/', 17), (
 'runtime/abi/receipts/20261013-160902.json', '7e1c37c2dbfb74955ff49402803ca3130583a57d3c384e6aab509da19b644fc1',
 '0.1.2', '451e729425e8e3a2891da1d3592c6ef95fe4e837', 'BepInEx/plugins/ByzantineRawhide/', 2))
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

GENERATED_CONFIG = {'target': 'BepInEx/config/LandscapeAnimals.cfg',
 'beforeSHA256': 'd5d15dc8944e990d475fba9c140cf45efbe13520795bb24d195f01d18b4dc74f',
 'afterSHA256': '49457b02f08ae0b0784946214beecd8efa5a115c62e132c084c05e08a0bd816c',
 'bytes': 452, 'encoding': 'utf-8', 'byteOffset': 70, 'beforeASCII': 49, 'afterASCII': 50,
 'allOtherBytesIdentical': True}
EXISTING_LOG_REPLACEMENTS = [{'target': 'BepInEx/plugins/ByzantineNaval/ByzantineNaval.log',
 'beforeSHA256': '6bfcb70d4ed83bdb98084e76b2d085f5c79608d64edaa5450a399567f7d3f59b',
 'afterSHA256': '010fcdb1cfa2a5fca07900f5be36743af7f5f39a7d45ecb0751f40cc781e1d37',
 'bytes': 3920, 'encoding': 'utf-8', 'originalBytesRetained': False,
 'beforeEvidence': 'Original protected-inventory.json SHA256 fingerprint only; no old text or length reconstructed.'}]
LANDSCAPE_GENERATOR = 'BepInEx/plugins/LandscapeAnimals/LandscapeAnimals.dll'
LANDSCAPE_GENERATOR_SHA = '101069831cea3bfe6ee9fd961746d7e25e25e8930d468a7a6a366ca0fd2c8f08'
FRAMEWORK_GENERATOR = 'BepInEx/core/BepInEx.dll'
FRAMEWORK_GENERATOR_SHA = '8255b28902886085c578b9e427d3073c97002db85176d2090cdeda90ef14ce70'
NAVAL_GENERATOR = 'BepInEx/plugins/ByzantineNaval/ByzantineNaval.dll'
NAVAL_GENERATOR_SHA = 'a8cde536cf27a16ab5069377c603e3226cf35830236b93abebe61130e12b5673'
NAVAL_RECEIPT_SHA = 'a686520bd8460378329318dd027656148df24208ac6248c9e45ebd3f13631e56'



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


def late_predecessor(value):
    require(value['schema'] == 'troop_dds_reviewed_unowned_stack_delta/4'
            and value['originalArtBaselineIndexSHA256'] == ORIGINAL_SHA, 'Late authorization schema/original differs')
    raw = value['previousReviewedAuthorizationUTF8']
    require(value['previousReviewedAuthorizationSHA256'] == GENERATED_AUTHORIZATION_SHA
            and hashlib.sha256(raw.encode('utf-8')).hexdigest() == GENERATED_AUTHORIZATION_SHA,
            'Exact previous schema3 authorization differs')
    prior = json.loads(raw)
    require(set(value) == set(prior) | {'lateCommittedInstalls'}, 'Late authorization fields differ')
    for name in prior:
        if name not in ('schema', 'previousReviewedAuthorizationSHA256', 'previousReviewedAuthorizationUTF8'):
            require(value[name] == prior[name], 'Previous19/log/generated field changed: ' + name)
    reviewed_runtime_logs(prior, GENERATED_AUTHORIZATION_SHA)
    reviewed_generated(prior, GENERATED_AUTHORIZATION_SHA)
    return prior


def late_install_changes(value):
    prior = late_predecessor(value)
    installs = value['lateCommittedInstalls']
    require(type(installs) is list and len(installs) == 2, 'Only two exact committed late installs permitted')
    previous = {r['target']: r['afterSHA256'] for r in prior['allowedChanges']}
    rawhide_before = {'BepInEx/plugins/ByzantineRawhide/ByzantineRawhide.dll':
        '518b03f61c150410332d83a04220bc0383cfa38d4618567b54ba08c939a0fb46',
        'BepInEx/plugins/ByzantineRawhide/info.json': '9af39839e4102faea8867dc39359e00fee48ef2c615d1059bc7048810f46eb4b'}
    result = []
    for item, (path, digest, version, commit, prefix, count) in zip(installs, LATE_RECEIPTS):
        require(set(item) == {'sourceReceipt', 'sourceReceiptUTF8', 'version', 'sourceCommit', 'allowedChanges'}
                and item['sourceReceipt'] == {'path': path, 'sha256': digest}
                and item['version'] == version and item['sourceCommit'] == commit,
                'Late receipt/version/commit declaration differs')
        raw = item['sourceReceiptUTF8']
        require(isinstance(raw, str) and hashlib.sha256(raw.encode('utf-8')).hexdigest() == digest,
                'Exact late committed receipt bytes differ')
        receipt = json.loads(raw)
        require(receipt['schema'] == 'byzantine_abi_migration_install/1'
                and receipt['toolsCommit'] == 'e29b436ddc5c2449df1d9f5fc9a74739c6dadd07'
                and receipt['seSha256'].lower() == 'b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780'
                and type(receipt['abicheckAfterExit']) is int and receipt['abicheckAfterExit'] == 0
                and receipt['gameStarted'] is False, 'Late committed install identity/exit differs')
        entries = receipt['newFiles']; rows = item['allowedChanges']
        require(type(entries) is list and type(rows) is list and len(entries) == len(rows) == count
                and len({r['target'].casefold() for r in rows}) == count, 'Late exact target count/set differs')
        for row, entry in zip(rows, entries):
            target = entry['target']; relative(target)
            require(target.startswith(prefix) and target in (previous if prefix.endswith('LandscapeAnimals/') else rawhide_before),
                    'Late foreign/extra target refused')
            before = previous.get(target, rawhide_before.get(target))
            expected = {'target': target, 'beforeSHA256': before, 'afterSHA256': entry['sha256'].lower(),
                        'sourceInputSHA256': entry['inputSha256'].lower(), 'sourceCommit': commit, 'version': version}
            require(row == expected and entry['version'] == version and entry['sourceCommit'] == commit,
                    'Late target/source/before/after differs')
            require(all(re.fullmatch('[0-9a-f]{64}', row[k]) for k in ('beforeSHA256','afterSHA256','sourceInputSHA256')),
                    'Late digest grammar differs')
            result.append(row)
    require(len(result) == 19 and len({r['target'].casefold() for r in result}) == 19, 'Late target union differs')
    return result


def validate_current_delta(old_protected, old_stack, art, current_protected, current_stack,
                           allowed, runtime_logs=(), configs=(), logs=(), late=(), preservation=None):
    if preservation is not None:
        return validate_preservation_delta(old_protected, old_stack, art,
                                           current_protected, current_stack, preservation)
    if not late:
        return validate_delta(old_protected, old_stack, art, current_protected, current_stack, allowed, runtime_logs, configs, logs)
    require(len(late) == 19 and len({r['target'] for r in late}) == 19, 'Late exact target scope differs')
    predecessor_protected, predecessor_stack = current_protected.copy(), current_stack.copy()
    for row in late:
        target = row['target']
        require(current_protected.get(target) == row['afterSHA256'], 'Late installed protected hash differs: ' + target)
        if target in current_stack:
            require(current_stack[target] == row['afterSHA256'], 'Late installed native hash differs: ' + target)
            predecessor_stack[target] = row['beforeSHA256']
        predecessor_protected[target] = row['beforeSHA256']
    # The original validator still proves the exact19 rows, log/config identities,
    # all original art, provider DLLs, core and other native paths in this predecessor.
    result = validate_delta(old_protected, old_stack, art, predecessor_protected, predecessor_stack,
                            allowed, runtime_logs, configs, logs)
    effective = {r['target']: {'target':r['target'],'beforeSHA256':r['beforeSHA256'],'afterSHA256':r['afterSHA256']} for r in allowed}
    for row in late:
        effective[row['target']] = {'target': row['target'], 'beforeSHA256': old_protected[row['target']], 'afterSHA256': row['afterSHA256']}
    final = {p: r for p,r in effective.items() if r['beforeSHA256'] != r['afterSHA256']}
    actual = {p: {'target':p,'beforeSHA256':h,'afterSHA256':current_protected[p]} for p,h in old_protected.items() if h != current_protected[p]}
    expected = final | {r['target']: {k:r[k] for k in ('target','beforeSHA256','afterSHA256')} for r in (*configs,*logs)}
    require(actual == expected and set(current_stack) == set(old_stack), 'Unlisted late protected/native drift')
    require(all(current_stack[p] == current_protected[p] for p in current_stack if p in current_protected), 'Late protected/native disagreement')
    result.update(lateCommittedInstalls=2, lateCommittedTargets=19,
                  lateCommittedChangedFiles=sum(r['beforeSHA256']!=r['afterSHA256'] for r in late),
                  lateCommittedChanges=[{k:r[k] for k in ('target','beforeSHA256','afterSHA256','sourceInputSHA256','version','sourceCommit')} for r in late],
                  currentAllowedInstalledTargets=len(effective),currentActualChangedFiles=len(final),
                  currentUnchangedAuthorizedTargets=len(effective)-len(final),currentActualProtectedChangedFiles=len(actual),
                  currentChanges=[final[p] for p in sorted(final)])
    return result


def reviewed_preservation(value, expected):
    """One reviewed existing state, with no future drift or feature acceptance."""
    if expected != PRESERVATION_AUTHORIZATION_SHA:
        return None
    require(value['schema'] == 'troop_dds_reviewed_unowned_stack_delta/5'
            and value['originalArtBaselineIndexSHA256'] == ORIGINAL_SHA
            and value['historicalSchema4AuthorizationSHA256'] == LATE_AUTHORIZATION_SHA,
            'Current preservation original/historical identity differs')
    policy = value['currentPreservation']
    require(policy['protectedFiles'] == 5007 and policy['nativeFiles'] == 361
            and policy['originalArtFilesUnchanged'] == 1481 and policy['targetDLLsUnchanged'] == 5
            and policy['futureChurnAllowed'] is False and policy['wildcardsAllowed'] is False
            and policy['liveFeatureAcceptance'] is False, 'Exact preservation scope differs')
    require(len(policy['protectedDelta']) == 77 and len(policy['nativeDelta']) == 23,
            'Exact preservation delta counts differ')
    official = value['officialUpdate']
    require(official['sourceReceipt']['sha256'] == OFFICIAL_UPDATE_SHA
            and hashlib.sha256(official['sourceReceiptUTF8'].encode('utf-8')).hexdigest() == OFFICIAL_UPDATE_SHA,
            'Actual official update receipt differs')
    receipt = json.loads(official['sourceReceiptUTF8'])
    require(receipt['schema'] == 'official_se_dependency_update/1' and receipt['version'] == '2.14.2'
            and receipt['installedSha256'].lower() == '577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175'
            and receipt['oldSha256'].lower() == 'b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780'
            and receipt['completeBundle'] is True and receipt['existingConfigPreserved'] is True
            and receipt['otherPluginsPreserved'] is True and receipt['gameStarted'] is False,
            'Official update/preservation contract differs')
    require(official['preservedConfigurations'] == [{'target': 'BepInEx/config/000shcdese.cfg',
            'sha256': '22f100a795c2192dea36b4fc37f07fd74b62b2b44887ba753c1ea006c72b63ad', 'bytes': 5701}],
            'Exact existing official configuration differs')
    return policy


def official_bundle_rows(value, policy):
    if policy is None:
        return []
    official = value['officialUpdate']
    rows = json.loads(official['sourceReceiptUTF8'])['bundleFiles']
    require(type(rows) is list and len(rows) == 258
            and len({r['path'].casefold() for r in rows}) == 258, 'Complete official bundle required')
    preserved = {r['target']: r for r in official['preservedConfigurations']}
    result = []
    for row in rows:
        relative(row['path'])
        selected = preserved.get(row['path'], row)
        digest = selected['sha256'].lower()
        require(re.fullmatch('[0-9a-f]{64}', digest) and type(selected['bytes']) is int
                and selected['bytes'] >= 0, 'Official bundle identity malformed')
        result.append({'target': row['path'], 'sha256': digest, 'bytes': selected['bytes']})
    return result


def preserved_inventory(before, rows):
    result = before.copy()
    require(len({r['target'].casefold() for r in rows}) == len(rows), 'Preservation target alias')
    categories = {'official_se2142', 'exact_existing_framework_backup',
                  'exact_existing_generated_configuration', 'exact_existing_runtime_log',
                  'exact_existing_unowned_install'}
    for row in rows:
        target = row['target']; relative(target)
        require(row['category'] in categories and before.get(target) == row['beforeSHA256'],
                'Preservation before identity/category differs: ' + target)
        after = row['afterSHA256']
        require((after is None and target in before and row['bytes'] is None)
                or (isinstance(after, str) and re.fullmatch('[0-9a-f]{64}', after)
                    and type(row['bytes']) is int and row['bytes'] >= 0), 'Preservation after identity malformed')
        require(row['beforeSHA256'] != after, 'Unchanged preservation delta row')
        if after is None:
            del result[target]
        else:
            result[target] = after
    dictionaries(result)
    return result


def validate_preservation_delta(old_protected, old_stack, art, protected, stack, policy):
    dictionaries(protected); dictionaries(stack)
    require(protected == preserved_inventory(old_protected, policy['protectedDelta'])
            and stack == preserved_inventory(old_stack, policy['nativeDelta'])
            and len(protected) == policy['protectedFiles'] and len(stack) == policy['nativeFiles'],
            'Unlisted current protected/native drift')
    require(all(protected.get(p) == h for p, h in art.items()), 'Original troop art drift refused')
    require(all(stack.get(p) == h and protected.get(p) == h for p, h in TARGET_HASHES.items()),
            'Target DLL drift refused')
    require(all(stack[p] == protected[p] for p in stack if p in protected), 'Protected/native disagreement')
    return {'schema': 'troop_dds_exact_current_preservation_drift/1',
            'actualChangedFiles': len(policy['protectedDelta']), 'nativeChangedFiles': len(policy['nativeDelta']),
            'changes': policy['protectedDelta'], 'nativeChanges': policy['nativeDelta'],
            'originalArtFilesUnchanged': len(art), 'targetDLLsUnchanged': len(TARGET_HASHES),
            'existingUnownedStatePreservedOnly': True, 'liveFeatureAcceptance': False}


def reviewed_runtime_logs(value, expected):
    if expected == PRESERVATION_AUTHORIZATION_SHA:
        reviewed_preservation(value, expected)
        return []
    if expected == LATE_AUTHORIZATION_SHA:
        return reviewed_runtime_logs(late_predecessor(value), GENERATED_AUTHORIZATION_SHA)
    require(value['originalArtBaselineIndexSHA256'] == ORIGINAL_SHA, 'Unreviewed authorization original context')
    if expected == GENERATED_AUTHORIZATION_SHA:
        require(value['schema'] == 'troop_dds_reviewed_unowned_stack_delta/3', 'Generated authorization schema differs')
        raw = value['previousReviewedAuthorizationUTF8']
        require(value['previousReviewedAuthorizationSHA256'] == RUNTIME_LOG_AUTHORIZATION_SHA
                and hashlib.sha256(raw.encode('utf-8')).hexdigest() == RUNTIME_LOG_AUTHORIZATION_SHA,
                'Exact previous schema2 authorization bytes changed')
        previous = json.loads(raw)
        reviewed_runtime_logs(previous, RUNTIME_LOG_AUTHORIZATION_SHA)
        for name in ('allowedChanges', 'sourceReceipt', 'allowedRuntimeLogAdditions', 'runtimeLogGenerator',
                     'originalReviewedAuthorizationSHA256', 'originalReviewedAuthorizationUTF8'):
            require(value[name] == previous[name], 'Original19/two-log authorization field changed: ' + name)
        return value['allowedRuntimeLogAdditions']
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
    require(expected in (AUTHORIZATION_SHA, RUNTIME_LOG_AUTHORIZATION_SHA, GENERATED_AUTHORIZATION_SHA,
                        LATE_AUTHORIZATION_SHA, PRESERVATION_AUTHORIZATION_SHA)
            and sha(path) == expected, 'Unreviewed authorization hash')
    value = read(path)
    preservation = reviewed_preservation(value, expected)
    if preservation is not None:
        receipt = value['sourceReceipt']
        receipt_path = within(repo, receipt['path'])
        require(receipt['sha256'] == RECEIPT_SHA and sha(receipt_path) == RECEIPT_SHA,
                'Historical source receipt changed')
        for row in [*value['evidence'], value['officialUpdate']['sourceReceipt']]:
            source = canonical(row['path'])
            require(source.is_relative_to(repo) and sha(source) == row['sha256']
                    and source.stat().st_size == row['bytes'], 'Current review evidence changed')
        return value, receipt_path
    reviewed_runtime_logs(value, expected)
    reviewed_generated(value, expected)
    if expected == LATE_AUTHORIZATION_SHA:
        late_install_changes(value)
        for item in value['lateCommittedInstalls']:
            require(sha(within(repo, item['sourceReceipt']['path'])) == item['sourceReceipt']['sha256'], 'Current late receipt bytes changed')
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



def generated_config_bytes(row):
    require({k: v for k, v in row.items() if k != 'beforeUTF8'} == GENERATED_CONFIG
            and row['allOtherBytesIdentical'] is True, 'Only exact one-byte generated config change allowed')
    before = row['beforeUTF8'].encode('utf-8')
    require(len(before) == row['bytes'] and hashlib.sha256(before).hexdigest() == row['beforeSHA256']
            and before[row['byteOffset']] == row['beforeASCII'], 'Historical raw config bytes differ')
    after = before[:row['byteOffset']] + bytes([row['afterASCII']]) + before[row['byteOffset'] + 1:]
    require(hashlib.sha256(after).hexdigest() == row['afterSHA256'], 'Generated config transformation differs')
    return before, after


def reviewed_generated(value, expected):
    if expected == PRESERVATION_AUTHORIZATION_SHA:
        reviewed_preservation(value, expected)
        return [], []
    if expected == LATE_AUTHORIZATION_SHA:
        return reviewed_generated(late_predecessor(value), GENERATED_AUTHORIZATION_SHA)
    if expected != GENERATED_AUTHORIZATION_SHA:
        require(not value.get('allowedGeneratedConfigChanges') and not value.get('allowedExistingRuntimeLogReplacements'),
                'Historical authorization cannot grant generated replacements')
        return [], []
    reviewed_runtime_logs(value, expected)
    configs, logs = value['allowedGeneratedConfigChanges'], value['allowedExistingRuntimeLogReplacements']
    require(len(configs) == 1 and logs == EXISTING_LOG_REPLACEMENTS and logs[0]['originalBytesRetained'] is False,
            'Only exact config and existing log replacements allowed')
    generated_config_bytes(configs[0])
    config_generator = value['generatedConfigGenerator']
    require(config_generator['providerTarget'] == LANDSCAPE_GENERATOR
            and config_generator['providerSHA256'] == LANDSCAPE_GENERATOR_SHA
            and config_generator['version'] == '0.2.2'
            and config_generator['sourceCommit'] == '80cbeeb29248db099bf0731b9b4a7c78922ce7b3'
            and config_generator['sourceReceipt'] == value['sourceReceipt']
            and config_generator['frameworkTarget'] == FRAMEWORK_GENERATOR
            and config_generator['frameworkSHA256'] == FRAMEWORK_GENERATOR_SHA, 'Generated config provider/framework differs')
    log_generator = value['existingRuntimeLogGenerator']
    require(log_generator['providerTarget'] == NAVAL_GENERATOR and log_generator['providerSHA256'] == NAVAL_GENERATOR_SHA
            and log_generator['version'] == '0.2.8'
            and log_generator['sourceCommit'] == '1af3f118447c7ae340d234c675949f78b2c6d7a9'
            and log_generator['sourceReceiptSHA256'] == NAVAL_RECEIPT_SHA
            and hashlib.sha256(log_generator['sourceReceiptUTF8'].encode('utf-8')).hexdigest() == NAVAL_RECEIPT_SHA,
            'Existing log unchanged generator/receipt differs')
    receipt = json.loads(log_generator['sourceReceiptUTF8'])
    require(receipt['schema'] == 'byzantine_abi_migration_install/1', 'Naval source receipt schema differs')
    rows = {r['target']: r for r in receipt['newFiles']}
    require(len(rows) == 2 and rows[NAVAL_GENERATOR]['sha256'].lower() == NAVAL_GENERATOR_SHA
            and rows[NAVAL_GENERATOR]['version'] == '0.2.8'
            and rows[NAVAL_GENERATOR]['sourceCommit'] == log_generator['sourceCommit'], 'Naval installed receipt identity differs')
    return configs, logs


def generated_file(path, row):
    first = runtime_log_file(path, row)
    if row['target'] == GENERATED_CONFIG['target']:
        require(path.read_bytes() == generated_config_bytes(row)[1] and fingerprint(path) == first,
                'Exact generated config bytes/stat differ')
    return first


def generated_copy_bytes(configs, logs):
    return sum(r['bytes'] * 2 for r in configs) + sum(r['bytes'] for r in logs)


def copy_generated_evidence(game, root, configs, logs, fingerprints):
    records = {'schema': 'troop_dds_generated_protected_evidence/1', 'configChanges': [], 'runtimeLogReplacements': []}
    for rows, name in ((configs, 'configChanges'), (logs, 'runtimeLogReplacements')):
        for approved in rows:
            source = within(game, approved['target'])
            after_copy = 'generated-protected-evidence/after/' + approved['target']
            info = stable_copy(source, within(root, after_copy), approved['afterSHA256'])
            require(info == fingerprints[approved['target']], 'Generated source changed before copy')
            generated_file(within(root, after_copy), approved)
            stamp = {'bytes': info['bytes'], 'mtimeNs': info['mtimeNs']}
            row = {'target': approved['target'], 'beforeSHA256': approved['beforeSHA256'],
                   'afterSHA256': approved['afterSHA256'], 'bytes': approved['bytes'], 'afterCopy': after_copy,
                   'sourceStatBefore': stamp, 'sourceStatAfter': stamp, 'stableDuringCopy': True,
                   'copyMatchesSource': True, 'strictUTF8': True}
            if name == 'configChanges':
                before, _ = generated_config_bytes(approved)
                before_copy = 'generated-protected-evidence/before/' + approved['target']
                target = within(root, before_copy); target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as output: output.write(before)
                row.update(beforeCopy=before_copy, byteOffset=70, beforeASCII=49, afterASCII=50,
                           historicalRawSource='Exact root-reviewed authorization beforeUTF8; bound to original protected hash')
            else:
                row['originalBytesRetained'] = False
            records[name].append(row)
    return records


def validate_generated_evidence(root, value, configs, logs):
    if not configs and not logs:
        require(not value.get('generatedConfigChanges') and not value.get('existingRuntimeLogReplacements')
                and not (root / 'generated-protected-evidence.json').exists()
                and not (root / 'generated-protected-evidence').exists(), 'Unreviewed generated evidence')
        return
    require(value['generatedConfigChanges'] == 1 and value['existingRuntimeLogReplacements'] == 1
            and value['generatedProtectedCopyBytes'] == generated_copy_bytes(configs, logs)
            and sha(root / 'generated-protected-evidence.json') == value['generatedProtectedEvidenceSHA256'],
            'Generated evidence count/bytes/binding differs')
    evidence = read(root / 'generated-protected-evidence.json')
    require(evidence['schema'] == 'troop_dds_generated_protected_evidence/1', 'Generated evidence schema differs')
    expected_paths = set()
    for approved_rows, name in ((configs, 'configChanges'), (logs, 'runtimeLogReplacements')):
        rows = evidence[name]
        require(len(rows) == 1 and {r['target'] for r in rows} == {r['target'] for r in approved_rows},
                'Generated evidence exact path/count differs')
        for approved, row in zip(approved_rows, rows):
            after_copy = 'generated-protected-evidence/after/' + approved['target']
            require(row['afterCopy'] == after_copy and row['beforeSHA256'] == approved['beforeSHA256']
                    and row['afterSHA256'] == approved['afterSHA256'] and row['bytes'] == approved['bytes']
                    and row['sourceStatBefore'] == row['sourceStatAfter'] and row['sourceStatBefore']['bytes'] == approved['bytes']
                    and row['stableDuringCopy'] is True and row['copyMatchesSource'] is True and row['strictUTF8'] is True,
                    'Generated copy/source contract differs')
            generated_file(within(root, after_copy), approved)
            expected_paths.add('after/' + approved['target'])
            if name == 'configChanges':
                before_copy = 'generated-protected-evidence/before/' + approved['target']
                require(row['beforeCopy'] == before_copy and row['byteOffset'] == 70 and row['beforeASCII'] == 49
                        and row['afterASCII'] == 50
                        and row['historicalRawSource'] == 'Exact root-reviewed authorization beforeUTF8; bound to original protected hash',
                        'Generated original-byte copy contract differs')
                path = within(root, before_copy)
                info = fingerprint(path)
                require(info['sha256'] == approved['beforeSHA256'] and info['bytes'] == approved['bytes']
                        and path.read_bytes() == generated_config_bytes(approved)[0] and fingerprint(path) == info,
                        'Historical raw config evidence bytes/stat differ')
                expected_paths.add('before/' + approved['target'])
            else:
                require(row['originalBytesRetained'] is False, 'Historical Naval bytes cannot be fabricated')
    require(paths(root / 'generated-protected-evidence') == expected_paths, 'Unlisted copied generated evidence')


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


def validate_delta(old_protected, old_stack, art, current_protected, current_stack, allowed, runtime_logs=(), configs=(), logs=()):
    dictionaries(current_protected); dictionaries(current_stack)
    require((not configs and not logs) or (len(configs) == 1 and list(logs) == EXISTING_LOG_REPLACEMENTS
            and logs[0]['originalBytesRetained'] is False), 'Unreviewed generated replacement grant')
    if configs:
        generated_config_bytes(configs[0])
        require(current_stack.get(LANDSCAPE_GENERATOR) == LANDSCAPE_GENERATOR_SHA
                and old_stack.get(FRAMEWORK_GENERATOR) == current_stack.get(FRAMEWORK_GENERATOR) == FRAMEWORK_GENERATOR_SHA
                and old_stack.get(NAVAL_GENERATOR) == current_stack.get(NAVAL_GENERATOR) == NAVAL_GENERATOR_SHA,
                'Generated provider/framework original-current identity differs')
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
    installed_expected = expected.copy()
    for row in (*configs, *logs):
        path = row['target']
        require(path not in expected and path not in old_stack and path not in art
                and old_protected.get(path) == row['beforeSHA256'] and current_protected.get(path) == row['afterSHA256'],
                'Exact generated before/current hash differs: ' + path)
        expected[path] = {'target': path, 'beforeSHA256': row['beforeSHA256'], 'afterSHA256': row['afterSHA256']}
    delta = {p: {'target': p, 'beforeSHA256': h, 'afterSHA256': current_protected[p]}
             for p, h in old_protected.items() if h != current_protected[p]}
    require(delta == expected, 'Unlisted/omitted protected drift')
    changed_executables = {p for p, h in current_stack.items() if old_stack[p] != h}
    require(changed_executables == {p for p in expected if p in old_stack}, 'Unlisted executable/native drift')
    require(all(current_stack[p] == current_protected[p] for p in current_stack if p in current_protected), 'Protected/executable hash disagreement')
    result = {'allowedInstalledTargets': len(allowed), 'actualChangedFiles': len(installed_expected),
            'unchangedAuthorizedTargets': len(allowed) - len(installed_expected), 'changes': [installed_expected[p] for p in sorted(installed_expected)],
            'originalArtFilesUnchanged': len(art), 'targetDLLsUnchanged': len(TARGET_HASHES)}
    if runtime_logs:
        result.update({'runtimeLogAdditions': len(runtime_logs), 'runtimeLogFiles':
                       [{'target': r['target'], 'sha256': r['afterSHA256'], 'bytes': r['bytes']} for r in runtime_logs]})
    if configs:
        result.update({'generatedConfigChanges': len(configs), 'existingRuntimeLogReplacements': len(logs),
                       'actualProtectedChangedFiles': len(delta),
                       'generatedConfigFiles': [{k: r[k] for k in ('target', 'beforeSHA256', 'afterSHA256', 'bytes')} for r in configs],
                       'existingRuntimeLogFiles': [{k: r[k] for k in ('target', 'beforeSHA256', 'afterSHA256', 'bytes')} for r in logs]})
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
        require(value['reviewedAuthorizationSHA256'] in (AUTHORIZATION_SHA, RUNTIME_LOG_AUTHORIZATION_SHA,
                GENERATED_AUTHORIZATION_SHA, LATE_AUTHORIZATION_SHA, PRESERVATION_AUTHORIZATION_SHA)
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
        preservation = reviewed_preservation(authorization, value['reviewedAuthorizationSHA256'])
        require(preservation is None or preservation['game'] == index['game'], 'Preservation game differs')
        runtime_logs = reviewed_runtime_logs(authorization, value['reviewedAuthorizationSHA256'])
        validate_runtime_log_evidence(root, value, runtime_logs)
        configs, logs = reviewed_generated(authorization, value['reviewedAuthorizationSHA256'])
        validate_generated_evidence(root, value, configs, logs)
        late = late_install_changes(authorization) if value['reviewedAuthorizationSHA256'] == LATE_AUTHORIZATION_SHA else ()
        drift = validate_current_delta(old_protected, old_stack, art, protected, selected,
                                       authorization['allowedChanges'], runtime_logs, configs, logs, late, preservation)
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
    preservation = reviewed_preservation(auth, args.authorization_sha)
    require(preservation is None or preservation['game'] == str(game), 'Preservation game differs')
    runtime_logs = reviewed_runtime_logs(auth, args.authorization_sha)
    configs, logs = reviewed_generated(auth, args.authorization_sha)
    late = late_install_changes(auth) if args.authorization_sha == LATE_AUTHORIZATION_SHA else ()
    identity = owned_identity(repo, old_index, art)
    journal = within(game, 'BepInEx/byzantine-install-journal.jsonl')
    provenance = {str(p): fingerprint(p) for p in (authorization, receipt, journal, Path(__file__).resolve(), original / 'index.json')}
    if preservation is not None:
        for row in [*auth['evidence'], auth['officialUpdate']['sourceReceipt']]:
            source = canonical(row['path'])
            provenance[str(source)] = fingerprint(source)
        for row in official_bundle_rows(auth, preservation):
            source = within(game, row['target'])
            actual = fingerprint(source)
            require(actual['sha256'] == row['sha256'] and actual['bytes'] == row['bytes'],
                    'Official bundle/current preserved configuration changed: ' + row['target'])
            provenance[str(source)] = actual
    for item in auth.get('lateCommittedInstalls', ()):
        source = within(repo, item['sourceReceipt']['path'])
        provenance[str(source)] = fingerprint(source)
    for row in runtime_logs:
        log = within(game, row['target'])
        provenance[str(log)] = runtime_log_file(log, row)
    for row in (*configs, *logs):
        source = within(game, row['target'])
        provenance[str(source)] = generated_file(source, row)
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
        expected_members = (set(old_stack) if preservation is None else
                            set(preserved_inventory(old_stack, preservation['nativeDelta'])))
        require(members == expected_members, 'Complete native executable path set changed')
        native_before = {p: fingerprint(within(game, p)) for p in sorted(members)}
        current_stack = {p: r['sha256'] for p, r in native_before.items()}
        drift = validate_current_delta(old_protected, old_stack, art, current_protected, current_stack,
                                       auth['allowedChanges'], runtime_logs, configs, logs, late, preservation)
        for row in runtime_logs:
            require(runtime_log_file(within(game, row['target']), row) == protected_before[row['target']], 'Runtime log initial fingerprint changed')
        for row in (*configs, *logs):
            require(generated_file(within(game, row['target']), row) == protected_before[row['target']], 'Generated initial fingerprint changed')
        required = sum(r['bytes'] for r in native_before.values())
        # The two new evidence files are not native/art copies, but still require
        # physical output capacity. Keep the production1GiB reserve unchanged.
        capture_bytes = required + sum(r['bytes'] for r in runtime_logs) + generated_copy_bytes(configs, logs) + 16 * 1024 * 1024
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
        if configs:
            write(out / 'generated-protected-evidence.json', copy_generated_evidence(game, out, configs, logs, protected_before))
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
        if configs:
            value.update({'generatedConfigChanges': 1, 'existingRuntimeLogReplacements': 1,
                          'generatedProtectedCopyBytes': generated_copy_bytes(configs, logs),
                          'generatedProtectedEvidenceSHA256': sha(out / 'generated-protected-evidence.json')})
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


# Separate offline source-build selection. Nothing above this line is changed.
# This profile cannot produce an installation capture or deployment authority.
CANDIDATE_SCHEMA = 'troop_dds_source_build_stack_candidate/2'
CANDIDATE_AUTHORIZATION_FILE = 'source-build-candidate-policy.json'
CANDIDATE_AUTHORIZATION_SHA = 'b530143bdb6cc81153a4b1ac3128eba03f10e7a2b376ea120d3a46532ec85d89'


def _candidate_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode('utf-8')).hexdigest()


def _candidate_directory(value):
    path = canonical(value)
    require(path.is_dir(), 'Candidate directory missing: ' + str(path))
    return path


def _candidate_document(path):
    path = canonical(path)
    info = fingerprint(path)
    return {'source': str(path), 'sha256': info['sha256'], 'bytes': info['bytes']}


def _candidate_package_paths(root):
    files = paths(root)
    directories = set()
    for directory, names, _ in os.walk(root, followlinks=False):
        for name in names:
            path = Path(directory) / name
            no_reparse(path)
            require(path.is_dir(), 'Nonregular package directory')
            directories.add(path.relative_to(root).as_posix())
    return files, directories


def _candidate_parent(original, installed_root, installed_sha):
    require(installed_root is not None and isinstance(installed_sha, str)
            and re.fullmatch('[0-9a-f]{64}', installed_sha), 'Explicit installed parent required')
    stack_root, selected, context = validate_context(original, installed_root, installed_sha)
    require(context['installationStackBaselineSchema'] == SCHEMA,
            'A candidate requires a validated actual installation parent')
    original, installed_root = canonical(original), canonical(installed_root)
    index = read(installed_root / 'index.json')
    return original, installed_root, canonical(stack_root), selected, context, index


def _candidate_authority(authority_files, expected_authorization_sha):
    # An expected hash chosen by a caller is not an authorization bootstrap.
    require(expected_authorization_sha == CANDIDATE_AUTHORIZATION_SHA,
            'Candidate authorization is not the fixed source-bound policy')
    policy_path = Path(__file__).absolute().with_name(CANDIDATE_AUTHORIZATION_FILE)
    policy_document = _candidate_document(policy_path)
    require(policy_document['sha256'] == CANDIDATE_AUTHORIZATION_SHA,
            'Source-bound candidate policy bytes changed')
    policy = read(policy_path)
    require(policy['schema'] == 'troop_dds_source_build_candidate_authorization/2'
            and policy['contextSchema'] == CANDIDATE_SCHEMA
            and policy['contextKind'] == 'offline-source-build-candidate'
            and all(policy[k] is False for k in ('deployable', 'installed', 'gameWrites', 'liveAcceptance')),
            'Candidate policy profile differs')
    require(type(authority_files) is dict and set(authority_files) == set(policy['proofs']),
            'Exact five source-bound official proof documents required')
    documents, proof_fingerprints, proof_values = {}, {}, {}
    for name, expected in policy['proofs'].items():
        path = canonical(authority_files[name])
        info = fingerprint(path)
        require(info['sha256'] == expected['sha256'] and info['bytes'] == expected['bytes'],
                'Official proof bytes changed: ' + name)
        proof_values[name] = read(path)
        require(fingerprint(path) == info, 'Official proof churn: ' + name)
        documents[name], proof_fingerprints[name] = str(path), info
    members = proof_values['OFFICIAL_PACKAGE_MEMBERS_VERIFIED.json']
    require(members['archiveSha256'] == members['publishedSha256'] == policy['archiveSHA256']
            and members['archiveBytes'] == policy['archiveBytes']
            and members['fullMemberCount'] == len(members['entries']) == policy['memberCount']
            and all(members[k] is True for k in ('checksumMatches', 'safeUniquePaths', 'stageAllMembersVerified', 'noLiveInstallWrites')),
            'Complete official package authority differs')
    signature = proof_values['ED25519_SIGNATURE_VERIFICATION.json']
    require(signature['algorithm'] == 'Ed25519' and signature['signatureValid'] is True
            and signature['corruptedSignatureRefused'] == 'InvalidSignature'
            and signature['officialTrustKeyId'] == policy['signerKeyId']
            and signature['officialTrustPublicKey'] == policy['signerPublicKey']
            and signature['manifestSha256'] == policy['manifestSHA256']
            and signature['signatureSha256'] == policy['signatureSHA256']
            and signature['guidsWithinGrant'] is True, 'Official signature/grant proof differs')
    signed = proof_values['BLAKE3_MANIFEST_VERIFICATION_V2.json']
    require(signed['passed'] is True and signed['manifestSchema'] == 2
            and signed['manifestFileCount'] == policy['signedMemberCount']
            and signed['fileHashFailures'] == signed['fileSetDiff'] == []
            and signed['keyId'] == policy['signerKeyId'] and signed['keyIdMatches'] is True
            and signed['guids'] == policy['guids'] and signed['grantedGuids'] == policy['grantedGuids'],
            'Complete signed member/grant proof differs')
    review = proof_values['OFFLINE_REVIEW_PROPOSAL.json']
    require(review['schema'] == 'official_se_2.14.3_offline_update_review/1'
            and review['official']['commit'] == policy['officialCommit']
            and review['official']['archive']['sha256'] == policy['archiveSHA256']
            and review['candidateSE']['sha256'] == policy['candidateSE_SHA256']
            and review['installedSE']['sha256'] == policy['installedSE_SHA256']
            and review['native']['sha256'] == policy['nativeSHA256'], 'Official reviewed role identity differs')
    delta = proof_values['OFFICIAL_BUNDLE_DELTA.json']
    require(delta['candidateArchiveSha256'] == policy['archiveSHA256']
            and delta['candidateMembers'] == delta['baselineMembers'] == policy['memberCount']
            and delta['added'] == delta['removed'] == [] and len(delta['changed']) == 9
            and delta['unchangedMemberCount'] == 261, 'Official complete-bundle succession differs')
    require(_candidate_document(policy_path) == policy_document, 'Candidate policy churn')
    return policy, policy_document, documents, proof_fingerprints, proof_values


def _candidate_post_dds_documents(authority_files, policy):
    """Read only the seven exact fixed-policy metadata authorities, bounded before parse."""
    require(type(authority_files) is dict and set(authority_files) == set(policy['authorities']),
            'Exact seven post-DDS parent authorities required')
    values, documents, identities = {}, {}, {}
    for role, expected in policy['authorities'].items():
        require(set(expected) == {'sha256', 'bytes'} and type(expected['bytes']) is int
                and 0 < expected['bytes'] <= 8 * 1024 * 1024, 'Bounded fixed post-DDS authority required')
        path = canonical(authority_files[role])
        before = fingerprint(path)
        require(before['sha256'] == expected['sha256'] and before['bytes'] == expected['bytes'],
                'Post-DDS authority bytes differ: ' + role)
        with path.open('rb') as stream:
            raw = stream.read(expected['bytes'] + 1)
        require(len(raw) == expected['bytes'] and hashlib.sha256(raw).hexdigest() == expected['sha256'],
                'Post-DDS authority changed during bounded read: ' + role)
        def unique(rows):
            result = {}
            for key, value in rows:
                require(key not in result, 'Duplicate post-DDS authority JSON key')
                result[key] = value
            return result
        values[role] = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique)
        require(fingerprint(path) == before, 'Post-DDS authority source churn: ' + role)
        documents[role] = {'source': str(path), 'sha256': before['sha256'], 'bytes': before['bytes']}
        identities[role] = before
    return values, documents, identities


def _candidate_parent_selection(legacy, policy, authority_files, game_role):
    """The one candidate-only selector over an already strictly validated legacy parent.

    The optional post-DDS result is a five-role overlay, never a new capture.
    The caller obtains ``legacy`` only from unchanged _candidate_parent.
    """
    if authority_files is None:
        return legacy, None
    spec = policy['postDdsParent']
    require(spec['schema'] == 'troop_dds_source_build_post_dds_parent_authorization/1'
            and game_role == 'installed-game' and spec['gameRole'] == game_role,
            'Post-DDS parent permits only explicit installed-game physical roles')
    original, installed_root, stack_root, installed, context, index = legacy
    values, documents, identities = _candidate_post_dds_documents(authority_files, spec)
    require(canonical(documents['legacyIndex']['source']) == installed_root / 'index.json'
            and canonical(documents['legacyExecutables']['source']) == installed_root / 'executable-stack.json'
            and documents['legacyIndex']['sha256'] == context['installationStackBaselineIndexSHA256']
            and values['legacyIndex'] == index
            and index['schema'] == SCHEMA and index['complete'] is True
            and index['originalArtBaselineIndexSHA256'] == ORIGINAL_SHA
            and index['executableStackSHA256'] == documents['legacyExecutables']['sha256']
            and values['legacyExecutables'] == installed and len(installed) == spec['legacyExecutableCount'],
            'Post-DDS exact legacy parent/index/executable join differs')
    require(all(installed.get(target) == digest for target, digest in TARGET_HASHES.items()),
            'Post-DDS overlay must start at exact historical five')
    expected = {row['target']: row for row in spec['transitions']}
    require(len(spec['transitions']) == len(expected) == 5 and set(expected) == set(TARGET_HASHES)
            and all(row['legacySHA256'] == TARGET_HASHES[target] for target, row in expected.items()),
            'Post-DDS fixed transition domain differs')
    for target, digest in spec['protectedRoles'].items():
        require(target not in expected and installed.get(target) == digest, 'Post-DDS protected role differs')
    source_plan, source_receipt = values['sourceOPlan'], values['sourceOReceipt']
    repair_plan, repair_receipt, acceptance = values['repairPlan'], values['repairReceipt'], values['rootAcceptance']
    game = _candidate_directory(index['game'])
    require(source_plan['schema'] == 'troop_dds_install_plan/1' and source_plan['promotable'] is True
            and source_plan['sourceCommit'] == source_receipt['sourceCommit'] == spec['sourceOCommit']
            and source_plan['baselineIndexSHA256'] == source_receipt['baselineIndexSHA256'] == ORIGINAL_SHA
            and source_plan['installationStackBaseline'] == source_receipt['installationStackBaseline']
            and source_plan['installationStackBaseline']['indexSHA256'] == documents['legacyIndex']['sha256']
            and source_plan['installationStackBaseline']['schema'] == SCHEMA
            and source_plan['installationStackBaseline']['originalArtBaselineIndexSHA256'] == ORIGINAL_SHA
            and source_plan['installationStackBaseline']['reviewedAuthorizationSHA256'] == index['reviewedAuthorizationSHA256']
            and source_receipt['schema'] == 'troop_dds_install_receipt/1' and source_receipt['state'] == 'INSTALLED'
            and source_receipt['planSHA256'] == documents['sourceOPlan']['sha256']
            and canonical(source_receipt['game']) == game
            and source_receipt['gameStartedOrControlled'] is False
            and source_receipt['coverageReadHandlesClosed'] is True
            and source_receipt['executableFiles'] == len(installed),
            'Post-DDS SourceO installed receipt/context authority differs')
    operations = source_plan['operations']
    require(type(operations) is list and len(operations) == spec['sourceOOperationCount']
            and source_receipt['operations'] == operations
            and _candidate_digest(operations) == source_plan['operationsSHA256']
            and len({row['target'].casefold() for row in operations}) == len(operations),
            'Post-DDS SourceO exact operation closure differs')
    executable = {row['target']: row for row in operations if PurePosixPath(row['target']).suffix.lower() in EXECUTABLE}
    require(len(executable) == 5 and set(executable) == set(expected), 'Post-DDS SourceO has extra/missing executable transition')
    after_source = installed.copy()
    for target, wanted in expected.items():
        row = executable[target]
        require(row['kind'] == 'replace' and row['source'] == target
                and row['before'] == installed[target] == wanted['legacySHA256']
                and row['after'] == wanted['sourceO_SHA256'], 'Post-DDS SourceO before/after differs')
        after_source[target] = row['after']
    require(repair_plan['schema'] == 'troop_dds_dll_repair_plan/1' and repair_plan['promotable'] is True
            and repair_plan['sourceCommit'] == spec['repairCommit'] and repair_plan['gameWrites'] is False
            and repair_plan['buildStack'] == after_source and set(repair_plan['stackSourceOverrides']) == set(expected)
            and repair_receipt['schema'] == 'byzantine_abi_migration_install/1'
            and repair_receipt['items'] == [] and repair_receipt['gameStarted'] is False
            and repair_receipt['abicheckAfterExit'] == 0
            and repair_receipt['seSha256'].lower() == policy['installedSE_SHA256']
            and canonical(repair_receipt['game']) == game,
            'Post-DDS repair plan/actual installer context differs')
    rows = {row['target']: row for row in repair_plan['files']}
    installed_rows = {row['target']: row for row in repair_receipt['newFiles']}
    require(len(rows) == len(repair_plan['files']) == len(installed_rows) == len(repair_receipt['newFiles']) == 5
            and set(rows) == set(installed_rows) == set(expected), 'Post-DDS repair requires exactly five executable replacements')
    effective = after_source.copy()
    transitions = []
    for target, wanted in sorted(expected.items()):
        row, receipt_row = rows[target], installed_rows[target]
        require(row['sourceCommit'] == receipt_row['sourceCommit'] == spec['repairCommit']
                and row['replaces'] == receipt_row['inputSha256'] == after_source[target] == wanted['sourceO_SHA256']
                and row['sha256'] == receipt_row['sha256'].lower() == wanted['currentSHA256']
                and row['version'] == receipt_row['version'], 'Post-DDS repair input/output/source/version differs')
        effective[target] = row['sha256']
        transitions.append(dict(wanted))
    def exact_ref(actual, role):
        expected_document = documents[role]
        return (type(actual) is dict and set(actual) == {'path', 'sha256', 'bytes'}
                and canonical(actual['path']) == canonical(expected_document['source'])
                and actual['sha256'] == expected_document['sha256'] and actual['bytes'] == expected_document['bytes'])
    require(acceptance['schema'] == 'root_dds_followup_actual_install_closure/1' and acceptance['passed'] is True
            and acceptance['originalSessionExitCode'] == 0 and acceptance['sourceCommit'] == spec['repairCommit']
            and exact_ref(acceptance['plan'], 'repairPlan') and exact_ref(acceptance['actualInstallerReceipt'], 'repairReceipt')
            and acceptance['gameLaunchedByInstaller'] is False and acceptance['sharedLockObservedFree'] is True
            and acceptance['rollbackDryRun'] == 'PASS'
            and acceptance['protectedFileCount'] == repair_receipt['otherFilesPreserved']
            and acceptance['actualOwnedDLLsAndSE'] == dict(
                {target: effective[target] for target in expected}, **{policy['seTarget']: policy['installedSE_SHA256']}),
            'Post-DDS closed Root acceptance differs')
    physical = {target: fingerprint(within(game, target)) for target in sorted(effective)}
    require(all(physical[target]['sha256'] == digest for target, digest in effective.items())
            and physical[policy['seTarget']]['bytes'] == policy['installedSEBytes']
            and physical[policy['nativeTarget']]['bytes'] == policy['nativeBytes']
            and all(physical[target]['bytes'] == row['bytes'] for target, row in expected.items()),
            'Post-DDS current/inherited physical executable differs')
    _, after_documents, after_identities = _candidate_post_dds_documents(authority_files, spec)
    require(documents == after_documents and identities == after_identities, 'Post-DDS authority churn during physical selection')
    result = {'schema': 'troop_dds_source_build_post_dds_parent/1', 'contextKind': 'offline-post-dds-parent-overlay',
              'deployable': False, 'installed': False, 'gameWrites': False, 'liveAcceptance': False,
              'legacyInstallationParent': {'path': str(installed_root), 'indexSHA256': documents['legacyIndex']['sha256'], 'schema': SCHEMA},
              'authorityFiles': {role: row['source'] for role, row in documents.items()},
              'authorityDocuments': documents, 'authorityFilesBefore': identities, 'authorityFilesAfter': after_identities,
              'transitions': transitions, 'gamePath': str(game), 'retainedExecutableCount': len(effective),
              'effectiveStackSHA256': _candidate_digest(effective),
              'physicalFilesBefore': physical, 'physicalFilesAfter': dict(physical)}
    return (original, installed_root, stack_root, effective, context, index), result


def _candidate_post_dds_closure(post, policy):
    if post is None:
        return
    _, documents, identities = _candidate_post_dds_documents(post['authorityFiles'], policy['postDdsParent'])
    physical = {target: fingerprint(within(Path(post['gamePath']), target)) for target in post['physicalFilesBefore']}
    require(documents == post['authorityDocuments'] and identities == post['authorityFilesBefore']
            and physical == post['physicalFilesBefore'], 'Post-DDS authority/physical executable terminal churn')
    post['authorityFilesAfter'], post['physicalFilesAfter'] = identities, physical


def _candidate_material(original, installed_root, installed_sha, package_root, authority_files,
                        expected_authorization_sha, game_role, post_dds_authority=None):
    source_before = _candidate_document(Path(__file__).absolute())
    legacy = _candidate_parent(original, installed_root, installed_sha)
    policy, authorization, proof_paths, proof_before, proofs = _candidate_authority(
        authority_files, expected_authorization_sha)
    selected_parent, post_dds = _candidate_parent_selection(legacy, policy, post_dds_authority, game_role)
    original, installed_root, stack_root, installed, context, parent_index = selected_parent
    require(game_role in policy['gameRoles'], 'Only installed-game or captured-parent-stack may supply game roles')
    game = _candidate_directory(parent_index['game'] if game_role == 'installed-game' else stack_root)
    package = _candidate_directory(package_root)
    live_game = canonical(parent_index['game'])
    require(all(not package.is_relative_to(p) and not p.is_relative_to(package)
                for p in (original, installed_root, live_game)), 'Package/parent/original/game overlap')
    require(installed.get(policy['seTarget']) == policy['installedSE_SHA256']
            and installed.get(policy['nativeTarget']) == policy['nativeSHA256']
            and all(installed.get(p) == h for p, h in (TARGET_HASHES if post_dds is None else
                {row['target']: row['currentSHA256'] for row in post_dds['transitions']}).items()),
            'Installed SE/native/provider preimages differ')
    package_before, members, official = {}, [], {}
    entries = proofs['OFFICIAL_PACKAGE_MEMBERS_VERIFIED.json']['entries']
    require(len({r['path'].casefold() for r in entries}) == len(entries), 'Official member alias')
    expected_files, expected_directories, directory_count = set(), set(), 0
    for row in entries:
        require(type(row['directory']) is bool and type(row['bytes']) is int and row['bytes'] >= 0
                and re.fullmatch('[0-9a-f]{64}', row['sha256']), 'Malformed official member')
        name = row['path']; relative(name[:-1] if row['directory'] else name)
        require(name.endswith('/') == row['directory'], 'Official directory marker differs')
        member_path = PurePosixPath(name.rstrip('/'))
        expected_directories.update(p.as_posix() for p in member_path.parents if p.as_posix() != '.')
        source = within(package, name[:-1] if row['directory'] else name)
        if row['directory']:
            require(source.is_dir() and row['bytes'] == 0, 'Official directory missing')
            expected_directories.add(member_path.as_posix())
            directory_count += 1
        else:
            expected_files.add(name)
            info = fingerprint(source)
            require(info['sha256'] == row['sha256'] and info['bytes'] == row['bytes'],
                    'Official package member bytes differ: ' + name)
            package_before[name] = info
            if PurePosixPath(name).suffix.lower() in EXECUTABLE:
                require(name not in TARGET_HASHES and name != policy['nativeTarget'],
                        'Official package cannot replace owning/protected roles')
                official[name] = row
        members.append({'path': name, 'source': str(source), 'directory': row['directory'],
                        'bytes': row['bytes'], 'sha256': row['sha256']})
    require(len(expected_files) == policy['fileCount'] and directory_count == policy['directoryCount']
            and _candidate_package_paths(package) == (expected_files, expected_directories),
            'Complete physical official package membership differs')
    changed = {r['path']: r for r in proofs['OFFICIAL_BUNDLE_DELTA.json']['changed']}
    overlay, effective, physical, dependency_before = [], installed.copy(), {}, {}
    for target, row in sorted(official.items()):
        before = changed[target]['baseline']['sha256'] if target in changed else row['sha256']
        require(installed.get(target) == before, 'Official executable preimage differs: ' + target)
        effective[target] = row['sha256']
        overlay.append({'target': target, 'beforeSHA256': before, 'afterSHA256': row['sha256'],
                        'bytes': row['bytes'], 'source': str(within(package, target))})
    require(effective[policy['seTarget']] == policy['candidateSE_SHA256']
            and official[policy['seTarget']]['bytes'] == policy['seBytes'], 'Selected SE must be exact 2.14.3')
    for target, digest in sorted(effective.items()):
        path = within(package if target in official else game, target)
        info = package_before[target] if target in official else fingerprint(path)
        require(info['sha256'] == digest, 'Physical selected dependency differs: ' + target)
        if target == policy['nativeTarget']:
            require(info['bytes'] == policy['nativeBytes'], 'Physical selected native size differs')
        physical[target], dependency_before[target] = str(path), info
    package_after = {p: fingerprint(within(package, p)) for p in sorted(expected_files)}
    dependency_after = {p: fingerprint(Path(path)) for p, path in physical.items()}
    proof_after = {name: fingerprint(Path(path)) for name, path in proof_paths.items()}
    require(package_before == package_after and dependency_before == dependency_after
            and proof_before == proof_after
            and _candidate_package_paths(package) == (expected_files, expected_directories),
            'Selected package/dependency/authority source churn')
    _candidate_post_dds_closure(post_dds, policy)
    require(_candidate_document(Path(__file__).absolute()) == source_before
            and _candidate_document(Path(__file__).absolute().with_name(CANDIDATE_AUTHORIZATION_FILE)) == authorization,
            'Candidate source/policy terminal churn')
    dictionaries(effective)
    authorization['schema'] = policy['schema']
    value = {'schema': CANDIDATE_SCHEMA, 'contextKind': 'offline-source-build-candidate',
             'deployable': False, 'installed': False, 'gameWrites': False, 'liveAcceptance': False,
             'originalArtBaseline': {'path': str(original), 'indexSHA256': ORIGINAL_SHA, 'schema': 'troop_dds_baseline/1'},
             'installationParent': {'path': str(installed_root), 'indexSHA256': installed_sha, 'schema': SCHEMA},
             'authorization': authorization, 'authorityFiles': proof_paths, 'packageRoot': str(package),
             'selectedPaths': {'gamePath': str(game), 'gameRole': game_role,
                               'seDir': str(_candidate_directory(within(package, policy['seDirectory'])))},
             'members': members, 'executableOverlay': overlay, 'effectiveStackSHA256': _candidate_digest(effective),
             'selectionEvidence': {'schema': 'troop_dds_source_build_candidate_selection/2',
                                   'packageFilesBefore': package_before, 'packageFilesAfter': package_after,
                                   'dependencyFilesBefore': dependency_before, 'dependencyFilesAfter': dependency_after,
                                   'sourceProofsBefore': proof_before, 'sourceProofsAfter': proof_after}}
    if post_dds is not None:
        value['postDdsParent'] = post_dds
    return value, effective, physical, policy


def validate_source_build_candidate(original, installed_root, installed_sha, candidate_manifest,
                                    candidate_sha, expected_authorization_sha):
    """Validate a nondeployable /2 dependency selection; never reinterpret installed /1."""
    require(isinstance(candidate_sha, str) and re.fullmatch('[0-9a-f]{64}', candidate_sha),
            'Explicit candidate manifest SHA required')
    manifest = canonical(candidate_manifest)
    document = _candidate_document(manifest)
    require(document['sha256'] == candidate_sha and document['bytes'] <= 2 * 1024 * 1024,
            'Candidate manifest SHA/size differs')
    value = read(manifest)
    require(type(value) is dict and value.get('schema') == CANDIDATE_SCHEMA
            and value.get('contextKind') == 'offline-source-build-candidate'
            and all(value.get(k) is False for k in ('deployable', 'installed', 'gameWrites', 'liveAcceptance')),
            'Only the distinct nondeployable candidate /2 profile is allowed')
    expected, effective, physical, policy = _candidate_material(
        original, installed_root, installed_sha, value['packageRoot'], value['authorityFiles'],
        expected_authorization_sha, value['selectedPaths']['gameRole'],
        value['postDdsParent']['authorityFiles'] if 'postDdsParent' in value else None)
    require(value == expected, 'Candidate exact authority/parent/selection/overlay/evidence differs')
    require(_candidate_document(manifest) == document, 'Candidate manifest churn')
    document['schema'] = CANDIDATE_SCHEMA
    binding = {'schema': 'troop_dds_source_build_candidate_binding/2',
               'contextKind': 'offline-source-build-candidate', 'deployable': False, 'installed': False,
               'gameWrites': False, 'liveAcceptance': False,
               'originalArtBaseline': expected['originalArtBaseline'], 'originalArtBaselineIndexSHA256': ORIGINAL_SHA,
               'installationParent': expected['installationParent'], 'candidateStackContext': document,
               'authorization': expected['authorization'], 'selectedPaths': expected['selectedPaths'],
               'physicalDependencies': physical, 'effectiveStackSHA256': expected['effectiveStackSHA256'],
               'officialBundle': {'archiveSHA256': policy['archiveSHA256'], 'memberCount': policy['memberCount'],
                                  'signedMemberCount': policy['signedMemberCount'], 'executableMemberCount': len(expected['executableOverlay']),
                                  'SE_SHA256': policy['candidateSE_SHA256']}}
    if 'postDdsParent' in expected:
        binding['postDdsParent'] = expected['postDdsParent']
    return effective, binding


def produce_source_build_candidate(original, installed_root, installed_sha, package_root, authority_files,
                                   output, expected_authorization_sha, game_role='captured-parent-stack', *, post_dds_authority=None):
    """Create one fresh selection document from real files; no stack/art copying or fake capture state."""
    output = canonical(output)
    require(not output.exists(), 'Fresh candidate manifest output required')
    value, _, _, _ = _candidate_material(original, installed_root, installed_sha, package_root,
                                          authority_files, expected_authorization_sha, game_role, post_dds_authority)
    roots = (canonical(original), canonical(installed_root), canonical(package_root),
             canonical(value['selectedPaths']['gamePath']))
    require(all(not output.is_relative_to(root) for root in roots), 'Candidate output overlaps selected source')
    output.parent.mkdir(parents=True, exist_ok=True)
    no_reparse(output)
    with output.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(value, indent=2, allow_nan=False) + '\n')
    return validate_source_build_candidate(original, installed_root, installed_sha, output, sha(output),
                                            expected_authorization_sha)
