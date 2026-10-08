"""Build a committed narrow delta over the exact installed source snapshot."""
import argparse,hashlib,json,subprocess,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r77')
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,log,cwd=REPO):
    with log.open('w') as out:p=subprocess.run([str(x) for x in cmd],cwd=cwd,stdout=out,stderr=subprocess.STDOUT)
    assert p.returncode==0,(log.name,log.read_text(errors='replace')[-3500:])
    return log.read_text(errors='replace')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);args=ap.parse_args()
    commit=subprocess.check_output(['git','rev-parse',args.commit],cwd=REPO,text=True).strip()
    before=read(REPO/'runtime/units/installed.json');snapshot=read(ROOT/'installed_preserved/receipt.json')
    assert sha(REPO/'runtime/units/installed.json')==snapshot['receipt_sha256'],'Installed source changed; collect/re-audit latest baseline'
    game=Path(before['game']);plugin=game/'BepInEx/plugins/ByzantineUnits'
    for r in snapshot['files']:assert sha(plugin/r['path'])==r['sha256'],r['path']
    old=before['version'];v=[int(n) for n in old.split('.')];v[-1]+=1;version='.'.join(str(n) for n in v)
    build=ROOT/('build_final_'+commit[:10]+'_from_'+snapshot['files'][0]['sha256'][:10]);assert not build.exists(),'Preserve previous build';build.mkdir()
    archive=build/'delta.tar'
    run(['git','archive','--format=tar','-o',archive,commit,'--','art/sentinel/game_ready_r77','tools/dependencies/check_script_extender.ps1','runtime/icon-bearer/checks/check_dependency_stack.ps1','tools/abi/AbiCheck','tools/game_install'],build/'archive.log')
    delta=build/'delta';delta.mkdir()
    with tarfile.open(archive) as tar:
        for member in tar.getmembers():assert (delta/member.name).resolve().is_relative_to(delta.resolve())
        tar.extractall(delta,filter='data')
    owned=delta/'art/sentinel/game_ready_r77';source=build/'src'
    dependency_receipt=build/'dependency_currency.json'
    run(['pwsh','-NoProfile','-File',delta/'tools/dependencies/check_script_extender.ps1','-GamePath',game,'-OutputPath',dependency_receipt],build/'dependency_currency.log')
    dependency=read(dependency_receipt);assert dependency['passed']
    source_inventory=read(ROOT/'installed_preserved/source_inventory.json');baseline=Path(source_inventory['preserved_folder'])
    assert source_inventory['installed_version']==old and source_inventory['source_commit']==before['sourceCommit']
    expected={r['path']:r['sha256'] for r in source_inventory['files']}
    actual={p.relative_to(baseline).as_posix():sha(p) for p in baseline.rglob('*') if p.is_file()}
    assert actual==expected,'Preserved installed source snapshot changed'
    run([sys.executable,owned/'prepare_integration.py','--baseline',baseline,'--out',source,'--old-version',old,'--version',version,'--repo',REPO],build/'prepare.log')
    units=source/'runtime/units'
    import importlib.util
    dep_spec=importlib.util.spec_from_file_location('dependencies',owned/'dependencies.py');deps=importlib.util.module_from_spec(dep_spec);dep_spec.loader.exec_module(deps)
    stack_checker=delta/'runtime/icon-bearer/checks/check_dependency_stack.ps1'
    stack_receipt=build/'dependency_stack.json'
    run(['pwsh','-NoProfile','-File',stack_checker,'-GamePath',game,'-OutputPath',stack_receipt],build/'dependency_stack.log')
    dependency_inventory=deps.inventory(game,units,REPO/'runtime/dependencies/review-evidence/se-2.14.0-20261008/install.json',stack_receipt)
    for name,project in [('runtime',units/'ByzantineUnits.csproj'),('production_checks',units/'checks/UnitsChecks.csproj'),('compiled_checks',owned/'checks/Checks.csproj')]:
        output=run(['dotnet','build',project,'-c','Release','--nologo','--no-incremental','-p:TreatWarningsAsErrors=true',f'-p:GameDir={game}'],build/(name+'_build.log'))
        assert '0 Warning(s)' in output and '0 Error(s)' in output,name
    dll=units/'bin/Release/net481/ByzantineUnits.dll';checker=owned/'checks/bin/Release/net9.0/Checks.dll'
    oldse=REPO/'_work/dependencies/se-2.12.0-rollback-20261008-r1/BepInEx/plugins/000shcdese/SHCDESE.dll'
    assert sha(oldse).upper()=='D7013CE2C112F0189458DA8D6D2A739D1F05BB05271B6FCA3C10F084AD5A12B0'
    run(['dotnet',checker,plugin/'ByzantineUnits.dll',dll,game,old,version,build/'checks',oldse],build/'compiled_checks.log')
    plan={'schema':'sentinel_r77_build/1','source_commit':commit,'baseline_version':old,'version':version,'baseline_receipt_sha256':snapshot['receipt_sha256'],'baseline_dll_sha256':sha(plugin/'ByzantineUnits.dll'),'baseline_atlas_sha256':sha(plugin/'units/Sentinel/body_archer/manifest.json'),'build_folder':str(source),'units':str(units),'dll':str(dll),'dll_sha256':sha(dll),'info':str(units/'info.json'),'info_sha256':sha(units/'info.json'),'production_checks':str(units/'checks/bin/Release/net9.0/UnitsChecks.dll'),'compiled_checks':read(build/'checks/checks.json'),'built_from':'Committed R77 Sentinel cosmetic delta and approved R72 melee over exact installed '+old+' source snapshot; unrelated Fire Siphoner/Garrison/gameplay/audio preserved','game_started':False,'author_game_acceptance':'pending','created_epoch':time.time()}
    assert sha(game/dependency['installedRelativePath']).upper()==dependency['installedSha256'],'Dependency changed during build'
    plan['dependency_currency']=dependency
    deps.pinned(game,dependency_inventory);plan['dependency_inventory']=dependency_inventory
    plan['dependency_checker']=str(delta/'tools/dependencies/check_script_extender.ps1')
    plan['dependency_checker_sha256']=sha(Path(plan['dependency_checker']))
    abi_project=delta/'tools/abi/AbiCheck/AbiCheck.csproj'
    output=run(['dotnet','build',abi_project,'-c','Release','--nologo','--no-incremental','-p:TreatWarningsAsErrors=true'],build/'abi_build.log')
    assert '0 Warning(s)' in output and '0 Error(s)' in output
    abicheck=abi_project.parent/'bin/Release/net9.0/AbiCheck.dll'
    baseline_abi=build/'abi_installed_before.json'
    baseline_result=subprocess.run(['dotnet',str(abicheck),'--game',str(game),'--native','--quiet','--json',str(baseline_abi)],capture_output=True,text=True)
    (build/'abi_installed_before.log').write_text(baseline_result.stdout+baseline_result.stderr,encoding='utf-8')
    baseline_data=read(baseline_abi)
    broken=[p for p in baseline_data['Plugins'] if p['Status'] in ('BROKEN','ERROR')]
    assert len(broken)==1 and broken[0]['Assembly'].startswith('ByzantineUnits '),'Unexpected other broken plugin; coordinate its owner before deployment'
    assert baseline_result.returncode!=0,'Expected installed SE-ABI RED result absent'
    abi_report=build/'abi_candidate.json';cmd=['dotnet',abicheck,'--game',game,'--native','--quiet','--env',dll,'--json',abi_report,'--plugin',dll]
    for p in sorted((game/'BepInEx/plugins').rglob('*.dll')):
        if p.resolve()==(plugin/'ByzantineUnits.dll').resolve() or p.is_relative_to(game/'BepInEx/plugins/000shcdese'):continue
        cmd+=['--plugin',p]
    abi_output=run(cmd,build/'abi_candidate.log');assert 'PASS' in abi_output and read(abi_report)['Summary']['Broken']==0
    plan['abicheck']=str(abicheck);plan['abicheck_sha256']=sha(abicheck)
    plan['abi_candidate_summary']=read(abi_report)['Summary']
    plan['abi_installed_before_summary']=baseline_data['Summary']
    plan['dependency_stack_checker']=str(stack_checker);plan['dependency_stack_checker_sha256']=sha(stack_checker)
    plan['install_lock_api']=str(delta/'tools/game_install/install_lock.py');plan['install_lock_api_sha256']=sha(Path(plan['install_lock_api']))
    assert sha(REPO/'runtime/units/installed.json')==snapshot['receipt_sha256'],'Installed baseline changed during build'
    for r in snapshot['files']:assert sha(plugin/r['path'])==r['sha256'],r['path']
    deps.pinned(game,dependency_inventory)
    (ROOT/'build_plan.json').write_text(json.dumps(plan,indent=2)+'\n');print(json.dumps({k:plan[k] for k in ('source_commit','baseline_version','version','dll_sha256')}))
if __name__=='__main__':main()
