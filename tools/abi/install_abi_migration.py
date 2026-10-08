"""Install AbiMigrate outputs into the game with guards, backup, receipts and rollback.

Incident 2026-10-08 (docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md). Usage:

    py -3 tools/abi/install_abi_migration.py --game <game dir> --bundle <dir> [--dry-run]

<bundle> holds, per plugin, <Name>.dll (the AbiMigrate output) and <Name>.receipt.json (its
receipt). Before anything is written the installer requires: the game closed; no other installer
running; tools/abi committed with no local edits; each installed DLL still byte-identical to the
receipt's input; each migrated DLL identical to the receipt's output; a fresh AbiMigrateVerify PASS
and AbiCheck PASS for every migrated DLL. It then copies each current DLL to
BepInEx/plugins_archive/abi-migration-<stamp>/ (outside plugin scanning; nothing is deleted),
replaces it, re-hashes everything, requires every other plugin and config file unchanged, runs
AbiCheck over the whole plugin set, and writes runtime/abi/receipts/<stamp>.json.
Rollback: py -3 tools/abi/rollback_abi_migration.py --receipt runtime/abi/receipts/<stamp>.json
"""
import argparse, datetime, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / 'tools' / 'abi'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)


def pwsh(script):
    p = run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script])
    if p.returncode != 0:
        raise SystemExit('PowerShell query failed: ' + p.stderr.strip())
    return p.stdout.strip()


def game_closed():
    names = pwsh("@(Get-Process | Where-Object { $_.ProcessName -match '(?i)^(SHCDE|Stronghold.*Crusader)' } | "
                 "Select-Object -ExpandProperty ProcessName) -join ','")
    if names:
        raise SystemExit('REFUSED: the game is running (' + names + '). Nothing was changed; no process was touched.')


def no_other_installer():
    me = os.getpid()
    rows = pwsh("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match '(?i)(install|rollback)[^\\\\/]*\\.(py|ps1)' } | "
                "ForEach-Object { \"$($_.ProcessId)|$($_.ParentProcessId)|$($_.CommandLine)\" }")
    others = []
    for row in filter(None, rows.splitlines()):
        pid, ppid, cmd = row.split('|', 2)
        if int(pid) in (me, os.getppid()) or 'install_abi_migration' in cmd or 'Get-CimInstance' in cmd:
            continue
        others.append(cmd.strip()[:200])
    if others:
        raise SystemExit('REFUSED: another installer appears to be running:\n  ' + '\n  '.join(others))


def tools_commit():
    dirty = run(['git', '-C', str(REPO), 'status', '--porcelain', '--', 'tools/abi']).stdout.strip()
    if dirty:
        raise SystemExit('REFUSED: tools/abi has uncommitted changes; install only from committed tools:\n' + dirty)
    return run(['git', '-C', str(REPO), 'log', '-1', '--format=%H', '--', 'tools/abi']).stdout.strip()


def built(tool):
    dll = TOOLS / tool / 'bin' / 'Release' / 'net9.0' / (tool + '.dll')
    if not dll.exists():
        p = run(['dotnet', 'build', str(TOOLS / tool / (tool + '.csproj')), '-c', 'Release', '-nologo', '-v', 'q'])
        if p.returncode != 0:
            raise SystemExit('build failed for ' + tool + ':\n' + p.stdout[-2000:])
    return dll


def inventory(game, skip):
    out = {}
    for rel in ('BepInEx/plugins', 'BepInEx/config'):
        root = game / rel
        for p in root.rglob('*'):
            if p.is_file():
                r = p.relative_to(game).as_posix()
                if r not in skip:
                    out[r] = sha(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--bundle', required=True)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    game, bundle = Path(a.game).resolve(), Path(a.bundle).resolve()
    plugins = game / 'BepInEx' / 'plugins'
    commit = tools_commit()
    game_closed(); no_other_installer()
    abicheck, verifier = built('AbiCheck'), built('AbiMigrateVerify')

    items = []
    for rec_path in sorted(bundle.glob('*.receipt.json')):
        rec = json.loads(rec_path.read_text(encoding='utf-8'))
        migrated = bundle / (rec_path.name[:-len('.receipt.json')] + '.dll')
        src = Path(rec['input']['path'])
        # The target is the installed plugin file the migration was made from.
        target = src if src.resolve().is_relative_to(plugins) else None
        if target is None:
            raise SystemExit(f'REFUSED: {rec_path.name}: input {src} is not an installed plugin file')
        if sha(target) != rec['input']['sha256'].upper():
            raise SystemExit(f'REFUSED: {target} changed since it was migrated (now {sha(target)[:16]}); re-run AbiMigrate.')
        if sha(migrated) != rec['output']['sha256'].upper():
            raise SystemExit(f'REFUSED: {migrated} does not match its receipt output hash.')
        v = run(['dotnet', str(verifier), str(target), str(migrated), str(game)])
        if v.returncode != 0:
            raise SystemExit(f'REFUSED: AbiMigrateVerify failed for {migrated.name}:\n{v.stdout[-3000:]}')
        c = run(['dotnet', str(abicheck), '--game', str(game), '--plugin', str(migrated), '--quiet'] +
                (['--se-dir', str(plugins / '000shcdese')]))
        if c.returncode != 0:
            raise SystemExit(f'REFUSED: AbiCheck failed for {migrated.name}:\n{c.stdout[-3000:]}')
        items.append({'target': target, 'migrated': migrated, 'receipt': rec, 'receiptFile': rec_path,
                      'verifier': v.stdout.strip().splitlines()[-1], 'abicheck': c.stdout.strip().splitlines()[-1]})
    if not items:
        raise SystemExit('REFUSED: no *.receipt.json in ' + str(bundle))

    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    backup = game / 'BepInEx' / 'plugins_archive' / ('abi-migration-' + stamp)
    plan = [{'target': i['target'].relative_to(game).as_posix(), 'from': i['receipt']['input']['sha256'],
             'to': i['receipt']['output']['sha256'], 'version': i['receipt']['pluginVersion']} for i in items]
    print(json.dumps({'backup': str(backup), 'toolsCommit': commit, 'plan': plan}, indent=2))
    if a.dry_run:
        print('DRY RUN: every precondition passed; nothing was written.')
        return

    skip = {i['target'].relative_to(game).as_posix() for i in items}
    before = inventory(game, skip)
    game_closed(); no_other_installer()
    backup.mkdir(parents=True, exist_ok=False)
    done = []
    try:
        for i in items:
            rel = i['target'].relative_to(game)
            dest = backup / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(i['target'], dest)
            if sha(dest) != i['receipt']['input']['sha256'].upper():
                raise RuntimeError('backup copy mismatch for ' + str(rel))
            tmp = i['target'].with_name(i['target'].name + '.abi-new')
            shutil.copy2(i['migrated'], tmp)
            os.replace(tmp, i['target'])
            done.append(i)
            if sha(i['target']) != i['receipt']['output']['sha256'].upper():
                raise RuntimeError('installed hash mismatch for ' + str(rel))
        after = inventory(game, skip)
        if after != before:
            changed = sorted(set(k for k in before.keys() | after.keys() if before.get(k) != after.get(k)))
            raise RuntimeError('other plugin/config files changed during installation: ' + ', '.join(changed[:20]))
    except Exception as e:
        for i in reversed(done):
            shutil.copy2(backup / i['target'].relative_to(game), i['target'])
        raise SystemExit(f'FAILED and restored the {len(done)} file(s) already replaced: {e}')

    full = run(['dotnet', str(abicheck), '--game', str(game), '--quiet', '--json', str(backup / 'abicheck-after.json')])
    receipt = {
        'schema': 'byzantine_abi_migration_install/1',
        'installedAt': datetime.datetime.now().astimezone().isoformat(),
        'toolsCommit': commit,
        'game': str(game),
        'seVersion': items[0]['receipt']['targetSe']['version'],
        'seSha256': items[0]['receipt']['targetSe']['sha256'],
        'backup': backup.relative_to(game).as_posix(),
        'items': [{'target': i['target'].relative_to(game).as_posix(), 'pluginGuid': i['receipt']['pluginGuid'],
                   'version': i['receipt']['pluginVersion'], 'inputSha256': i['receipt']['input']['sha256'],
                   'installedSha256': i['receipt']['output']['sha256'], 'ruleCounts': i['receipt']['ruleCounts'],
                   'retargetedTypes': i['receipt'].get('retargetedTypes', []), 'addedDependency': i['receipt'].get('addedDependency'),
                   'verifier': i['verifier'], 'abicheck': i['abicheck']} for i in items],
        'otherFilesPreserved': len(before),
        'abicheckAfterExit': full.returncode,
        'abicheckAfter': full.stdout.strip().splitlines()[-1] if full.stdout.strip() else '',
        'gameStarted': False,
        'liveAcceptance': 'pending: the author launches the game; nothing here is in-game verification',
    }
    out = REPO / 'runtime' / 'abi' / 'receipts' / (stamp + '.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(receipt, indent=2) + '\n'
    out.write_text(text, encoding='utf-8')
    (backup / 'receipt.json').write_text(text, encoding='utf-8')
    for i in items:
        shutil.copy2(i['receiptFile'], backup / i['receiptFile'].name)
    print('INSTALLED ' + ', '.join(f"{p['target']} {p['version']['after']}" for p in plan))
    print('AbiCheck over the whole plugin set: ' + receipt['abicheckAfter'])
    print('Receipt: ' + out.relative_to(REPO).as_posix())
    print('Rollback: py -3 tools/abi/rollback_abi_migration.py --receipt ' + out.relative_to(REPO).as_posix())


if __name__ == '__main__':
    main()
