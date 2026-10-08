"""Execute the committed install transaction in isolated filesystem fixtures.

Only native/CLI currency, production, ABI, process and Git boundaries are stubbed.
Actual stage/copy/hash/protection/receipt/rollback code and real captured/candidate
bytes run. This does not establish native engine/Unity behavior.
"""
import contextlib,hashlib,importlib.util,io,json,shutil,subprocess,sys,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r78')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
real_plan=json.loads((ROOT/'build_plan.json').read_text())
baseline=ROOT/'failed_baseline'
def case(parent,name,after_copy=0,fail_abi=False,fail_journal=False,running=False,advance=False):
    root=parent/name;root.mkdir();repo=root/'repo';recipe=repo/'art/sentinel/game_ready_r78';recipe.mkdir(parents=True)
    for n in ['install.py','dependencies.py']:shutil.copy2(HERE/n,recipe/n)
    out=root/'artifacts';out.mkdir();game=root/'game'
    units=game/'BepInEx/plugins/ByzantineUnits';units.mkdir(parents=True)
    record=repo/'runtime/units/installed.json';record.parent.mkdir(parents=True);shutil.copy2(baseline/'3_installed.json',record)
    (repo/'runtime/roster-balance').mkdir(parents=True)
    roster_record=repo/'runtime/roster-balance/installed.json';shutil.copy2(baseline/'4_installed.json',roster_record)
    actual=Path(real_plan['game'])
    for rel in ['BepInEx/config/protected.cfg','BepInEx/plugins/Unrelated/keep.bin']:
        p=game/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'protected fixture')
    atlas=units/'units/Sentinel/body_archer/manifest.json';atlas.parent.mkdir(parents=True)
    shutil.copy2(actual/'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer/manifest.json',atlas)
    rows=[]
    for i,row in enumerate(real_plan['rows']):
        target=game/Path(row['target']).relative_to(actual);target.parent.mkdir(parents=True,exist_ok=True)
        old=[baseline/'1_ByzantineUnits.dll',baseline/'2_info.json',baseline/'ByzantineRosterBalance_ByzantineRosterBalance.dll',baseline/'ByzantineRosterBalance_info.json',baseline/'StrongholdStaticPreview_StrongholdStaticPreview.dll',baseline/'StrongholdStaticPreview_info.json'][i]
        shutil.copy2(old,target);rows.append(dict(row,target=str(target)))
    plan=dict(real_plan,game=str(game),rows=rows,promotable=True,baseline_receipt_sha256=sha(record),baseline_roster_receipt_sha256=sha(roster_record))
    spec=importlib.util.spec_from_file_location('fixture_install_'+name,recipe/'install.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.REPO=repo;module.HERE=recipe;module.ROOT=out
    module.closed=lambda:(_ for _ in ()).throw(AssertionError('simulated game running')) if running else None
    module.load=lambda _:types.SimpleNamespace(pinned=lambda *_:None)
    original_command=module.subprocess.check_output
    def git(command,**_):
        if command[1]=='rev-parse':return 'fixture-committed-recipe\n'
        if command[1]=='show':return (recipe/command[2].split('/')[-1]).read_bytes()
        raise AssertionError(command)
    # subprocess is a shared module; restore even when an injected failure occurs.
    module.subprocess.check_output=git
    failures={'copied':0,'copy_raised':False,'journal_raised':False};events=[]
    original_copy=shutil.copy2;owned={Path(r['target']) for r in rows}
    def copy(src,dst,*a,**k):
        answer=original_copy(src,dst,*a,**k)
        if Path(dst) in owned:
            failures['copied']+=1
            if after_copy and failures['copied']==after_copy and not failures['copy_raised']:
                failures['copy_raised']=True;raise OSError('injected owned copy failure')
        return answer
    module.shutil.copy2=copy
    def run(command,log):
        command=[str(x) for x in command];log.write_text('fixture native/CLI boundary\n')
        if command[0]=='pwsh':
            Path(command[command.index('-OutputPath')+1]).write_text('{"passed":true}')
            return 'passed'
        if '--json' in command:
            if fail_abi and log.name=='abi_installed.log':raise AssertionError('injected post-write ABI failure')
            Path(command[command.index('--json')+1]).write_text('{"Summary":{"Broken":0,"Targets":25,"Warnings":5}}')
            return 'PASS: fixture ABI boundary'
        if 'sequence' in command:
            Path(command[-1]).write_text('{"failures":0}')
            return 'PASS sequence fixture boundary'
        if 'values' in command:return 'PASS values fixture boundary'
        return 'ALL CHECKS PASSED'
    module.run=run
    def journal(*args):
        event=args[-1];events.append(event)
        if fail_journal and event['action']=='change' and not failures['journal_raised']:
            failures['journal_raised']=True;raise OSError('injected journal failure')
    lock=types.SimpleNamespace(journal=journal)
    if advance:Path(rows[0]['target']).write_bytes(b'advanced owner bytes')
    original={str(p):sha(p) for p in game.rglob('*') if p.is_file()};old_record=record.read_bytes();old_roster_record=roster_record.read_bytes();error=None
    captured=io.StringIO()
    try:
        with contextlib.redirect_stdout(captured):module.install(plan,False,lock)
    except (OSError,AssertionError) as e:error=str(e)
    finally:module.subprocess.check_output=original_command;module.shutil.copy2=original_copy
    (root/'isolated_transaction.log').write_text('ISOLATED FIXTURE ONLY; NO LIVE GAME WRITE\n'+captured.getvalue())
    expects_error=bool(after_copy or fail_abi or fail_journal or running or advance)
    assert (error is not None)==expects_error,(name,error)
    if expects_error:
        assert {str(p):sha(p) for p in game.rglob('*') if p.is_file()}==original,(name,'game restoration')
        assert record.read_bytes()==old_record,(name,'source receipt restoration')
        assert roster_record.read_bytes()==old_roster_record,(name,'roster receipt restoration')
        for p in [out/'install_receipt.json',recipe/'install_receipt.json',repo/'runtime/roster-balance/sentinel-r78-installed.json']:
            if p.exists():assert json.loads(p.read_text())['status']=='ROLLED_BACK'
    else:
        for row in rows:assert sha(Path(row['target']))==row['sha256']
        assert json.loads(record.read_text())['version']=='0.1.58'
        assert json.loads(record.read_text())['scriptExtender']==plan['currency']['installedVersion'].rsplit('.',1)[0]
        assert json.loads(roster_record.read_text())['version']=='0.1.4'
        assert json.loads(roster_record.read_text())['hp']['sentinel']==17000
        assert json.loads((out/'install_receipt.json').read_text())['status']=='INSTALLED'
    return dict(name=name,passed=True,expected_failure=expects_error,error=error,game_or_receipt_restore_verified=expects_error)
def actual_git_source_guard(parent):
    # D: has no ownership records; retain this small real-Git fixture on NTFS
    # without changing any global Git trust settings.
    repo=Path(tempfile.mkdtemp(prefix='sentinel-r78-git-guard-'))
    assert repo.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    recipe=repo/'art/sentinel/game_ready_r78';recipe.mkdir(parents=True)
    for name in ['install.py','dependencies.py']:
        (recipe/name).write_bytes((HERE/name).read_bytes().replace(b'\r\n',b'\n'))
    def git(*args):
        return subprocess.check_output(['git','-c','commit.gpgsign=false','-c','core.autocrlf=false','-c','core.hooksPath='+str(repo/'no_hooks'),*args],cwd=repo,stderr=subprocess.STDOUT)
    git('init','--quiet');git('add','art')
    git('-c','user.name=Sentinel installer fixture','-c','user.email=fixture@example.invalid','commit','--quiet','-m','isolated actual Git source guard')
    commit=git('rev-parse','HEAD').decode().strip()
    spec=importlib.util.spec_from_file_location('actual_git_recipe',recipe/'install.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.assert_committed_recipe(repo,recipe,commit)
    for name in ['install.py','dependencies.py']:
        p=recipe/name;p.write_bytes(p.read_bytes().replace(b'\n',b'\r\n'))
    module.assert_committed_recipe(repo,recipe,commit)
    p=recipe/'install.py';p.write_bytes(p.read_bytes()+b'\r\n# uncommitted material change\r\n')
    refused=False
    try:module.assert_committed_recipe(repo,recipe,commit)
    except AssertionError:refused=True
    assert refused,'Real Git source guard accepted an uncommitted material change'
    (parent/'actual_git_guard_evidence.json').write_text(json.dumps(dict(repo=str(repo),source=commit,retained=True,globalGitConfigChanged=False),indent=2))
    return dict(actualGit=True,lfAccepted=True,crlfAccepted=True,materialChangeRejected=True,gameWritten=False)

def main():
    output=Path(sys.argv[1]);output.mkdir(parents=True,exist_ok=False)
    git_guard=actual_git_source_guard(output)
    cases=[case(output,'success')]
    for i in range(1,7):cases.append(case(output,'failure_copy_'+str(i),after_copy=i))
    cases.extend([case(output,'failure_post_abi',fail_abi=True),case(output,'failure_journal',fail_journal=True),case(output,'refuse_running_game',running=True),case(output,'refuse_advanced_owner',advance=True)])
    result=dict(git_source_guard=git_guard,cases=cases,actual_transaction=True,actual_game_written=False,actual_native_execution=False,stubbed_boundaries=['Git metadata','process presence','dependency verification','production/values/sequence CLI','ABI CLI'],source_sha_normalization='Git LF text',source_installer_sha256=hashlib.sha256((HERE/'install.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest())
    (output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS real Git LF/CRLF/material-change guard plus11 actual installer filesystem scenarios; transaction native/Git/process CLI boundaries explicitly stubbed')
if __name__=='__main__':main()
