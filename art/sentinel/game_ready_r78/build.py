"""Build committed R78 over captured .57; patch exact deployed companion tables."""
import argparse,hashlib,importlib.util,json,shutil,subprocess,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r78');BASE=ROOT/'failed_baseline'
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,log,cwd=REPO,red=False):
    result=subprocess.run([str(x) for x in cmd],cwd=cwd,capture_output=True,text=True)
    log.write_text(result.stdout+result.stderr,encoding='utf-8')
    if red:assert result.returncode!=0 and '11424 failures' in result.stdout,log
    else:assert result.returncode==0,log.read_text(errors='replace')[-2500:]
    return result.stdout
def load(path):
    spec=importlib.util.spec_from_file_location(path.stem,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);ap.add_argument('--offline-candidate',action='store_true');ap.add_argument('--dependency-receipt',type=Path);args=ap.parse_args()
    commit=subprocess.check_output(['git','rev-parse',args.commit],cwd=REPO,text=True).strip()
    receipt=read(BASE/'3_installed.json');assert receipt['version']=='0.1.57'
    assert sha(REPO/'runtime/units/installed.json')==sha(BASE/'3_installed.json'),'Baseline receipt advanced'
    build=ROOT/('build_'+commit[:12]);build.mkdir(exist_ok=False)
    paths=['art/sentinel/game_ready_r78','tools/dependencies/check_script_extender.ps1','runtime/icon-bearer/checks/check_dependency_stack.ps1','tools/abi/AbiCheck','tools/game_install']
    run(['git','archive','--format=tar','-o',build/'delta.tar',commit,'--',*paths],build/'archive.log')
    delta=build/'delta';delta.mkdir()
    with tarfile.open(build/'delta.tar') as archive:archive.extractall(delta,filter='data')
    owned=delta/'art/sentinel/game_ready_r78';source=build/'src'
    shutil.copytree(BASE/'units_source',source,ignore=shutil.ignore_patterns('bin','obj','.git'))
    units=source/'runtime/units'
    for name in ['SentinelRangedAnimation.cs','UnitSprites.cs','GarrisonEquipmentContract.cs','GarrisonReceiptBridge.cs']:
        shutil.copy2(owned/name,units/'src'/name)
    for name in ['ByzantineUnits.csproj','src/UnitsPlugin.cs','info.json']:
        p=units/name;s=p.read_text(encoding='utf-8-sig');assert '0.1.57' in s;p.write_text(s.replace('0.1.57','0.1.58'),encoding='utf-8')
    with (units/'CHANGELOG.md').open('a',encoding='utf-8') as f:f.write('\n0.1.58: Sentinel retained native-image handoffs;20 gold/bow/leather exact paid receipt. Atlas/native gameplay preserved.\n')
    currency=build/'currency.json';stack=build/'stack.json'
    if args.offline_candidate:
        # Explicitly unpromotable diagnostic build; never hides the failed currency gate.
        p=subprocess.run(['pwsh','-NoProfile','-File',str(delta/'tools/dependencies/check_script_extender.ps1'),'-GamePath',str(GAME),'-OutputPath',str(currency)],capture_output=True,text=True)
        (build/'currency.log').write_text(p.stdout+p.stderr,encoding='utf-8')
        assert read(currency)['state']=='OUTDATED','Offline exception is only for the known outdated baseline'
        shutil.copy2(ROOT.parent/'sentinel_game_ready_r77/build_final_d270e0d7ae_from_7ea3c9c9aa/dependency_stack.json',stack)
    else:
        run(['pwsh','-NoProfile','-File',delta/'tools/dependencies/check_script_extender.ps1','-GamePath',GAME,'-OutputPath',currency],build/'currency.log')
        run(['pwsh','-NoProfile','-File',delta/'runtime/icon-bearer/checks/check_dependency_stack.ps1','-GamePath',GAME,'-OutputPath',stack],build/'stack.log')
    package_receipt=args.dependency_receipt or REPO/'runtime/dependencies/review-evidence/se-2.14.0-20261008/install.json'
    if not args.offline_candidate:
        assert read(package_receipt)['version']+'.0'==read(currency)['installedVersion'],'Need the exact current official bundle receipt'
    deps=load(owned/'dependencies.py');inventory=deps.inventory(GAME,units,package_receipt,stack)
    for name,proj in [('units',units/'ByzantineUnits.csproj'),('production',units/'checks/UnitsChecks.csproj'),('checks',owned/'checks/Checks.csproj'),('abi',delta/'tools/abi/AbiCheck/AbiCheck.csproj')]:
        output=run(['dotnet','build',proj,'-c','Release','--nologo','--no-incremental','-p:TreatWarningsAsErrors=true',f'-p:GameDir={GAME}'],build/(name+'_build.log'))
        assert '0 Warning(s)' in output and '0 Error(s)' in output
    dll=units/'bin/Release/net481/ByzantineUnits.dll';check=owned/'checks/bin/Release/net9.0/Checks.dll'
    run(['dotnet',check,'sequence',GAME,BASE/'1_ByzantineUnits.dll',build/'baseline_red.json'],build/'baseline_red.log',red=True)
    run(['dotnet',check,'sequence',GAME,dll,build/'candidate_sequence.json'],build/'candidate_sequence.log')
    companion=build/'companions';companion.mkdir()
    replacements=[('ByzantineUnits',dll,BASE/'1_ByzantineUnits.dll','0.1.58',units/'info.json')]
    for name,mode,version in [('ByzantineRosterBalance','roster','0.1.4'),('StrongholdStaticPreview','garrison','0.5.5')]:
        old=BASE/(name+'_'+name+'.dll');new=companion/(name+'.dll')
        run(['dotnet',check,'patch-'+mode,GAME,old,new],build/(mode+'_patch.log'))
        info=read(BASE/(name+'_info.json'));info['Version']=version;p=companion/(name+'_info.json');p.write_text(json.dumps(info,indent=2)+'\n')
        replacements.append((name,new,old,version,p))
    for name,new,old,version,info in replacements:
        run(['dotnet',check,'scope',GAME,old,new,build/(name+'_scope.json')],build/(name+'_scope.log'))
    run(['dotnet',check,'values',GAME,dll,companion/'ByzantineRosterBalance.dll',companion/'StrongholdStaticPreview.dll'],build/'values.log')
    production=run(['dotnet',units/'checks/bin/Release/net9.0/UnitsChecks.dll',GAME,units,GAME/'BepInEx/plugins/ByzantineUnits/units','installed'],build/'production_offline.log')
    assert 'ALL CHECKS PASSED' in production
    # Whole current installation plus all three candidate DLLs in one resolution environment.
    abi=delta/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll';report=build/'abi_candidate.json'
    run(['dotnet',abi,'--game',GAME,'--native','--quiet','--json',build/'abi_before.json'],build/'abi_before.log')
    cmd=['dotnet',abi,'--game',GAME,'--native','--quiet','--json',report]
    for name,new,*_ in replacements:cmd+=['--env',new,'--plugin',new]
    for p in (GAME/'BepInEx/plugins').rglob('*.dll'):
        if p.parent.name=='000shcdese' or any(p==GAME/'BepInEx/plugins'/name/(name+'.dll') for name,*_ in replacements):continue
        cmd+=['--plugin',p]
    run(cmd,build/'abi_candidate.log');assert read(report)['Summary']['Broken']==0
    rows=[]
    for name,new,old,version,info in replacements:
        for newfile,target,baseline in [(new,GAME/'BepInEx/plugins'/name/(name+'.dll'),old),(info,GAME/'BepInEx/plugins'/name/'info.json',BASE/('2_info.json' if name=='ByzantineUnits' else name+'_info.json'))]:
            assert sha(target)==sha(baseline),'Installed companion advanced: '+str(target)
            rows.append(dict(candidate=str(newfile),target=str(target),before_sha256=sha(baseline),sha256=sha(newfile)))
    deps.pinned(GAME,inventory)
    plan=dict(source_commit=commit,version='0.1.58',baseline_receipt_sha256=sha(BASE/'3_installed.json'),build_folder=str(source),units=str(units),rows=rows,game=str(GAME),build=str(build),checker=str(check),production=str(units/'checks/bin/Release/net9.0/UnitsChecks.dll'),abi=str(abi),dependency_inventory=inventory,dependency_checker=str(delta/'tools/dependencies/check_script_extender.ps1'),stack_checker=str(delta/'runtime/icon-bearer/checks/check_dependency_stack.ps1'),lock_api=str(delta/'tools/game_install/install_lock.py'),atlas_sha256=sha(GAME/'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer/manifest.json'))
    plan['promotable']=not args.offline_candidate
    roster_record=REPO/'runtime/roster-balance/installed.json'
    assert sha(roster_record)==sha(BASE/'4_installed.json'),'Roster source receipt advanced'
    plan['baseline_roster_receipt_sha256']=sha(roster_record)
    plan['currency']=read(currency)
    plan['tool_hashes']={k:sha(Path(plan[k])) for k in ['checker','production','abi','dependency_checker','stack_checker','lock_api']}
    (ROOT/'build_plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    fixtures=build/'installer_fixtures'
    run([sys.executable,owned/'test_install.py',fixtures],build/'installer_fixtures.log')
    fixture_receipt=fixtures/'receipt.json';assert all(c['passed'] for c in read(fixture_receipt)['cases'])
    plan['installer_fixtures']=str(fixture_receipt);plan['installer_fixtures_sha256']=sha(fixture_receipt)
    (ROOT/'build_plan.json').write_text(json.dumps(plan,indent=2)+'\n');print('PASS build '+commit)
if __name__=='__main__':main()
