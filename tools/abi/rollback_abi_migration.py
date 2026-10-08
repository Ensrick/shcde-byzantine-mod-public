"""Roll back one install_abi_migration.py install from its receipt.

    py -3 tools/abi/rollback_abi_migration.py --receipt runtime/abi/receipts/<stamp>.json [--dry-run]

Restores each plugin file from the install's backup in BepInEx/plugins_archive/, but only while the
game is closed and only for files still byte-identical to what that install wrote (a later install
by anyone else is never overwritten). Nothing is deleted: the migrated file is kept next to the
backup as <name>.rolled-back.
"""
import argparse, datetime, hashlib, json, os, shutil, subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()


def game_closed():
    p = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command',
                        "@(Get-Process | Where-Object { $_.ProcessName -match '(?i)^(SHCDE|Stronghold.*Crusader)' } | "
                        "Select-Object -ExpandProperty ProcessName) -join ','"], capture_output=True, text=True)
    if p.returncode != 0 or p.stdout.strip():
        raise SystemExit('REFUSED: the game is running or the process query failed. Nothing was changed.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--receipt', required=True)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    rec = json.loads((REPO / a.receipt).read_text(encoding='utf-8')) if not Path(a.receipt).is_absolute() else json.loads(Path(a.receipt).read_text(encoding='utf-8'))
    game = Path(rec['game'])
    backup = game / rec['backup']
    game_closed()
    for item in rec['items']:
        target = game / item['target']
        if sha(target) != item['installedSha256'].upper():
            raise SystemExit(f"REFUSED: {item['target']} changed after this install (now {sha(target)[:16]}); not overwriting someone else's work.")
        if sha(backup / item['target']) != item['inputSha256'].upper():
            raise SystemExit(f"REFUSED: backup copy of {item['target']} does not match the recorded original.")
    for nf in rec.get('newFiles', []):
        if sha(game / nf['target']) != nf['sha256'].upper():
            raise SystemExit(f"REFUSED: new file {nf['target']} changed after this install; not moving someone else's work.")
    if a.dry_run:
        print('DRY RUN: rollback preconditions pass for ' + ', '.join([i['target'] for i in rec['items']] + [n['target'] for n in rec.get('newFiles', [])]))
        return
    for nf in rec.get('newFiles', []):
        dest = backup / 'removed-new-files' / nf['target']
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(game / nf['target']), str(dest))
        print('moved out ' + nf['target'])
    for item in rec['items']:
        target = game / item['target']
        shutil.copy2(target, backup / (item['target'].replace('/', '__') + '.rolled-back'))
        tmp = target.with_name(target.name + '.abi-rollback')
        shutil.copy2(backup / item['target'], tmp)
        os.replace(tmp, target)
        if sha(target) != item['inputSha256'].upper():
            raise SystemExit('FAILED: restored hash mismatch for ' + item['target'])
        print('restored ' + item['target'])
    note = backup / ('rolled-back-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '.txt')
    note.write_text('Rolled back with tools/abi/rollback_abi_migration.py\n', encoding='utf-8')
    print('ROLLED BACK ' + str(len(rec['items'])) + ' file(s); game files now match the pre-migration originals.')


if __name__ == '__main__':
    main()
