"""Retire an installed plugin folder or loose plugin DLL without deleting it, or restore a retired one.

    py -3 tools/game_install/retire_plugin.py retire  --game <game> --plugin <folder> --reason "<why>" [--dry-run]
    py -3 tools/game_install/retire_plugin.py restore --game <game> --receipt <receipt.json>

Use this when an installed plugin must stop loading but its bytes must stay available, for example
a build that refuses at every startup (CONVENTIONS.md section 4: rollback path, never delete).
`retire` moves BepInEx/plugins/<folder> to BepInEx/plugins_archive/<folder>.retired.<stamp>, which
neither BepInEx nor the Script Extender scans. Its config file in BepInEx/config is left in place so
a restore brings back the same settings.

Both commands require the game closed and no other installer, hold the install lock for the whole
write, hash every moved file before and after, require every other plugin and config file to be
unchanged, run AbiCheck over the remaining plugin set, journal the change and write a receipt to
runtime/game_install/retirements/<stamp>.json (commit it). Nothing is deleted.
"""
import argparse
import datetime
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'tools' / 'abi'))
sys.path.insert(0, str(REPO / 'tools' / 'game_install'))
import install_abi_migration as guarded  # noqa: E402  (game_closed, no_other_installer)
import install_lock  # noqa: E402

RECEIPTS = REPO / 'runtime' / 'game_install' / 'retirements'
ABICHECK = REPO / 'tools' / 'abi' / 'AbiCheck' / 'bin' / 'Release' / 'net9.0' / 'AbiCheck.dll'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def tree(root):
    # A loose plugin DLL directly under BepInEx/plugins is a one-entry tree keyed '.'.
    if root.is_file():
        return {'.': sha(root)}
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob('*')) if p.is_file()}


def others(game, skip):
    """Hashes of every plugin and config file outside the folder being moved."""
    rows = {}
    for top in ('BepInEx/plugins', 'BepInEx/config'):
        base = game / top
        for p in sorted(base.rglob('*')):
            if p.is_file() and not (skip and (p == skip or skip in p.parents)) and not p.name.endswith('.log'):
                rows[p.relative_to(game).as_posix()] = sha(p)
    return rows


def abicheck(game):
    env = dict(__import__('os').environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',
               DOTNET_GENERATE_ASPNET_CERTIFICATE='false', DOTNET_NOLOGO='1')
    p = subprocess.run(['dotnet', str(ABICHECK), '--game', str(game), '--native'], capture_output=True,
                       text=True, encoding='utf-8', errors='replace', env=env)
    lines = [l for l in p.stdout.splitlines() if l.startswith(('PASS:', 'FAIL', 'BROKEN'))]
    return p.returncode, (lines[-1] if lines else 'no summary line; exit ' + str(p.returncode))


def move_verified(src, dst):
    before = tree(src)
    if not before:
        raise SystemExit('REFUSED: ' + str(src) + ' has no files')
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        raise SystemExit('REFUSED: destination exists: ' + str(dst))
    shutil.move(str(src), str(dst))
    after = tree(dst)
    if after != before or src.exists():
        raise SystemExit('FAILED: moved tree differs from the original; inspect ' + str(dst) + ' before anything else')
    return before


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('retire')
    r.add_argument('--game', type=Path, required=True)
    r.add_argument('--plugin', required=True, help='folder name, or loose DLL file name, directly under BepInEx/plugins')
    r.add_argument('--reason', required=True)
    r.add_argument('--dry-run', action='store_true')
    s = sub.add_parser('restore')
    s.add_argument('--game', type=Path, required=True)
    s.add_argument('--receipt', type=Path, required=True)
    args = ap.parse_args()
    game = args.game.resolve()
    guarded.game_closed()
    guarded.no_other_installer()
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    if args.cmd == 'retire':
        if '/' in args.plugin or '\\' in args.plugin or args.plugin in ('', '.', '..'):
            raise SystemExit('REFUSED: --plugin is a single folder or file name')
        src = game / 'BepInEx' / 'plugins' / args.plugin
        dst = game / 'BepInEx' / 'plugins_archive' / (args.plugin + '.retired.' + stamp)
        if not src.exists():
            raise SystemExit('REFUSED: not installed: ' + str(src))
        files = tree(src)
        print('plan: move', src, '->', dst, '(' + str(len(files)) + ' files)')
        if args.dry_run:
            return
    else:
        receipt = json.loads(args.receipt.read_text(encoding='utf-8'))
        if receipt.get('schema') != 'plugin_retirement/1' or receipt.get('action') != 'retire':
            raise SystemExit('REFUSED: not a retirement receipt')
        src = Path(receipt['archivedTo'])
        dst = Path(receipt['pluginDir'])
        files = receipt['files']
        if not src.exists() or dst.exists():
            raise SystemExit('REFUSED: archive missing or plugin folder already present')
        if tree(src) != files:
            raise SystemExit('REFUSED: archived files changed since retirement')
    session = 'retire_plugin ' + args.cmd + ' ' + stamp
    token = install_lock.acquire(game, session, args.cmd + ' plugin folder ' + src.name, minutes=15)
    if token is None:
        raise SystemExit('REFUSED: install lock is held by another session (see stderr); nothing changed')
    try:
        before = others(game, src)
        moved = move_verified(src, dst)
        after = others(game, dst)
        if after != before:
            changed = sorted(set(before.items()) ^ set(after.items()))[:10]
            raise SystemExit('FAILED: other plugin/config files changed: ' + str(changed))
        code, abi = abicheck(game)
        RECEIPTS.mkdir(parents=True, exist_ok=True)
        rec = RECEIPTS / (stamp + '-' + args.cmd + '.json')
        body = {'schema': 'plugin_retirement/1', 'action': args.cmd, 'at': datetime.datetime.now().astimezone().isoformat(),
                'pluginDir': str(game / 'BepInEx/plugins' / (src.name if args.cmd == 'retire' else dst.name)),
                'archivedTo': str(dst if args.cmd == 'retire' else src), 'files': moved,
                'otherPluginAndConfigFilesUnchanged': len(before),
                'reason': getattr(args, 'reason', 'restore of ' + str(args.receipt if args.cmd == 'restore' else '')),
                'abicheck': abi, 'abicheckExit': code, 'gameStarted': False,
                'restore': 'py -3 tools/game_install/retire_plugin.py restore --game <game> --receipt ' + rec.relative_to(REPO).as_posix()}
        rec.write_text(json.dumps(body, indent=2) + '\n', encoding='utf-8', newline='\n')
        install_lock.journal(game, {'session': session, 'action': 'change',
                                    'summary': args.cmd + ' ' + src.name + ' -> ' + str(dst) + ' (' + str(len(moved)) +
                                    ' files, hashes verified; reason: ' + body['reason'] + ')',
                                    'receipt': str(rec), 'abicheck': abi})
        print(args.cmd.upper() + 'D', src.name, '->', dst)
        print('AbiCheck:', abi)
        print('receipt:', rec)
        if code != 0:
            raise SystemExit('AbiCheck failed after the move; fix or restore before handing the game back')
    finally:
        if not install_lock.release(game, token):
            print('WARNING: install lock release refused; inspect BepInEx lock state', file=sys.stderr)


if __name__ == '__main__':
    main()
