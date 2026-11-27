"""Install an official APIShared release package into the shared game, or roll it back.

    py -3 tools/dependencies/update_apishared.py install  --game <game> --zip <APIShared-vX.zip> --sha256 <hex> [--dry-run]
    py -3 tools/dependencies/update_apishared.py rollback --game <game> --receipt <receipt.json>

APIShared (Serpens66 and Ensrick, https://github.com/SHCDE-APIShared/APIShared) is a shared dependency
like the Script Extender: update it only with the author's go for that version (CONVENTIONS.md 4a).
Before running: check every installed consumer binds against the candidate (AbiCheck with the
candidate in a throwaway binding set), and run the silent G0 launch afterwards.

The package's own layout is installed unchanged: BepInEx/plugins/APIShared_Serp/** (replaced as a
whole folder), BepInEx/patchers/APIShared.DependencyBootstrap.dll and BepInEx/tools/** (added or
replaced). Refuses unless: the game is closed; no other installer runs; the ZIP hash matches; every
entry is under BepInEx/{plugins/APIShared_Serp,patchers,tools}/ with no path escape; the package's
dependency-bootstrap-pair.json hashes match its DLLs. The previous APIShared folder and any replaced
file move to BepInEx/plugins_archive/apishared-<stamp>/ (nothing deleted); the config
BepInEx/config/APIShared_Serp.cfg stays in place and a copy is kept with the backup. Every installed
file is re-hashed against the ZIP, every other plugin/config file must be unchanged, AbiCheck runs over
the whole install, the change is journaled under the install lock, and a receipt is written to
runtime/dependencies/apishared/<stamp>.json (commit it). No game launch.
"""
import argparse, datetime, hashlib, json, os, shutil, subprocess, sys, zipfile
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'tools' / 'abi'))
sys.path.insert(0, str(REPO / 'tools' / 'game_install'))
import install_abi_migration as guarded  # noqa: E402  (game_closed, no_other_installer)
import install_lock  # noqa: E402

RECEIPTS = REPO / 'runtime' / 'dependencies' / 'apishared'
ABICHECK = REPO / 'tools' / 'abi' / 'AbiCheck' / 'bin' / 'Release' / 'net9.0' / 'AbiCheck.dll'
PLUGIN = 'BepInEx/plugins/APIShared_Serp/'
ALLOWED = (PLUGIN, 'BepInEx/patchers/APIShared.DependencyBootstrap.dll', 'BepInEx/tools/')


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest().upper()


def sha(path):
    return sha_bytes(Path(path).read_bytes())


def tree(root):
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(Path(root).rglob('*')) if p.is_file()} if Path(root).exists() else {}


def watched(game, skip_prefixes):
    rows = {}
    for top in ('BepInEx/plugins', 'BepInEx/config', 'BepInEx/patchers'):
        for p in sorted((game / top).rglob('*')):
            rel = p.relative_to(game).as_posix()
            if p.is_file() and not rel.endswith('.log') and not any(rel.startswith(s) for s in skip_prefixes):
                rows[rel] = sha(p)
    return rows


def abicheck(game):
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false', DOTNET_GENERATE_ASPNET_CERTIFICATE='false', DOTNET_NOLOGO='1')
    p = subprocess.run(['dotnet', str(ABICHECK), '--game', str(game), '--native'], capture_output=True,
                       text=True, encoding='utf-8', errors='replace', env=env)
    lines = [l for l in p.stdout.splitlines() if l.startswith(('PASS:', 'FAIL', 'BROKEN'))]
    return p.returncode, (lines[-1] if lines else 'no summary line; exit ' + str(p.returncode))


def read_package(zip_path, expected):
    raw = Path(zip_path).read_bytes()
    if sha_bytes(raw) != expected.upper():
        raise SystemExit('REFUSED: package SHA-256 differs from --sha256; nothing changed')
    z = zipfile.ZipFile(zip_path)
    entries = {}
    for info in z.infolist():
        if info.is_dir():
            continue
        name = PurePosixPath(info.filename)
        if name.is_absolute() or '..' in name.parts or '\\' in info.filename or not info.filename.startswith(ALLOWED):
            raise SystemExit('REFUSED: unexpected package path ' + info.filename)
        entries[info.filename] = z.read(info)
    pair = json.loads(entries[PLUGIN + 'dependency-bootstrap-pair.json'].decode('utf-8-sig'))
    if (sha_bytes(entries[PLUGIN + 'APIShared.dll']) != pair['RuntimeSHA256'].upper() or
            sha_bytes(entries['BepInEx/patchers/APIShared.DependencyBootstrap.dll']) != pair['BootstrapSHA256'].upper() or
            sha_bytes(entries[PLUGIN + 'APIShared.Content.dll']) != pair['ContentSHA256'].upper()):
        raise SystemExit('REFUSED: dependency-bootstrap-pair.json does not match the package DLLs')
    info = json.loads(entries[PLUGIN + 'info.json'].decode('utf-8-sig'))
    return entries, info['Version'], pair


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    i = sub.add_parser('install')
    i.add_argument('--game', type=Path, required=True)
    i.add_argument('--zip', type=Path, required=True)
    i.add_argument('--sha256', required=True)
    i.add_argument('--dry-run', action='store_true')
    r = sub.add_parser('rollback')
    r.add_argument('--game', type=Path, required=True)
    r.add_argument('--receipt', type=Path, required=True)
    args = ap.parse_args()
    game = args.game.resolve()
    guarded.game_closed()
    guarded.no_other_installer()
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    archive = game / 'BepInEx' / 'plugins_archive' / ('apishared-' + args.cmd + '-' + stamp)
    plugin_dir = game / PLUGIN
    if args.cmd == 'install':
        entries, version, pair = read_package(args.zip, args.sha256)
        old_info = json.loads((plugin_dir / 'info.json').read_text(encoding='utf-8-sig')) if (plugin_dir / 'info.json').exists() else {}
        replaced = [n for n in entries if not n.startswith(PLUGIN) and (game / n).exists()]
        print('plan: APIShared', old_info.get('Version'), '->', version, '|', len(entries), 'package files |',
              len(tree(plugin_dir)), 'old plugin files and', len(replaced), 'replaced files to', archive)
        if args.dry_run:
            return
    else:
        receipt = json.loads(args.receipt.read_text(encoding='utf-8'))
        if receipt.get('schema') != 'apishared_install/1' or receipt.get('action') != 'install':
            raise SystemExit('REFUSED: not an APIShared install receipt')
        entries = None
    token = install_lock.acquire(game, 'update_apishared ' + args.cmd + ' ' + stamp, args.cmd + ' APIShared package', minutes=15)
    if token is None:
        raise SystemExit('REFUSED: install lock is held by another session; nothing changed')
    try:
        skip = [PLUGIN, 'BepInEx/patchers/APIShared.DependencyBootstrap.dll']
        before = watched(game, skip)
        archive.mkdir(parents=True, exist_ok=False)
        cfg = game / 'BepInEx/config/APIShared_Serp.cfg'
        if cfg.exists():
            shutil.copy2(cfg, archive / 'APIShared_Serp.cfg')
        if args.cmd == 'install':
            moved_old = tree(plugin_dir)
            if plugin_dir.exists():
                shutil.move(str(plugin_dir), str(archive / 'APIShared_Serp'))
                if tree(archive / 'APIShared_Serp') != moved_old:
                    raise SystemExit('FAILED: archived APIShared folder differs; inspect ' + str(archive))
            for name in entries:
                if not name.startswith(PLUGIN) and (game / name).exists():
                    dest = archive / 'replaced' / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(game / name), str(dest))
            for name, data in entries.items():
                target = game / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            bad = [n for n, d in entries.items() if sha(game / n) != sha_bytes(d)]
            if bad:
                raise SystemExit('FAILED: installed bytes differ from the package: ' + ', '.join(bad[:5]))
            files = {n: sha_bytes(d) for n, d in entries.items()}
        else:
            src = Path(receipt['archive'])
            if not (src / 'APIShared_Serp').is_dir():
                raise SystemExit('REFUSED: archived APIShared folder missing in ' + str(src))
            current = {n: sha(game / n) for n in receipt['files'] if (game / n).exists()}
            if current != receipt['files']:
                raise SystemExit('REFUSED: installed APIShared files changed since the install; inspect first')
            for n in receipt['files']:
                if not n.startswith(PLUGIN):
                    dest = archive / 'removed' / n
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(game / n), str(dest))
            shutil.move(str(plugin_dir), str(archive / 'APIShared_Serp'))
            shutil.copytree(src / 'APIShared_Serp', plugin_dir)
            if (src / 'replaced').exists():
                for p in (src / 'replaced').rglob('*'):
                    if p.is_file():
                        t = game / p.relative_to(src / 'replaced')
                        t.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, t)
            files = {PLUGIN + k: v for k, v in tree(plugin_dir).items()}
            moved_old = None
        after = watched(game, skip)
        if after != before:
            changed = sorted(set(before.items()) ^ set(after.items()))[:10]
            raise SystemExit('FAILED: other plugin/config files changed: ' + str(changed))
        code, abi = abicheck(game)
        RECEIPTS.mkdir(parents=True, exist_ok=True)
        rec = RECEIPTS / (stamp + '-' + args.cmd + '.json')
        body = {'schema': 'apishared_install/1', 'action': args.cmd, 'at': datetime.datetime.now().astimezone().isoformat(),
                'archive': str(archive), 'files': files, 'previousPluginFiles': moved_old,
                'otherPluginConfigPatcherFilesUnchanged': len(before), 'abicheck': abi, 'abicheckExit': code, 'gameStarted': False}
        if args.cmd == 'install':
            body.update({'package': str(args.zip), 'packageSha256': args.sha256.upper(), 'version': version, 'pair': pair,
                         'rollback': 'py -3 tools/dependencies/update_apishared.py rollback --game <game> --receipt ' + rec.relative_to(REPO).as_posix()})
        rec.write_text(json.dumps(body, indent=2) + '\n', encoding='utf-8', newline='\n')
        install_lock.journal(game, {'session': 'update_apishared ' + args.cmd + ' ' + stamp, 'action': 'change',
                                    'summary': args.cmd + ' APIShared ' + (body.get('version') or 'previous') + ' (' + str(len(files)) +
                                    ' files, hashes verified; previous files in ' + str(archive) + ')',
                                    'receipt': str(rec), 'abicheck': abi})
        print(args.cmd.upper(), 'APIShared', body.get('version', '(restored)'), '| AbiCheck:', abi, '| receipt:', rec)
        if code != 0:
            raise SystemExit('AbiCheck failed after the change; roll back before handing the game back')
    finally:
        if not install_lock.release(game, token):
            print('WARNING: install lock release refused; inspect BepInEx lock state', file=sys.stderr)


if __name__ == '__main__':
    main()
