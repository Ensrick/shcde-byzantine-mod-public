"""One locked, baseline-pinned three-plugin transaction; unchanged atlas and dependencies."""
import argparse,datetime,hashlib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r78')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source_sha=lambda p:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
def load(p):
    spec=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def run(cmd,log):
    p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True);log.write_text(p.stdout+p.stderr,encoding='utf-8')
    assert p.returncode==0,log.read_text(errors='replace')[-2200:];return p.stdout
def closed():
    p=subprocess.run(['pwsh','-NoProfile','-Command',"@(Get-Process | Where-Object { $_.ProcessName -match '(?i)^(SHCDE|Stronghold.*Crusader)' } | Select-Object -ExpandProperty ProcessName) | ConvertTo-Json -Compress"],capture_output=True,text=True)
    assert p.returncode==0 and not p.stdout.strip(),'Game running; installation refuses without terminating it'
def assert_committed_recipe(repo,here,commit):
    for name in ['install.py','dependencies.py']:
        committed=subprocess.check_output(['git','show',commit+':art/sentinel/game_ready_r78/'+name],cwd=repo)
        checkout=(here/name).read_bytes()
        # Git's text checkout may convert LF to CRLF on Windows. Only this
        # conversion is accepted; every other byte remains a committed-source pin.
        assert committed.replace(b'\r\n',b'\n')==checkout.replace(b'\r\n',b'\n'),'Installer not committed: '+name

def install(plan,dry,lock):
    assert plan.get('promotable') is True,'Offline candidate is unpromotable; supported dependency update and fresh rebuild required'
    game=Path(plan['game']);build=Path(plan['build']);rows=plan['rows'];record=REPO/'runtime/units/installed.json'
    roster_record=REPO/'runtime/roster-balance/installed.json'
    deps=load(HERE/'dependencies.py')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()
    assert_committed_recipe(REPO,HERE,commit)
    for k,v in plan['tool_hashes'].items():assert sha(Path(plan[k]))==v,'Build tool changed'
    def pins():
        assert sha(record)==plan['baseline_receipt_sha256'],'Installed units source advanced'
        assert sha(roster_record)==plan['baseline_roster_receipt_sha256'],'Roster source receipt advanced'
        for row in rows:
            assert sha(Path(row['target']))==row['before_sha256'],'Installed companion advanced'
            assert sha(Path(row['candidate']))==row['sha256'],'Candidate bytes changed'
        assert sha(game/'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer/manifest.json')==plan['atlas_sha256']
        deps.pinned(game,plan['dependency_inventory'])
    pins();closed()
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S');runroot=ROOT/(('stage_' if dry else 'install_')+stamp);runroot.mkdir(exist_ok=False)
    run(['pwsh','-NoProfile','-File',plan['dependency_checker'],'-GamePath',game,'-OutputPath',runroot/'currency.json'],runroot/'currency.log')
    run(['pwsh','-NoProfile','-File',plan['stack_checker'],'-GamePath',game,'-OutputPath',runroot/'stack.json'],runroot/'stack.log')
    assert read(runroot/'currency.json')['passed'] and read(runroot/'stack.json')['passed'];deps.pinned(game,plan['dependency_inventory'])
    stage=runroot/'stage';shutil.copytree(game/'BepInEx/plugins/ByzantineUnits',stage)
    for row in rows[:2]:shutil.copy2(row['candidate'],stage/Path(row['target']).name)
    for other in ['ByzantineRosterBalance','StrongholdStaticPreview']:
        d=runroot/other;shutil.copytree(game/'BepInEx/plugins'/other,d)
        for row in rows:
            if Path(row['target']).parent.name==other:shutil.copy2(row['candidate'],d/Path(row['target']).name)
    production=run(['dotnet',plan['production'],game,plan['units'],stage/'units','installed'],runroot/'production_staged.log')
    assert 'ALL CHECKS PASSED' in production
    candidate_abi=read(build/'abi_candidate.json');assert candidate_abi['Summary']['Broken']==0
    run(['dotnet',plan['checker'],'values',game,stage/'ByzantineUnits.dll',runroot/'ByzantineRosterBalance/ByzantineRosterBalance.dll',runroot/'StrongholdStaticPreview/StrongholdStaticPreview.dll'],runroot/'values_staged.log')
    run(['dotnet',plan['checker'],'sequence',game,stage/'ByzantineUnits.dll',runroot/'sequence_staged.json'],runroot/'sequence_staged.log')
    if dry:
        result=dict(status='STAGED',sourceCommit=plan['source_commit'],installed=False,sequence=read(runroot/'sequence_staged.json'),abi=candidate_abi['Summary'],liveAcceptance='pending author')
        write(ROOT/'staging_receipt.json',result);print('PASS staging; game files unchanged');return
    # Freeze every plugin/config byte except these six explicitly owned files.
    owned={Path(row['target']).resolve() for row in rows}
    def protected():
        return {p.relative_to(game).as_posix():sha(p) for folder in ['BepInEx/plugins','BepInEx/config'] for p in (game/folder).rglob('*') if p.is_file() and p.resolve() not in owned}
    saved=protected();pins();closed()
    backup=REPO/'runtime/units/backups'/('sentinel-r78-'+stamp);backup.mkdir(parents=True,exist_ok=False)
    assert backup.resolve().is_relative_to((REPO/'runtime/units/backups').resolve())
    shutil.copy2(record,backup/'installed.json')
    shutil.copy2(roster_record,backup/'roster-installed.json')
    for i,row in enumerate(rows):shutil.copy2(row['target'],backup/(str(i)+'_'+Path(row['target']).name))
    changed=False
    try:
        pins();closed()
        for row in rows:
            closed();changed=True;shutil.copy2(row['candidate'],row['target']);assert sha(Path(row['target']))==row['sha256']
        assert protected()==saved,'Unowned plugin/config bytes changed';deps.pinned(game,plan['dependency_inventory'])
        post=run(['dotnet',plan['production'],game,plan['units'],game/'BepInEx/plugins/ByzantineUnits/units','installed'],runroot/'production_installed.log')
        assert 'ALL CHECKS PASSED' in post
        abi=run(['dotnet',plan['abi'],'--game',game,'--native','--quiet','--json',runroot/'abi_installed.json'],runroot/'abi_installed.log')
        assert read(runroot/'abi_installed.json')['Summary']['Broken']==0
        run(['dotnet',plan['checker'],'values',game,rows[0]['target'],rows[2]['target'],rows[4]['target']],runroot/'values_installed.log')
        run(['dotnet',plan['checker'],'sequence',game,rows[0]['target'],runroot/'sequence_installed.json'],runroot/'sequence_installed.log')
        receipt=read(record);at=datetime.datetime.now().astimezone().isoformat()
        for row in rows[:2]:
            target=Path(row['target']);relative=target.relative_to(game/'BepInEx/plugins/ByzantineUnits').as_posix().replace('/','\\')
            matches=[f for f in receipt['files'] if f['path'].replace('\\','/').lower()==relative.replace('\\','/').lower()]
            assert len(matches)==1;matches[0].update(sha256=row['sha256'].upper(),bytes=target.stat().st_size)
        receipt.update(version='0.1.58',scriptExtender=plan['currency']['installedVersion'].rsplit('.',1)[0],sourceCommit=plan['source_commit'],installedAt=at,buildFolder=plan['build_folder'],builtFrom='Committed R78 retained-image handoff delta over exact0.1.57; exact deployed companion-table patch recipe; atlas and unrelated logic unchanged')
        result=dict(status='INSTALLED',version='0.1.58',sourceCommit=plan['source_commit'],installerCommit=commit,installedAt=at,files=rows,backup=backup.relative_to(REPO).as_posix(),protectedFiles=len(saved),protectedPreserved=True,atlasUnchanged=True,dependencyInventory=plan['dependency_inventory'],abi=read(runroot/'abi_installed.json')['Summary'],abiPassLine=abi.strip().splitlines()[-1],sequence=read(runroot/'sequence_installed.json'),stats=dict(hp=17000,lightMelee=16,heavyMelee=14,gold=20,bow=1,leather=1,movement='walk at live Crossbowman base'),liveAcceptance='pending author',gameStarted=False,logsFolder=str(runroot))
        receipt.setdefault('sentinelUpdates',[]).append(result)
        balance=read(roster_record)
        balance.update(version='0.1.4',installedAt=at,rosterDllSha256=rows[2]['sha256'],sourceCommit=plan['source_commit'],builtFrom='Committed R78 guarded Sentinel profile-table delta over exact installed0.1.3; other algorithms unchanged')
        balance['hp']['sentinel']=17000
        balance['baselineSourceInputs']=balance.pop('sourceInputs',[])
        patch_source=Path(plan['build'])/'delta/art/sentinel/game_ready_r78/checks/Program.cs'
        balance['sourceInputs']=[dict(path=str(patch_source),sha256=sha(patch_source),role='committed exact baseline DLL table-patch recipe')]
        balance['baselineAssemblySha256']=rows[2]['before_sha256']
        for f in balance['files']:
            for row in rows[2:4]:
                if Path(f['path']).name.lower()==Path(row['target']).name.lower():f['sha256']=row['sha256']
        balance.setdefault('sentinelUpdates',[]).append(result)
        write(roster_record,balance)
        write(record,receipt);write(ROOT/'install_receipt.json',result);write(HERE/'install_receipt.json',result)
        # Separate current companion receipts; historical ABI and recruitment receipts stay immutable.
        write(REPO/'runtime/roster-balance/sentinel-r78-installed.json',result)
        lock.journal(str(game),dict(session='Sol Sentinel R78',action='change',summary='Installed .58 native retained-image handoffs and Sentinel20-gold/bow/leather/17000HP/16-14 melee; six files only; atlas/dependencies/other units preserved',receipt='art/sentinel/game_ready_r78/install_receipt.json',abicheck=result['abiPassLine']))
        print('INSTALLED Sentinel0.1.58; all three plugins link; live acceptance pending author')
    except BaseException as e:
        if changed:
            closed()
            for i,row in enumerate(rows):shutil.copy2(backup/(str(i)+'_'+Path(row['target']).name),row['target'])
            shutil.copy2(backup/'installed.json',record)
            shutil.copy2(backup/'roster-installed.json',roster_record)
            run(['dotnet',plan['abi'],'--game',game,'--native','--quiet'],runroot/'abi_rollback.log')
            lock.journal(str(game),dict(session='Sol Sentinel R78',action='rollback',summary='Restored six baseline files and receipt after failed R78 install',receipt=str(runroot)))
        failure=dict(status='ROLLED_BACK' if changed else 'REFUSED',error=str(e),rolledBack=changed,backup=str(backup),gameStarted=False,liveAcceptance='OPEN')
        write(ROOT/'failure.json',failure)
        # A metadata/journal failure after post-write checks must not leave a
        # misleading current success receipt beside the restored game bytes.
        if changed:
            for p in [ROOT/'install_receipt.json',HERE/'install_receipt.json',REPO/'runtime/roster-balance/sentinel-r78-installed.json']:
                if p.exists():write(p,failure)
        raise
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--dry-run',action='store_true');args=ap.parse_args()
    plan=read(ROOT/'build_plan.json')
    assert plan.get('promotable') is True,'Offline candidate is unpromotable; fresh current dependency rebuild required; no game files changed'
    fixtures=Path(plan['installer_fixtures']);assert sha(fixtures)==plan['installer_fixtures_sha256']
    evidence=read(fixtures)
    assert evidence['source_installer_sha256']==source_sha(HERE/'install.py') and evidence['actual_transaction']
    assert evidence.get('source_sha_normalization')=='Git LF text'
    assert evidence.get('git_source_guard')==dict(actualGit=True,lfAccepted=True,crlfAccepted=True,materialChangeRejected=True,gameWritten=False),'Real Git committed-source guard not verified'
    expected={'success','failure_post_abi','failure_journal','refuse_running_game','refuse_advanced_owner'}|{'failure_copy_'+str(i) for i in range(1,7)}
    assert {c['name'] for c in evidence['cases']}==expected and all(c['passed'] for c in evidence['cases'])
    assert sha(Path(plan['lock_api']))==plan['tool_hashes']['lock_api'];lock=load(Path(plan['lock_api']))
    if args.dry_run:install(plan,True,lock);return
    token=lock.acquire(plan['game'],'Sol Sentinel R78','Sentinel archery handoffs and authorized recruitment/combat change',minutes=30)
    if token is None:raise SystemExit(3)
    try:install(plan,False,lock)
    finally:assert lock.release(plan['game'],token)
if __name__=='__main__':main()
