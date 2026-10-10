"""Build/install a hurt-only audio quarantine. Never starts or controls the game."""
import argparse, datetime, hashlib, io, json, re, shutil, subprocess, sys, tarfile
from pathlib import Path

REL = Path('runtime/combat-audio/quarantine')
UPGRADES = {
 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll': 'units',
 'BepInEx/plugins/StrongholdStaticPreview/StrongholdStaticPreview.dll': 'garrison',
}
ARCHIVES = (
 'BepInEx/plugins/ByzantineCombatAudio/BowShots.dat',
 'BepInEx/plugins/ByzantineCombatAudio/ShieldHits.dat',
 'BepInEx/plugins/ByzantineUnits/ArmorOrders.dat',
 'BepInEx/plugins/ByzantinePreview/SpearAudio/SpearImpacts.dat',
)
CONFIG = 'BepInEx/config/ByzantineCombatAudio.cfg'
OWNED = set(UPGRADES) | set(ARCHIVES) | {CONFIG}

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')
def run(cmd, log=None, ok=True):
    p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,encoding='utf-8',errors='replace')
    if log: Path(log).write_text(p.stdout+p.stderr,encoding='utf-8')
    if ok and p.returncode: raise RuntimeError('Command failed: '+str(cmd[0])+'\n'+p.stdout[-1400:]+p.stderr[-1400:])
    return p
def within(root, rel):
    p=(root/rel).resolve()
    if not p.is_relative_to(root.resolve()): raise RuntimeError('Path escapes target root.')
    return p
def source_binding(repo,ref,rel,export):
    # git archive honors checkout EOL attributes. Keep both byte identities;
    # only these textual source inputs may differ by CRLF versus LF.
    if Path(rel).suffix not in ('.cs','.csproj','.py','.md','.json'):raise RuntimeError('Unexpected source input type.')
    blob=subprocess.check_output(['git','-C',str(repo),'show',ref+':'+rel])
    archived=Path(export).read_bytes()
    if b'\0' in blob or b'\0' in archived or blob.replace(b'\r\n',b'\n')!=archived.replace(b'\r\n',b'\n'):
        raise RuntimeError('Committed source differs from archive.')
    return {'blobSHA256':hashlib.sha256(blob).hexdigest(),'exportSHA256':hashlib.sha256(archived).hexdigest()}
def config_bytes(raw):
    # Keep the only requested exception exactly 10%; preserve all other bytes.
    result=raw
    for key,before,after in ((b'BowCustomRotation',b'true',b'false'),(b'SwordImpactCustomPercent',b'50',b'0')):
        pattern=rb'(?m)^('+key+rb'\s*=\s*)'+before+rb'(?=\r?$)'
        result,count=re.subn(pattern,lambda m:m.group(1)+after,result)
        if count!=1: raise RuntimeError('Unexpected baseline config: '+key.decode())
    if not re.search(rb'(?m)^NonfatalMeleeHurtPercent\s*=\s*10\r?$',result): raise RuntimeError('Hurt chance is not 10%; do not guess another value.')
    return result
def inventory(game):
    return {p.relative_to(game).as_posix():sha(p) for rel in ('BepInEx/plugins','BepInEx/config') for p in (game/rel).rglob('*') if p.is_file()}
def require_tools(repo):
    dirty=run(['git','-C',repo,'status','--porcelain','--','tools/abi','tools/game_install','tools/dependencies',str(REL)]).stdout.strip()
    if dirty: raise RuntimeError('Uncommitted deployment tools; commit owned changes first.\n'+dirty)
def currency(repo,game,out):
    run(['pwsh','-NoProfile','-File',repo/'tools/dependencies/check_script_extender.ps1','-GamePath',game,'-OutputPath',out],out.with_suffix('.log'))
    data=json.loads(out.read_text())
    if not data.get('current') or not data.get('passed'): raise RuntimeError('Dependency currency gate failed.')
    return data
def abi(repo,game,out,env=None):
    dll=repo/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
    run(['dotnet','build',repo/'tools/abi/AbiCheck/AbiCheck.csproj','-c','Release','-nologo','-v','q'],out.with_suffix('.build.log'))
    cmd=['dotnet',dll,'--game',game,'--native']
    if env: cmd+=['--env',env]
    p=run(cmd,out)
    line=next((s.strip() for s in p.stdout.splitlines() if s.startswith('PASS:')),None)
    if not line: raise RuntimeError('No whole-install ABI PASS.')
    return line
def modules(repo):
    sys.path.insert(0,str(repo/'tools/abi'));sys.path.insert(0,str(repo/'tools/game_install'))
    import install_abi_migration, install_lock
    return install_abi_migration,install_lock
def verify_artifacts(repo,game,plan,stage):
    if set(plan['files'])!=OWNED: raise RuntimeError('Unexpected write scope.')
    if sha(stage/'ByzantineCombatAudio.cfg')!=plan['files'][CONFIG]['after']: raise RuntimeError('Changed config candidate.')
    tool=stage/'src'/REL/'bin/Release/net9.0/QuarantineTool.dll'
    for target,name in UPGRADES.items():
        row=plan['files'][target];candidate=stage/Path(target).name
        if sha(candidate)!=row['after']:raise RuntimeError('Changed compiled candidate.')
        recipe=stage/'src'/REL/(name+'-recipe.json')
        run(['dotnet',tool,'verify',game,stage/'before'/Path(target).name,candidate,recipe,stage/(name+'-fresh-scope.json')])
    # The compiled patches and archive guards must stay pinned to the same code.
    for rel,expected in plan['sourceFiles'].items():
        if source_binding(repo,plan['sourceCommit'],rel,stage/'src'/rel)!=expected:raise RuntimeError('Frozen source binding mismatch.')
def build(a,repo,game):
    require_tools(repo)
    ref=run(['git','-C',repo,'rev-parse',a.source_ref]).stdout.strip()
    stage=Path(a.out).resolve();stage.mkdir(parents=True,exist_ok=False)
    source=stage/'src';source.mkdir()
    # Binary tar requires byte pipes, separate from the text/log runner.
    content=subprocess.check_output(['git','-C',str(repo),'archive','--format=tar',ref,'--',str(REL)])
    with tarfile.open(fileobj=io.BytesIO(content)) as archive:
        for member in archive.getmembers(): within(source,member.name)
        archive.extractall(source,filter='data')
    baseline=Path(a.baseline).resolve()
    evidence=json.loads((baseline/'evidence.json').read_text());old={r['path']:r for r in evidence['files']}
    if any(not r['stableDuringCopy'] or r['sha256']!=r['copySHA256'] for r in old.values()):raise RuntimeError('Unstable preserved baseline.')
    files={}
    before=stage/'before';before.mkdir()
    toolroot=source/REL;tool=toolroot/'bin/Release/net9.0/QuarantineTool.dll'
    run(['dotnet','build',toolroot/'QuarantineTool.csproj','-c','Release','-nologo','-v','q'],stage/'build.log')
    for target,name in UPGRADES.items():
        original=baseline/target
        if sha(original)!=old[target]['sha256'] or sha(game/target)!=sha(original):raise RuntimeError('Installed baseline changed: '+target)
        captured=before/Path(target).name;shutil.copy2(original,captured)
        candidate=stage/Path(target).name;recipe=toolroot/(name+'-recipe.json')
        run(['dotnet',tool,'patch',game,captured,candidate,recipe,stage/(name+'-scope.json')],stage/(name+'-patch.log'))
        run(['dotnet',tool,'test',game,captured,candidate,recipe,stage/(name+'-mutations.json')],stage/(name+'-tests.log'))
        files[target]={'before':sha(original),'after':sha(candidate),'operation':'upgrade'}
    for target in ARCHIVES:
        if sha(game/target)!=old[target]['sha256']:raise RuntimeError('Sound bank changed: '+target)
        files[target]={'before':old[target]['sha256'],'after':None,'operation':'archive'}
    raw=(baseline/CONFIG).read_bytes();changed=config_bytes(raw)
    (stage/'ByzantineCombatAudio.cfg').write_bytes(changed)
    files[CONFIG]={'before':hashlib.sha256(raw).hexdigest(),'after':hashlib.sha256(changed).hexdigest(),'operation':'config'}
    sourcefiles={p.relative_to(source).as_posix():source_binding(repo,ref,p.relative_to(source).as_posix(),p) for p in toolroot.rglob('*') if p.is_file() and not any(x in ('bin','obj') for x in p.relative_to(toolroot).parts)}
    protected={k:v for k,v in json.loads((baseline/'protected-inventory.json').read_text()).items() if k not in OWNED}
    plan={'schema':'byzantine_audio_quarantine_plan/1','sourceCommit':ref,'files':files,'protected':protected,'sourceFiles':sourcefiles,
      'hurtPercent':10,'voiceClips':179,'baselineLogSHA256':old['BepInEx/LogOutput.log']['sha256']}
    plan['dependencyCurrency']=currency(repo,game,stage/'currency-build.json')
    env=stage/'candidate-env';env.mkdir()
    for target in UPGRADES:shutil.copy2(stage/Path(target).name,env/Path(target).name)
    plan['candidateABI']=abi(repo,game,stage/'abi-candidate.log',env)
    write(stage/'plan.json',plan);verify_artifacts(repo,game,plan,stage)
    print('BUILT committed hurt-only quarantine:',ref,';',plan['candidateABI'])
def install(a,repo,game):
    require_tools(repo);guard,lock=modules(repo)
    guard.game_closed();guard.no_other_installer()
    stage=Path(a.plan).resolve().parent;plan=json.loads(Path(a.plan).read_text())
    verify_artifacts(repo,game,plan,stage)
    current=currency(repo,game,stage/'currency-install.json')
    if current['installedSha256']!=plan['dependencyCurrency']['installedSha256']:raise RuntimeError('Dependency changed since build.')
    abi_before=abi(repo,game,stage/'abi-before.log')
    now=inventory(game)
    for rel,row in plan['files'].items():
        if now.get(rel)!=row['before']:raise RuntimeError('Install baseline changed: '+rel)
    for rel,h in plan['protected'].items():
        if now.get(rel)!=h:raise RuntimeError('Protected input changed since evidence capture: '+rel)
    if a.dry_run:
        print('DRY RUN PASS: two scoped DLLs, four archived SFX banks, bow/sword config off; hurt10% and all voice banks protected.');return
    session='Sol hurt-only sound quarantine';token=lock.acquire(game,session,'Withdraw all mod non-dialogue changes except 10% hurt filters')
    if not token:raise RuntimeError('Shared install lock held.')
    stamp=datetime.datetime.now().astimezone().strftime('%Y%m%d-%H%M%S')
    backup=within(game,'BepInEx/plugins_archive/sound-quarantine-'+stamp)
    done=[]
    try:
        guard.game_closed();guard.no_other_installer()
        for rel,row in plan['files'].items():
            target=within(game,rel)
            if sha(target)!=row['before']:raise RuntimeError('Concurrent baseline mutation: '+rel)
            saved=within(backup,'before/'+rel);saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,saved)
            if sha(saved)!=row['before']:raise RuntimeError('Bad rollback backup.')
        # Re-read the protected install under the lock before the first write.
        locked=inventory(game)
        if locked!=now:raise RuntimeError('Game install changed before write; replan.')
        lock.journal(game,{'session':session,'action':'write-begin','sourceCommit':plan['sourceCommit'],'paths':sorted(OWNED)})
        for rel,row in plan['files'].items():
            guard.game_closed();target=within(game,rel)
            if sha(target)!=row['before']:raise RuntimeError('Target changed before write.')
            # Include the attempted file in rollback even if copy2 fails after
            # truncating/writing its destination; backups already passed hashes.
            done.append(rel)
            if row['operation']=='archive':
                moved=within(backup,'withdrawn/'+rel);moved.parent.mkdir(parents=True,exist_ok=True);target.replace(moved)
            else:shutil.copy2(stage/('ByzantineCombatAudio.cfg' if rel==CONFIG else Path(rel).name),target)
        after=inventory(game)
        protected={k:v for k,v in now.items() if k not in OWNED}
        if {k:v for k,v in after.items() if k not in OWNED}!=protected:raise RuntimeError('Unrelated plugin/config changed.')
        for rel,row in plan['files'].items():
            if after.get(rel)!=row['after']:raise RuntimeError('Final owned hash mismatch: '+rel)
        verify_artifacts(repo,game,plan,stage)
        abi_after=abi(repo,game,stage/'abi-after.log')
        receipt={'schema':'byzantine_audio_quarantine_install/1','state':'INSTALLED; next-start author listening pending','installedAt':datetime.datetime.now().astimezone().isoformat(),
           'sourceCommit':plan['sourceCommit'],'backup':backup.relative_to(game).as_posix(),'files':plan['files'],'protectedFiles':len(protected),'hurtPercent':10,
           'voiceBanksUnchanged':8,'voiceClipsPreserved':179,'combatAudioDLLUnchanged':True,'previewDLLUnchanged':True,'sdkDLLUnchanged':True,'dependencyCurrency':current,
           'candidateABI':plan['candidateABI'],'beforeABI':abi_before,'afterABI':abi_after,'gameStartedOrControlled':False,'baselineLogSHA256':plan['baselineLogSHA256'],
           'compiledScope':[json.loads((stage/(name+'-scope.json')).read_text()) for name in UPGRADES.values()],
           'rollback':'transaction.py rollback --game <game> --receipt <receipt> --dry-run first; explicit author direction required to restore withdrawn effects'}
        receiptpath=Path(a.receipt).resolve();write(receiptpath,receipt);write(backup/'receipt.json',receipt)
        lock.journal(game,{'session':session,'action':'change','summary':'Hurt-only sound quarantine: bow/shield/spear/armor packs archived; Sentinel kill swaps, pitch and custom page cues disabled. 10% hurt and all179 voices retained.',
           'receipt':str(receiptpath.relative_to(repo)) if receiptpath.is_relative_to(repo) else receiptpath.name,'abicheck':abi_after})
        print('INSTALLED hurt-only sound quarantine;',abi_after)
    except BaseException:
        # Never write to a newly running game, including an attempted rollback.
        guard.game_closed()
        for rel in reversed(done):shutil.copy2(backup/'before'/rel,within(game,rel))
        abi(repo,game,stage/'abi-auto-rollback.log')
        raise
    finally:lock.release(game,token)
def rollback(a,repo,game):
    require_tools(repo);guard,lock=modules(repo);guard.game_closed();guard.no_other_installer()
    receipt=json.loads(Path(a.receipt).read_text());backup=within(game,receipt['backup'])
    if set(receipt['files'])!=OWNED:raise RuntimeError('Unexpected rollback scope.')
    for rel,row in receipt['files'].items():
        target=within(game,rel);actual=sha(target) if target.exists() else None
        if actual!=row['after'] or sha(backup/'before'/rel)!=row['before']:raise RuntimeError('Rollback baseline/backup changed: '+rel)
    if a.dry_run:print('ROLLBACK DRY RUN PASS: seven owned inputs/outputs and preserved backups verified.');return
    token=lock.acquire(game,'Sol sound quarantine rollback','Author-directed restore of withdrawn sound effects')
    if not token:raise RuntimeError('Shared install lock held.')
    try:
        protected={k:v for k,v in inventory(game).items() if k not in OWNED}
        for rel,row in receipt['files'].items():
            guard.game_closed();target=within(game,rel)
            if (sha(target) if target.exists() else None)!=row['after']:raise RuntimeError('Rollback target changed.')
            shutil.copy2(backup/'before'/rel,target)
        if {k:v for k,v in inventory(game).items() if k not in OWNED}!=protected:raise RuntimeError('Protected rollback inputs changed.')
        result=abi(repo,game,backup/'rollback-abi.log')
        lock.journal(game,{'session':'Sol sound quarantine rollback','action':'change','summary':'Author-directed rollback restored seven prior sound inputs.','receipt':Path(a.receipt).name,'abicheck':result})
    finally:lock.release(game,token)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['build','install','rollback']);ap.add_argument('--game',required=True);ap.add_argument('--source-ref');ap.add_argument('--baseline');ap.add_argument('--out');ap.add_argument('--plan');ap.add_argument('--receipt');ap.add_argument('--dry-run',action='store_true');a=ap.parse_args()
    repo=Path.cwd().resolve();game=Path(a.game).resolve()
    if a.mode=='build' and not all((a.source_ref,a.baseline,a.out)):ap.error('build requires --source-ref --baseline --out')
    if a.mode=='install' and not all((a.plan,a.receipt)):ap.error('install requires --plan --receipt')
    if a.mode=='rollback' and not a.receipt:ap.error('rollback requires --receipt')
    {'build':build,'install':install,'rollback':rollback}[a.mode](a,repo,game)
if __name__=='__main__':main()
