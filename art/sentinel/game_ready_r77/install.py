"""Install only verified committed Sentinel bytes, with staged QA and rollback."""
import argparse,datetime,hashlib,importlib.util,json,shutil,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r77')
RECORD=REPO/'runtime/units/installed.json'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def within(parent,path):
    assert path.resolve()!=parent.resolve() and path.resolve().is_relative_to(parent.resolve()),('Path outside intended directory',str(path))
def game_closed():
    script="@(Get-Process | Where-Object { $_.ProcessName -match '(?i)^(SHCDE|Stronghold.*Crusader)' } | Select-Object -ExpandProperty ProcessName) | ConvertTo-Json -Compress"
    p=subprocess.run(['pwsh','-NoProfile','-Command',script],capture_output=True,text=True);assert p.returncode==0,p.stderr
    assert not p.stdout.strip(),'Game is running; close it before installation. No process was terminated.'
def owned(rel):return rel.lower() in ('byzantineunits.dll','info.json') or rel.lower().startswith('units/sentinel/body_archer/')
def inventory(root,skip=lambda p:False):
    return {p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file() and not skip(p)}
def external_inventory(game,plugin):
    result={}
    for rel in ('BepInEx/plugins','BepInEx/config'):
        folder=game/rel
        if folder.exists():
            for p in folder.rglob('*'):
                if p.is_file() and not p.resolve().is_relative_to(plugin.resolve()):result[p.relative_to(game).as_posix()]=sha(p)
    return result
def install():
    ap=argparse.ArgumentParser();ap.add_argument('--dry-run',action='store_true');args=ap.parse_args()
    installer_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()
    for name in ('install.py','dependencies.py'):
        committed=subprocess.check_output(['git','show',installer_commit+':art/sentinel/game_ready_r77/'+name],cwd=REPO)
        assert committed== (HERE/name).read_bytes(),'Commit the exact installation recipe first: '+name
    plan=read(ROOT/'build_plan.json');before=read(RECORD);game=Path(before['game']);plugin=game/'BepInEx/plugins/ByzantineUnits'
    atlas=ROOT/'atlas/Sentinel/body_archer';target=plugin/'units/Sentinel/body_archer';audit=read(ROOT/'pack_audit.json')
    visual=read(ROOT/'visual_review.json');source=read(ROOT/'source_regression.json')
    assert visual['complete_export_pixel_inspection'] and source['all_sampled_gates_passed'],'Complete art/source inspection required'
    assert sha(atlas/'manifest.json').upper()==audit['manifest_sha256'] and audit['all_new_crops_masks_roundtrip']
    assert audit['frames']==62832 and audit['new_dense_frames']==28504 and audit['max_slot']==99327 and abs(audit['ppu']-64/.85)<1e-6
    assert plan['compiled_checks']['selector_calls']==130536 and plan['compiled_checks']['compiled_preserved_methods']>=829 and plan['compiled_checks']['unchanged_methods']>=814 and plan['compiled_checks']['se214_compatibility_methods']==12 and plan['compiled_checks']['managed_epoch_resets']==3 and plan['compiled_checks']['diagnostic_keys']==7
    assert sha(Path(plan['dll']))==plan['dll_sha256'] and sha(Path(plan['info']))==plan['info_sha256']
    def pinned():
        assert sha(RECORD)==plan['baseline_receipt_sha256'],'Concurrent runtime installation detected; re-audit latest version'
        assert sha(plugin/'ByzantineUnits.dll')==plan['baseline_dll_sha256']
        assert sha(target/'manifest.json')==plan['baseline_atlas_sha256']
    pinned()
    checker=Path(plan['dependency_checker']);assert sha(checker)==plan['dependency_checker_sha256']
    currency=ROOT/('dependency_install_'+str(time.time_ns())+'.json')
    dep_run=subprocess.run(['pwsh','-NoProfile','-File',str(checker),'-GamePath',str(game),'-OutputPath',str(currency)],capture_output=True,text=True)
    assert dep_run.returncode==0,dep_run.stdout+dep_run.stderr
    dependency=read(currency)
    assert dependency['passed'] and dependency['installedSha256']==plan['dependency_currency']['installedSha256'],'Dependency changed; rebuild required'
    from dependencies import pinned as dependency_pinned
    dependency_pinned(game,plan['dependency_inventory'])
    stack_checker=Path(plan['dependency_stack_checker']);assert sha(stack_checker)==plan['dependency_stack_checker_sha256']
    stack_receipt=ROOT/('dependency_stack_install_'+str(time.time_ns())+'.json')
    stack_run=subprocess.run(['pwsh','-NoProfile','-File',str(stack_checker),'-GamePath',str(game),'-OutputPath',str(stack_receipt)],capture_output=True,text=True)
    assert stack_run.returncode==0,stack_run.stdout+stack_run.stderr
    stack=read(stack_receipt);assert stack['passed'] and stack['bootstrap']['tag']=='v'+plan['dependency_inventory']['supported_bepinex']
    if not args.dry_run:game_closed()
    run=Path(plan['build_folder']).parent
    stage=run/('staged-plugin-'+str(time.time_ns()));assert not stage.exists();shutil.copytree(plugin,stage)
    stage_atlas=stage/'units/Sentinel/body_archer';old_stage=run/('old-staged-sentinel-'+str(time.time_ns()))
    within(stage,stage_atlas);within(run,old_stage);stage_atlas.rename(old_stage);shutil.copytree(atlas,stage_atlas)
    shutil.copy2(plan['dll'],stage/'ByzantineUnits.dll');shutil.copy2(plan['info'],stage/'info.json')
    def production(assets,log):
        with log.open('w') as out:p=subprocess.run(['dotnet',plan['production_checks'],str(game),plan['units'],str(assets),'installed'],stdout=out,stderr=subprocess.STDOUT)
        text=log.read_text(errors='replace');assert p.returncode==0 and 'ALL CHECKS PASSED' in text,(str(log),text[-3500:])
        return sum(line.startswith('PASS ') for line in text.splitlines())
    pre=production(stage/'units',run/'preflight.log')
    print('Full staged production atlas:',pre,'checks passed',flush=True)
    def abi(candidate,label):
        checker=Path(plan['abicheck']);assert sha(checker)==plan['abicheck_sha256']
        report=run/(label+'.json');cmd=['dotnet',str(checker),'--game',str(game),'--native','--quiet','--json',str(report)]
        if candidate:
            cmd+=['--env',str(candidate),'--plugin',str(candidate)]
            for p in sorted((game/'BepInEx/plugins').rglob('*.dll')):
                if p.resolve()==(plugin/'ByzantineUnits.dll').resolve() or p.is_relative_to(game/'BepInEx/plugins/000shcdese'):continue
                cmd+=['--plugin',str(p)]
        result=subprocess.run(cmd,capture_output=True,text=True);(run/(label+'.log')).write_text(result.stdout+result.stderr,encoding='utf-8')
        data=read(report);assert result.returncode==0 and data['Summary']['Broken']==0,(label,result.stdout[-4500:]+result.stderr)
        line=next(line for line in reversed(result.stdout.splitlines()) if line.startswith('PASS'))
        print(label+': '+line,flush=True)
        return {'summary':data['Summary'],'pass_line':line,'report_sha256':sha(report),'native_sha256':data['NativeSha256'],'warnings':[{'assembly':p['Assembly'],'warnings':p['Warnings']} for p in data['Plugins'] if p['Warnings']]}
    pre_abi=abi(stage/'ByzantineUnits.dll','abi-staged')
    if args.dry_run:
        write(ROOT/'staging_receipt.json',{'version':plan['version'],'source_commit':plan['source_commit'],'assembly_sha256':plan['dll_sha256'],'atlas_manifest_sha256':audit['manifest_sha256'],'production_checks':pre,'abi':pre_abi,'installed':False,'game_started':False,'author_acceptance':'pending'});return
    unrelated=inventory(plugin,lambda p:owned(p.relative_to(plugin).as_posix()))
    external=external_inventory(game,plugin)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S');backup=REPO/'runtime/units/backups'/('sentinel-r77-'+stamp)
    assert not backup.exists();backup.mkdir(parents=True);within(REPO/'runtime/units',backup);within(plugin,target)
    shutil.copy2(RECORD,backup/'installed.json')
    for name in ('ByzantineUnits.dll','info.json'):shutil.copy2(plugin/name,backup/name)
    moved=False
    try:
        pinned();game_closed()
        assert sha(game/dependency['installedRelativePath']).upper()==dependency['installedSha256'],'Dependency changed during staging'
        dependency_pinned(game,plan['dependency_inventory'])
        old=backup/'body_archer';within(backup,old);target.rename(old);moved=True
        shutil.copytree(stage_atlas,target);shutil.copy2(plan['dll'],plugin/'ByzantineUnits.dll');shutil.copy2(plan['info'],plugin/'info.json')
        assert inventory(target)==inventory(stage_atlas),'Installed atlas copy mismatch'
        assert sha(plugin/'ByzantineUnits.dll')==plan['dll_sha256'] and sha(plugin/'info.json')==plan['info_sha256']
        assert inventory(plugin,lambda p:owned(p.relative_to(plugin).as_posix()))==unrelated,'Unrelated unit files changed'
        assert external_inventory(game,plugin)==external,'External plugins or configuration changed'
        post=production(plugin/'units',run/'installed-checks.log')
        post_abi=abi(None,'abi-installed')
        # The author alone supplies live acceptance; installation never invents it.
        event={'sourceCommit':plan['source_commit'],'version':plan['version'],'at':datetime.datetime.now().astimezone().isoformat(),'backup':str(backup),'assemblySha256':plan['dll_sha256'].upper(),'atlasManifestSha256':audit['manifest_sha256'],'offlineChecks':pre,'installedChecks':post,'unrelatedOwnedFilesPreserved':len(unrelated),'otherPluginsAndConfigPreserved':True,'externalFilesHashVerified':len(external),'compiledScopeReport':str(run/'checks/checks.json'),'gameStarted':False,'patterns':7,'facings':8,'denseFrames':28504,'drawFrames':57,'releaseFrames':69,'nativeArrowReleaseUpdate':45,'idlePhases':64,'idleLoopSeconds':8,'chopFrames':64,'sweepFrames':64,'sizeFactor':.85,'movement':'walk at live Crossbowman base','killAudio':'native axe banks unchanged','digFill':'stationary visible placeholder','liveAcceptance':'pending author in-game review'}
        entries=[{'path':p.relative_to(plugin).as_posix().replace('/','\\'),'sha256':sha(p).upper(),'bytes':p.stat().st_size} for p in plugin.rglob('*') if p.is_file() and owned(p.relative_to(plugin).as_posix())]
        before['files']=[r for r in before['files'] if not owned(r['path'].replace('\\','/'))]+entries
        before.update(version=plan['version'],sourceCommit=plan['source_commit'],installedAt=event['at'],buildFolder=plan['build_folder'],builtFrom=plan['built_from'])
        before.setdefault('sentinelAnimationUpdates',[]).append(event)
        event['backup']=backup.relative_to(REPO).as_posix()
        event['installerCommit']=installer_commit
        event['dependencyCurrency']=dependency
        event['dependencyInventory']=plan['dependency_inventory']
        event['dependencyStack']=stack
        event['abiBefore']=pre_abi;event['abiAfter']=post_abi
        before['scriptExtender']=dependency['latestTag'].lstrip('v')
        write(RECORD,before);write(ROOT/'install_receipt.json',event);write(HERE/'install_receipt.json',event)
        LOCK_API.journal(str(game),{'session':'Sol Sentinel R77','action':'change','summary':'Installed Sentinel chained archery, directional calm idle and approved R72 melee in ByzantineUnits '+plan['version']+'; preserved every other plugin/config file. Live acceptance pending.','receipt':'art/sentinel/game_ready_r77/install_receipt.json','abicheck':post_abi['pass_line']})
        print('INSTALLED Sentinel R77 / '+plan['version']+'; author game acceptance pending. Backup: '+str(backup),flush=True)
    except BaseException as exc:
        if moved:
            if target.exists():
                failed=backup/'failed-candidate';within(backup,failed);target.rename(failed)
            within(plugin,target);(backup/'body_archer').rename(target)
            for name in ('ByzantineUnits.dll','info.json'):shutil.copy2(backup/name,plugin/name)
            shutil.copy2(backup/'installed.json',RECORD)
        write(ROOT/'install_failure.json',{'error':str(exc),'rolled_back':moved,'backup':str(backup),'game_started':False})
        if moved:LOCK_API.journal(str(game),{'session':'Sol Sentinel R77','action':'rollback','summary':'Restored preceding runtime/atlas after failed R77 installation','receipt':'art/sentinel/game_ready_r77/install_failure.json'})
        raise
def main():
    if '--dry-run' in sys.argv:install();return
    plan=read(ROOT/'build_plan.json');record=read(RECORD);path=Path(plan['install_lock_api'])
    assert sha(path)==plan['install_lock_api_sha256']
    spec=importlib.util.spec_from_file_location('sentinel_install_lock',path)
    global LOCK_API
    LOCK_API=importlib.util.module_from_spec(spec);spec.loader.exec_module(LOCK_API)
    token=LOCK_API.acquire(record['game'],'Sol Sentinel R77','Install approved chained archery and directional idle; preserve other units and plugins',minutes=30)
    if token is None:raise SystemExit(3)
    try:install()
    finally:assert LOCK_API.release(record['game'],token),'Install lock could not be released'
if __name__=='__main__':main()
