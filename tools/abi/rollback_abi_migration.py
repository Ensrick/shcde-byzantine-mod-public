"""Locked exact rollback, including art upgrades, protected files and native ABI.
Candidate files are archived, never deleted. Legacy upgrade receipts lacking
original hashes are refused rather than guessed. No game launch or UI input.
"""
import argparse,datetime,hashlib,json,os,shutil
from pathlib import Path
from install_abi_migration import (REPO,game_closed,no_other_installer,tools_commit,
    built,inventory,broken_set,run,install_lock)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()

def check_rows(game,backup,rows):
    plugins=(game/'BepInEx/plugins').resolve()
    for row in rows:
        target=game/row['target'];old=backup/row['target']
        if not target.resolve().is_relative_to(plugins):raise SystemExit('REFUSED: target outside plugins')
        if not target.exists() or sha(target)!=row['current']:raise SystemExit('REFUSED: target changed: '+row['target'])
        if row['original']:
            if not old.exists() or sha(old)!=row['original']:raise SystemExit('REFUSED: backup differs: '+row['target'])
        elif old.exists():raise SystemExit('REFUSED: older upgrade receipt lacks original hash: '+row['target'])

def atomic_copy(source,target,suffix):
    tmp=target.with_name(target.name+suffix);shutil.copy2(source,tmp);os.replace(tmp,target)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--receipt',required=True);ap.add_argument('--dry-run',action='store_true');a=ap.parse_args()
    path=Path(a.receipt)
    if not path.is_absolute():path=REPO/path
    rec=json.loads(path.read_text(encoding='utf-8'));game=Path(rec['game']).resolve();backup=(game/rec['backup']).resolve()
    if not backup.is_relative_to((game/'BepInEx/plugins_archive').resolve()):raise SystemExit('REFUSED: backup outside archive')
    rows=[{'target':i['target'],'current':i['installedSha256'].upper(),'original':i['inputSha256'].upper()} for i in rec['items']]
    rows += [{'target':i['target'],'current':i['sha256'].upper(),'original':(i.get('inputSha256') or '').upper()} for i in rec.get('newFiles',[])]
    if not rows or len({r['target'] for r in rows})!=len(rows):raise SystemExit('REFUSED: empty or duplicate targets')
    game_closed();no_other_installer();check_rows(game,backup,rows);commit=tools_commit()
    if a.dry_run:print('DRY RUN: exact rollback preconditions pass for',len(rows),'files');return
    abicheck=built('AbiCheck');stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    token=install_lock.acquire(str(game),'rollback '+stamp,str(path))
    if token is None:raise SystemExit('REFUSED: another session holds the game install lock')
    moved=backup/('rolled-back-files-'+stamp);done=[]
    try:
        game_closed();no_other_installer();check_rows(game,backup,rows)
        skip={r['target'] for r in rows};protected=inventory(game,skip)
        game_closed();no_other_installer();check_rows(game,backup,rows)
        try:
            for row in rows:
                target=game/row['target'];kept=moved/row['target'];kept.parent.mkdir(parents=True,exist_ok=True)
                shutil.move(str(target),str(kept));done.append(row)
                if sha(kept)!=row['current']:raise RuntimeError('preserved candidate hash mismatch')
                if row['original']:
                    atomic_copy(backup/row['target'],target,'.abi-rollback')
                    if sha(target)!=row['original']:raise RuntimeError('restored hash mismatch')
            if inventory(game,skip)!=protected:raise RuntimeError('unrelated plugin/config files changed')
            if broken_set(abicheck,game,backup/('rollback-abi-'+stamp+'.json')):raise RuntimeError('whole-install ABI not clean')
            full=run(['dotnet',str(abicheck),'--game',str(game),'--native','--quiet'])
            if full.returncode!=0:raise RuntimeError('final ABI check failed')
        except Exception as error:
            for row in reversed(done):
                atomic_copy(moved/row['target'],game/row['target'],'.abi-undo-rollback')
                if sha(game/row['target'])!=row['current']:raise RuntimeError('could not restore installed candidate')
            raise SystemExit('FAILED rollback; restored installed candidate: '+str(error))
        result={'schema':'abi-rollback/2','receipt':str(path),'toolsCommit':commit,
            'restored':sum(bool(r['original']) for r in rows),'removedNew':sum(not r['original'] for r in rows),
            'protectedFiles':len(protected),'abicheck':full.stdout.strip().splitlines()[-1],
            'gameStarted':False,'preservedCandidate':moved.relative_to(game).as_posix()}
        note=backup/('rollback-'+stamp+'.json');note.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        install_lock.journal(str(game),{'session':'rollback '+stamp,'action':'rollback','summary':'restored receipt '+str(path),'receipt':str(note),'abicheck':result['abicheck']})
        print('ROLLED BACK',len(rows),'files;',result['abicheck'])
    finally:install_lock.release(str(game),token)

if __name__=='__main__':main()
