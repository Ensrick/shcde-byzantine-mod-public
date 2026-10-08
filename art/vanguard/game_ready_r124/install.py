"""Versioned, locked scoped deployment with exact baselines, ABI gates and rollback."""
import argparse,datetime,hashlib,importlib.util,json,shutil,subprocess,time
from pathlib import Path
from source_guard import matches
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
write=lambda p,value:Path(p).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
def within(parent,child):assert child.resolve().is_relative_to(parent.resolve()),(parent,child)
def closed():
    r=subprocess.run(['pwsh','-NoProfile','-NonInteractive','-Command',"if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){exit 2}"],capture_output=True)
    return r.returncode==0
def owned(rel):return rel in ('ByzantineUnits.dll','info.json','units/Vanguard/button.png','assets/menu_vanguard.png') or rel.startswith('units/Vanguard/body_skirmisher/')
def inventory(folder,predicate=lambda p:True):return {p.relative_to(folder).as_posix():sha(p) for p in folder.rglob('*') if p.is_file() and predicate(p.relative_to(folder).as_posix())}
def external(game,plugin):return {p.relative_to(game).as_posix():sha(p) for d in (game/'BepInEx/plugins',game/'BepInEx/config') for p in d.rglob('*') if p.is_file() and not p.is_relative_to(plugin)}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--dry-run',action='store_true');a=ap.parse_args()
    plan=read(a.plan);root=Path(plan['output']);build=read(root/'build.json');run=Path(build['run']);record=REPO/'runtime/units/installed.json'
    before=read(record);game=Path(before['game']);plugin=game/'BepInEx/plugins/ByzantineUnits';target=plugin/'units/Vanguard/body_skirmisher'
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()
    for name in ('install.py','pack.py','source_guard.py'):
        exact=subprocess.check_output(['git','show',commit+':art/vanguard/game_ready_r124/'+name],cwd=REPO)
        assert matches(exact,(HERE/name).read_bytes()),'Commit exact installer recipe first'
    audit=read(root/'pack_audit.json');visual=read(root/'visual_review.json')
    assert visual['agent_opened_finished_images'] and audit['all_new_crops_masks_roundtrip'] and audit['r122_attacks_cheer_preserved'] and audit['blocked_dig_preserved']
    assert audit['new_rendered_frames']==2048 and audit['max_slot']==4575
    assert sha(root/'atlas/body_skirmisher/manifest.json')==audit['manifest_sha256']
    assert sha(build['dll'])==build['dllSha256'] and sha(build['info'])==build['infoSha256']
    def pinned():
        assert sha(record)==build['baselineRecordSha256'],'Another session installed a release; re-audit latest baseline'
        assert sha(plugin/'ByzantineUnits.dll')==build['baselineDllSha256']
        assert sha(target/'manifest.json')==build['baselineAtlasSha256']
    pinned()
    spec=importlib.util.spec_from_file_location('deps',Path(build['run'])/'delta/art/vanguard/game_ready_r124/dependencies.py')
    deps=importlib.util.module_from_spec(spec);spec.loader.exec_module(deps)
    def dependencies():
        deps.pinned(game,build['dependencies'])
        for key in ('dependency_checker','dependency_stack_checker'):assert sha(build[key])==build[key+'_sha256']
        report=run/('currency_install_'+str(time.time_ns())+'.json')
        r=subprocess.run(['pwsh','-NoProfile','-File',build['dependency_checker'],'-GamePath',str(game),'-OutputPath',str(report)],capture_output=True,text=True)
        assert r.returncode==0,r.stdout+r.stderr;current=read(report)
        assert current['passed'] and current['installedSha256']==build['dependency_currency']['installedSha256']
        stack=run/('stack_install_'+str(time.time_ns())+'.json')
        r=subprocess.run(['pwsh','-NoProfile','-File',build['dependency_stack_checker'],'-GamePath',str(game),'-OutputPath',str(stack)],capture_output=True,text=True)
        assert r.returncode==0,r.stdout+r.stderr;assert read(stack)['passed']
        return current
    currency=dependencies()
    stage=run/('staged-plugin-'+str(time.time_ns()));shutil.copytree(plugin,stage)
    oldstage=run/('old-staged-vanguard-'+str(time.time_ns()));(stage/'units/Vanguard/body_skirmisher').rename(oldstage)
    shutil.copytree(root/'atlas/body_skirmisher',stage/'units/Vanguard/body_skirmisher')
    changes={'ByzantineUnits.dll':Path(build['dll']),'info.json':Path(build['info']),
             'units/Vanguard/button.png':root/'button.png','assets/menu_vanguard.png':root/'menu_vanguard.png'}
    for rel,p in changes.items():shutil.copy2(p,stage/rel)
    def production(art,label):
        with (run/(label+'.log')).open('w') as out:r=subprocess.run(['dotnet',str(Path(build['units'])/'checks/bin/Release/net9.0/UnitsChecks.dll'),str(game),build['units'],str(art),'installed'],stdout=out,stderr=subprocess.STDOUT)
        text=(run/(label+'.log')).read_text(errors='replace');assert r.returncode==0 and 'ALL CHECKS PASSED' in text,(label,text[-5000:])
        return sum(line.startswith('PASS ') for line in text.splitlines())
    def abi(candidate,label):
        assert sha(build['abicheck'])==build['abicheck_sha256'];report=run/(label+'.json')
        cmd=['dotnet',build['abicheck'],'--game',str(game),'--native','--quiet','--json',str(report)]
        if candidate:
            cmd+=['--env',str(candidate),'--plugin',str(candidate)]
            for p in sorted((game/'BepInEx/plugins').rglob('*.dll')):
                if p==plugin/'ByzantineUnits.dll' or p.is_relative_to(game/'BepInEx/plugins/000shcdese'):continue
                cmd+=['--plugin',str(p)]
        r=subprocess.run(cmd,capture_output=True,text=True);(run/(label+'.log')).write_text(r.stdout+r.stderr)
        data=read(report);assert r.returncode==0 and data['Summary']['Broken']==0,(label,r.stdout[-5000:]+r.stderr)
        return {'summary':data['Summary'],'pass_line':next(line for line in reversed(r.stdout.splitlines()) if line.startswith('PASS')),'report_sha256':sha(report)}
    pre=production(stage/'units','preflight');preabi=abi(stage/'ByzantineUnits.dll','abi_staged');print('STAGED',pre,'production checks;',preabi['pass_line'],flush=True)
    if a.dry_run:
        write(root/'staging_receipt.json',{'version':build['version'],'production_checks':pre,'abi':preabi,'installed':False});return
    guard_path=Path(build['install_guard']);assert sha(guard_path)==build['install_guard_sha256']
    spec=importlib.util.spec_from_file_location('shared_install_guards',guard_path)
    guards=importlib.util.module_from_spec(spec);spec.loader.exec_module(guards)
    guards.game_closed();guards.no_other_installer()
    path=Path(build['install_lock_api']);assert sha(path)==build['install_lock_sha256']
    spec=importlib.util.spec_from_file_location('lock_api',path);lock=importlib.util.module_from_spec(spec);spec.loader.exec_module(lock)
    token=lock.acquire(str(game),'Sol Vanguard R124','Install approved current-model idle/movement; preserve all other units',minutes=30)
    assert token,'Another installer holds the shared lock'
    try:
        pinned();guards.game_closed();guards.no_other_installer();deps.pinned(game,build['dependencies']);abi(None,'abi_before_write')
        unrelated=inventory(plugin,lambda rel:not owned(rel));outside=external(game,plugin)
        backup=REPO/'runtime/units/backups'/('vanguard-r124-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));backup.mkdir(exist_ok=False)
        for rel in changes:
            dest=backup/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(plugin/rel,dest)
        shutil.copy2(record,backup/'installed.json');moved=False
        try:
            pinned();guards.game_closed();guards.no_other_installer();within(plugin,target);target.rename(backup/'body_skirmisher');moved=True
            shutil.copytree(stage/'units/Vanguard/body_skirmisher',target)
            for rel in changes:shutil.copy2(stage/rel,plugin/rel)
            assert inventory(target)==inventory(stage/'units/Vanguard/body_skirmisher')
            assert inventory(plugin,lambda rel:not owned(rel))==unrelated;assert external(game,plugin)==outside
            deps.pinned(game,build['dependencies']);post=production(plugin/'units','installed_checks');postabi=abi(None,'abi_installed')
            event={'version':build['version'],'sourceCommit':build['sourceCommit'],'installerCommit':commit,
                'at':datetime.datetime.now().astimezone().isoformat(),'assemblySha256':sha(plugin/'ByzantineUnits.dll'),
                'atlasManifestSha256':sha(target/'manifest.json'),'backup':backup.relative_to(REPO).as_posix(),
                'scope':plan['scope'],'newRenderedFrames':2048,'facings':8,'idleSeconds':6.5,
                'stagedChecks':pre,'installedChecks':post,'compiledScope':build['compiledScope'],
                'unrelatedOwnedFilesPreserved':len(unrelated),'externalFilesHashVerified':len(outside),
                'abiBefore':preabi,'abiAfter':postabi,'dependencyCurrency':currency,'gameStarted':False,
                'liveAcceptance':'pending author in-game review; preceding R122 visibility review FAILED'}
            before['files']=[r for r in before['files'] if not owned(r['path'].replace('\\','/'))]
            for p in plugin.rglob('*'):
                if p.is_file() and owned(p.relative_to(plugin).as_posix()):before['files'].append({'path':p.relative_to(plugin).as_posix().replace('/','\\'),'sha256':sha(p),'bytes':p.stat().st_size})
            before.update(version=build['version'],sourceCommit=build['sourceCommit'],installedAt=event['at'],buildFolder=build['source'],
                builtFrom='Committed exact installed baseline plus approved current-model Vanguard idle/movement R123; other compiled gameplay preserved')
            before.setdefault('vanguardAnimationUpdates',[]).append(event);write(record,before);write(root/'install_receipt.json',event);write(HERE/'install_receipt.json',event)
            lock.journal(str(game),{'session':'Sol Vanguard R124','action':'change','summary':'Installed current-model Vanguard idle/movement and thumbnails in '+build['version']+'; R122 attacks/Cheer and other-unit/gameplay files preserved; author QA pending.','receipt':'art/vanguard/game_ready_r124/install_receipt.json','abicheck':postabi['pass_line']})
            print('INSTALLED',build['version'],postabi['pass_line'],'backup',backup,flush=True)
        except BaseException as exc:
            if moved:
                if target.exists():target.rename(backup/'failed-candidate')
                (backup/'body_skirmisher').rename(target)
                for rel in changes:shutil.copy2(backup/rel,plugin/rel)
                shutil.copy2(backup/'installed.json',record);rolledabi=abi(None,'abi_after_rollback')
                lock.journal(str(game),{'session':'Sol Vanguard R124','action':'rollback','summary':'Restored baseline after failed R123 deployment','abicheck':rolledabi['pass_line']})
            write(root/'install_failure.json',{'error':str(exc),'rolled_back':moved});raise
    finally:assert lock.release(str(game),token),'Unable to release shared install lock'

if __name__=='__main__':main()
