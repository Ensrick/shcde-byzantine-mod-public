"""Install an official APIShared package with the maintained per-file transaction.

CLI remains: install --game GAME --zip ZIP --sha256 SHA [--dry-run], or
rollback --game GAME --receipt RECEIPT. The author's version go, candidate ABI
gate and subsequent silent launch are still prerequisites. No launch occurs here.

This route supports upgrades/rollbacks of an existing complete package with an
unchanged owned path domain. Initial installs and path additions/removals refuse
before mutation. Unlisted user files and config remain protected, not removed.

New receipts carry every original member hash. A legacy receipt additionally
requires --provenance OLD_OFFICIAL_PROVENANCE --provenance-sha256 PUBLISHED_HASH;
without a trusted complete old-file manifest, rollback refuses before mutation.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tempfile
from types import SimpleNamespace
import zipfile

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'tools' / 'abi'))
sys.path.insert(0, str(REPO / 'tools' / 'game_install'))
import install_abi_migration as guarded  # noqa: E402

install_lock = guarded.install_lock
# Rehearsals on a game copy (rig, fixture) keep their receipts out of the live record:
# apply_dependency_cohort.ps1 sets APISHARED_RECEIPT_DIR for any game path other than the live one.
RECEIPTS = Path(os.environ['APISHARED_RECEIPT_DIR']) if os.environ.get('APISHARED_RECEIPT_DIR') else REPO / 'runtime' / 'dependencies' / 'apishared'
ABICHECK = REPO / 'tools' / 'abi' / 'AbiCheck' / 'bin' / 'Release' / 'net9.0' / 'AbiCheck.dll'
PLUGIN = 'BepInEx/plugins/APIShared_Serp/'
BOOTSTRAP = 'BepInEx/patchers/APIShared.DependencyBootstrap.dll'
PUBLISHER = 'BepInEx/tools/APISharedWorkshopPublisher/'


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest().upper()


def sha(path):
    return sha_bytes(Path(path).read_bytes())


def tree(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob('*')) if p.is_file()} if root.exists() else {}


def package_name(name):
    path = PurePosixPath(name)
    if (path.is_absolute() or '..' in path.parts or '\\' in name or ':' in name
            or name != path.as_posix()
            or not (name.startswith(PLUGIN) or name == BOOTSTRAP or name.startswith(PUBLISHER))):
        raise SystemExit('REFUSED: unexpected package path ' + name)
    return name


def read_package(path, expected):
    raw = Path(path).read_bytes()
    if sha_bytes(raw) != expected.upper():
        raise SystemExit('REFUSED: package SHA-256 differs; nothing changed')
    entries = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = set()
        for item in archive.infolist():
            if item.is_dir():
                continue
            name = package_name(item.filename)
            if name.casefold() in names:
                raise SystemExit('REFUSED: duplicate package path ' + name)
            names.add(name.casefold())
            entries[name] = archive.read(item)
    version, pair = validate_payload(entries)
    return entries, version, pair


def validate_payload(entries):
    """Check the proposed complete restore/install payload before the first game write."""
    pair = json.loads(entries[PLUGIN + 'dependency-bootstrap-pair.json'].decode('utf-8-sig'))
    info = json.loads(entries[PLUGIN + 'info.json'].decode('utf-8-sig'))
    if pair['Version'] != info['Version']:
        raise SystemExit('REFUSED: package version and bootstrap pair differ')
    for name, key in [(PLUGIN + 'APIShared.dll', 'RuntimeSHA256'),
                      (PLUGIN + 'APIShared.Content.dll', 'ContentSHA256'), (BOOTSTRAP, 'BootstrapSHA256')]:
        if sha_bytes(entries[name]) != pair[key].upper():
            raise SystemExit('REFUSED: bootstrap pair does not match package DLLs')
    declared = {}
    for prefix, filename in [(PLUGIN, 'apishared-workshop-files.json'), (PUBLISHER, 'publisher-files.json')]:
        manifest = prefix + filename
        document = json.loads(entries[manifest].decode('utf-8-sig'))
        for row in document['Files']:
            name = package_name(prefix + row['Path'])
            if name in declared:
                raise SystemExit('REFUSED: duplicate payload manifest member')
            declared[name] = row['Sha256'].upper()
        declared[manifest] = sha_bytes(entries[manifest])
    declared[BOOTSTRAP] = pair['BootstrapSHA256'].upper()
    if set(declared) != set(entries) or any(sha_bytes(entries[name]) != digest for name, digest in declared.items()):
        raise SystemExit('REFUSED: proposed package manifest/pair is incomplete or inconsistent')
    return info['Version'], pair


def owned_package(game):
    """Recover only explicitly listed old package members, verifying their hashes.

    The two self manifests and bootstrap are also owned. Other files remain user
    data. Manifest path escapes and incomplete/changed installations refuse.
    """
    rows = {}
    for prefix, filename in [(PLUGIN, 'apishared-workshop-files.json'), (PUBLISHER, 'publisher-files.json')]:
        manifest = game / (prefix + filename)
        document = json.loads(manifest.read_text(encoding='utf-8-sig'))
        for row in document['Files']:
            name = package_name(prefix + row['Path'])
            if name in rows:
                raise SystemExit('REFUSED: duplicate installed package member ' + name)
            rows[name] = row['Sha256'].upper()
        rows[prefix + filename] = sha(manifest)
    pair = json.loads((game / (PLUGIN + 'dependency-bootstrap-pair.json')).read_text(encoding='utf-8-sig'))
    rows[BOOTSTRAP] = pair['BootstrapSHA256'].upper()
    for name, digest in rows.items():
        target = game / name
        if not target.resolve().is_relative_to(game) or not target.is_file() or sha(target) != digest:
            raise SystemExit('REFUSED: incomplete or changed installed package member ' + name)
    return rows


def committed_updater():
    """Check this adapter as well as the shared transaction before acquiring ownership."""
    relative = 'tools/dependencies/update_apishared.py'
    status = guarded.run(['git', '-C', str(REPO), 'status', '--porcelain', '--', relative])
    if status.returncode != 0 or status.stdout.strip():
        raise SystemExit('REFUSED: updater source is uncommitted or Git status failed')
    revision = guarded.run(['git', '-C', str(REPO), 'log', '-1', '--format=%H', '--', relative])
    if revision.returncode != 0 or not revision.stdout.strip():
        raise SystemExit('REFUSED: updater committed source could not be established')
    return revision.stdout.strip()


class PackageTransaction:
    """Own the exact package domain and lock; delegate writes/undo/publication."""

    def __init__(self, game, action, entries, version, metadata):
        self.game, self.action = game, action
        self.entries, self.version, self.metadata = entries, version, metadata
        self.before = owned_package(game)
        if set(self.before) != set(entries):
            raise SystemExit('REFUSED: unsupported package path addition/removal; no file changed')
        self.stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        self.archive = game / 'BepInEx/plugins_archive' / ('apishared-' + action + '-' + self.stamp)
        self.receipt_name = self.stamp + '-' + action
        self.previous_plugin = tree(game / PLUGIN)

    def unchanged(self):
        return all((self.game / name).is_file() and sha(self.game / name) == digest
                   for name, digest in self.before.items())

    def adapt_receipt(self, transaction):
        files = {name: sha_bytes(data) for name, data in self.entries.items()}
        body = {'schema': 'apishared_install/1', 'action': self.action,
                'at': datetime.datetime.now().astimezone().isoformat(), 'game': str(self.game),
                'archive': str(self.archive), 'files': files,
                'previousPluginFiles': self.previous_plugin if self.action == 'install' else None,
                'otherPluginConfigPatcherFilesUnchanged': transaction['otherFilesPreserved'],
                'abicheck': transaction['abicheckAfter'], 'abicheckExit': transaction['abicheckAfterExit'],
                'gameStarted': False, 'transaction': transaction}
        body.update(self.metadata)
        if self.action == 'install':
            receipt = RECEIPTS / (self.receipt_name + '.json')
            body['rollback'] = ('py -3 tools/dependencies/update_apishared.py rollback --game <game> --receipt ' + str(receipt))
        return body

    def run(self):
        # tools_commit also protects the shared transaction implementation.
        commit = guarded.tools_commit()
        self.metadata['updaterCommit'] = committed_updater()
        token = install_lock.acquire(self.game, 'update_apishared ' + self.action + ' ' + self.stamp,
                                     self.action + ' APIShared package', minutes=15)
        if token is None:
            raise SystemExit('REFUSED: install lock held; nothing changed')
        success = False
        try:
            guarded.game_closed()
            guarded.no_other_installer()
            if owned_package(self.game) != self.before:
                raise SystemExit('REFUSED: installed package changed before transaction')
            scratch = REPO / '_work'
            scratch.mkdir(exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='apishared-package-', dir=scratch) as temporary:
                new_files = []
                for index, (name, data) in enumerate(sorted(self.entries.items())):
                    source = Path(temporary) / str(index)
                    source.write_bytes(data)
                    new_files.append({'source': source, 'target': self.game / name,
                                      'row': {'target': name, 'sha256': sha_bytes(data),
                                              'replaces': self.before[name], 'version': self.version}})
                plan = [{'target': row['row']['target'], 'version': {'after': self.version}} for row in new_files]
                result = guarded.install(SimpleNamespace(receipt_dir=str(RECEIPTS)), self.game, [], new_files,
                                         plan, self.receipt_name, self.archive, commit, ABICHECK,
                                         token=token, receipt_adapter=self.adapt_receipt)
                if any(sha(self.game / name) != digest for name, digest in result['files'].items()):
                    raise RuntimeError('committed package readback differs; retain lock and backup')
                success = True
                return result
        finally:
            # Never advertise a mixed cohort as unlocked. A pre-write refusal or
            # verified complete undo can release ownership without a success receipt.
            if success or self.unchanged():
                if not install_lock.release(self.game, token):
                    raise SystemExit('FAILED: install-lock release refused; inspect transaction')
            else:
                print('FAILED: package not restored; install lock retained for recovery: ' + str(self.archive), file=sys.stderr)


def legacy_originals(receipt, provenance, provenance_sha256):
    """An old backup cannot certify itself; require an externally trusted release digest."""
    if provenance is None or not provenance_sha256:
        raise SystemExit('REFUSED: legacy rollback needs --provenance and its published --provenance-sha256')
    raw = Path(provenance).read_bytes()
    if sha_bytes(raw) != provenance_sha256.upper():
        raise SystemExit('REFUSED: old official provenance SHA-256 differs')
    document = json.loads(raw.decode('utf-8-sig'))
    if document.get('PluginGuid') != 'APIShared_Serp':
        raise SystemExit('REFUSED: old provenance belongs to another package')
    rows = {}
    for row in document['Package']['Files']:
        name = package_name(row['Path'])
        if name.casefold() in {key.casefold() for key in rows}:
            raise SystemExit('REFUSED: duplicate old provenance member')
        rows[name] = row['Sha256'].upper()
    if set(rows) != set(receipt['files']):
        raise SystemExit('REFUSED: old provenance has an unsupported or incomplete path domain')
    previous = receipt.get('previousPluginFiles') or {}
    for name, digest in rows.items():
        if name.startswith(PLUGIN) and previous.get(name[len(PLUGIN):], '').upper() != digest:
            raise SystemExit('REFUSED: legacy plugin preimage is unverified: ' + name)
    return rows


def rollback_entries(game, receipt, provenance=None, provenance_sha256=None):
    if receipt.get('schema') != 'apishared_install/1' or receipt.get('action') != 'install':
        raise SystemExit('REFUSED: not an APIShared install receipt')
    archive = Path(receipt['archive']).resolve()
    if not archive.is_relative_to((game / 'BepInEx/plugins_archive').resolve()):
        raise SystemExit('REFUSED: rollback archive is outside game archive')
    entries = {}
    transaction = receipt.get('transaction')
    if transaction:
        rows = transaction['newFiles']
        expected = {r['target']: r.get('inputSha256') for r in rows}
        if len(expected) != len(rows) or set(expected) != set(receipt['files']):
            raise SystemExit('REFUSED: transaction rollback preimage domain is incomplete')
    else:
        expected = legacy_originals(receipt, provenance, provenance_sha256)
    for name, digest in receipt['files'].items():
        package_name(name)
        if not (game / name).is_file() or sha(game / name) != digest.upper():
            raise SystemExit('REFUSED: installed package changed since receipt: ' + name)
        source = (archive / name if transaction else
                  archive / 'APIShared_Serp' / name[len(PLUGIN):] if name.startswith(PLUGIN) else
                  archive / 'replaced' / name)
        if not source.is_file():
            raise SystemExit('REFUSED: unsupported rollback of a newly added member: ' + name)
        data = source.read_bytes()
        if not expected.get(name) or sha_bytes(data) != expected[name].upper():
            raise SystemExit('REFUSED: rollback backup hash differs: ' + name)
        entries[name] = data
    validate_payload(entries)
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    install = sub.add_parser('install')
    install.add_argument('--game', type=Path, required=True)
    install.add_argument('--zip', type=Path, required=True)
    install.add_argument('--sha256', required=True)
    install.add_argument('--dry-run', action='store_true')
    rollback = sub.add_parser('rollback')
    rollback.add_argument('--game', type=Path, required=True)
    rollback.add_argument('--receipt', type=Path, required=True)
    rollback.add_argument('--provenance', type=Path, help='Trusted official original package provenance for legacy receipts')
    rollback.add_argument('--provenance-sha256', help='Published digest of --provenance, obtained separately from the release authority')
    args = parser.parse_args()
    game = args.game.resolve()
    guarded.game_closed()
    guarded.no_other_installer()
    if args.cmd == 'install':
        entries, version, pair = read_package(args.zip, args.sha256)
        metadata = {'package': str(args.zip), 'packageSha256': args.sha256.upper(), 'version': version, 'pair': pair}
    else:
        receipt = json.loads(args.receipt.read_text(encoding='utf-8'))
        entries = rollback_entries(game, receipt, args.provenance, args.provenance_sha256)
        version = json.loads(entries[PLUGIN + 'info.json'].decode('utf-8-sig'))['Version']
        metadata = {'version': version, 'rollbackOf': str(args.receipt)}
        if not receipt.get('transaction'):
            metadata['legacyProvenance'] = {'path': str(args.provenance), 'sha256': args.provenance_sha256.upper()}
    transaction = PackageTransaction(game, args.cmd, entries, version, metadata)
    print('plan: APIShared', args.cmd, version, '|', len(entries), 'existing package members')
    if args.cmd == 'install' and args.dry_run:
        return
    result = transaction.run()
    print(args.cmd.upper(), 'APIShared', version, '| AbiCheck:', result['abicheck'])


if __name__ == '__main__':
    main()
