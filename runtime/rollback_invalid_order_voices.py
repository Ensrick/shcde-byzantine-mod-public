"""Restore this voice bundle's eight prior banks with the shared lock and ABI gates.

Use --dry-run to validate the current eight banks and backup hashes without
changing the game. The legacy ABI rollback engine receives these upgrades as
replacement items, so it restores their prior files rather than removing them.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/game_install'))
import install_lock

def execute(command):
    result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace')
    if result.returncode: raise RuntimeError(result.stdout+result.stderr)
    return result.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game',required=True,type=Path)
    p.add_argument('--dry-run',action='store_true')
    args=p.parse_args()
    game=args.game.resolve()
    receipt=json.loads((ROOT/'runtime/voice_invalid_order_install_2026-10-08.json').read_text())
    rollback={'game':str(game),'backup':receipt['backup'],'newFiles':[],
              'items':[{'target':row['target'],'inputSha256':row['beforeSHA256'],
                        'installedSha256':row['sha256']} for row in receipt['files']]}
    if len(rollback['items'])!=8: raise ValueError('Expected exactly eight bank upgrades')
    for row in rollback['items']:
        if not (game/row['target']).resolve().is_relative_to(game/'BepInEx/plugins'):
            raise ValueError('Rollback target outside installed plugins')
    with tempfile.TemporaryDirectory(prefix='byzantine-voice-rollback-') as tmp:
        private=Path(tmp)/'rollback.json'
        private.write_text(json.dumps(rollback,indent=2),encoding='utf-8')
        command=[sys.executable,str(ROOT/'tools/abi/rollback_abi_migration.py'),'--receipt',str(private)]
        if args.dry_run:
            print(execute(command+['--dry-run']),end='')
            return
        spec=importlib.util.spec_from_file_location('abi_install',ROOT/'tools/abi/install_abi_migration.py')
        guards=importlib.util.module_from_spec(spec); spec.loader.exec_module(guards)
        guards.tools_commit(); guards.game_closed(); guards.no_other_installer()
        token=install_lock.acquire(str(game),'Sol voice-bundle rollback','Restore nine failed-order takes to previous eight banks')
        if token is None: raise RuntimeError('Another session owns the game install lock')
        try:
            abi=ROOT/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
            execute(['dotnet',str(abi),'--game',str(game),'--native','--quiet'])
            before=guards.inventory(game,{r['target'] for r in rollback['items']})
            print(execute(command),end='')
            if guards.inventory(game,{r['target'] for r in rollback['items']})!=before:
                raise RuntimeError('Other plugin/config bytes changed during rollback')
            result=execute(['dotnet',str(abi),'--game',str(game),'--native','--quiet'])
            install_lock.journal(str(game),{'session':'Sol voice-bundle rollback','action':'change',
                'summary':'Restored previous eight voice banks; runtime DLLs/settings preserved',
                'receipt':'runtime/voice_invalid_order_install_2026-10-08.json',
                'abicheck':result.strip().splitlines()[-1]})
        finally:
            install_lock.release(str(game),token)

if __name__=='__main__': main()
