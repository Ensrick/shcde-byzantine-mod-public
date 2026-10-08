"""Build the committed Vanguard delta over exact installed Sentinel R78 sources."""
import argparse,base64,hashlib,importlib.util,json,shutil,subprocess,tarfile,time,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def run(cmd,log):
    with log.open('w') as f:r=subprocess.run([str(x) for x in cmd],cwd=REPO,stdout=f,stderr=subprocess.STDOUT)
    text=log.read_text(errors='replace');assert r.returncode==0,(log,text[-5000:]);return text
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--plan',required=True,type=Path);ap.add_argument('--commit',required=True);ap.add_argument('--version',required=True);a=ap.parse_args()
    plan=read(a.plan);root=Path(plan['output']);record=REPO/'runtime/units/installed.json';receipt=read(record)
    assert sha(record)==plan['baseline_receipt_sha256'],'Concurrent installation: preserve/re-audit latest source first'
    game=Path(receipt['game']);plugin=game/'BepInEx/plugins/ByzantineUnits'
    assert sha(plugin/'ByzantineUnits.dll')==plan['baseline_dll_sha256']
    commit=subprocess.check_output(['git','rev-parse',a.commit],cwd=REPO,text=True).strip()
    build=root/('build_'+commit[:10]);build.mkdir(exist_ok=False);delta=build/'delta';delta.mkdir()
    archive=build/'sources.tar'
    # Windows Git's archive conversion otherwise expands LF blobs to CRLF.
    # Pin the export mode so source-integrity hashes refer to the committed bytes.
    run(['git','-c','core.autocrlf=false','archive','--format=tar','-o',archive,commit,'--','art/vanguard/game_ready_r124','art/vanguard/game_ready_r122/render.py',
        'runtime/units/src/EditorCheerSequence.cs','tools/dependencies/check_script_extender.ps1',
        'runtime/icon-bearer/checks/check_dependency_stack.ps1','art/sentinel/game_ready_r77/dependencies.py','tools/abi/AbiCheck','tools/abi/install_abi_migration.py','tools/game_install'],build/'archive.log')
    with tarfile.open(archive) as tar:tar.extractall(delta,filter='data')
    own=delta/'art/vanguard/game_ready_r124';inventory=read(own/'baseline_source_inventory.json')
    assert inventory['installed_version']==receipt['version'] and inventory['installed_dll_sha256']==plan['baseline_dll_sha256']
    for row in inventory['files']:assert sha(own/'baseline_source'/row['path'])==row['sha256']
    source=build/'src';shutil.copytree(own/'baseline_source',source)
    # Production checks also validate unchanged editor assets, retired guard
    # evidence and Cataphract recipe provenance. Freeze those test-only bytes
    # alongside the sources; never substitute live, mutable working-tree files.
    for row in read(own/'test_fixtures.json')['files']:
        path=source/row['path'];assert path.resolve().is_relative_to(source.resolve()) and not path.exists()
        data=base64.b64decode(row['base64'],validate=True)
        assert hashlib.sha256(data).hexdigest().upper()==row['sha256']
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    version=a.version
    assert tuple(map(int,version.split('.')))>tuple(map(int,receipt['version'].split('.'))),'Release must advance actual installed version'
    assert '## '+version+' (' in (own/'CHANGELOG.md').read_text(),'Commit exact release changelog first'
    run([sys.executable,own/'integrate.py','--source',source,'--old-version',receipt['version'],'--version',version],build/'integrate.log')
    units=source/'runtime/units'
    checker=delta/'tools/dependencies/check_script_extender.ps1';currency=build/'dependency_currency.json'
    run(['pwsh','-NoProfile','-File',checker,'-GamePath',game,'-OutputPath',currency],build/'dependency_currency.log')
    assert read(currency)['passed']
    stack_checker=delta/'runtime/icon-bearer/checks/check_dependency_stack.ps1';stack=build/'dependency_stack.json'
    run(['pwsh','-NoProfile','-File',stack_checker,'-GamePath',game,'-OutputPath',stack],build/'dependency_stack.log')
    spec=importlib.util.spec_from_file_location('dependencies',own/'dependencies.py')
    deps=importlib.util.module_from_spec(spec);spec.loader.exec_module(deps)
    dependencies=deps.inventory(game,units,stack)
    projects=[('runtime',units/'ByzantineUnits.csproj'),('production',units/'checks/UnitsChecks.csproj'),('scope',own/'checks/Checks.csproj'),('abi',delta/'tools/abi/AbiCheck/AbiCheck.csproj')]
    for name,project in projects:
        text=run(['dotnet','build',project,'-c','Release','--nologo','--no-incremental','-p:TreatWarningsAsErrors=true',f'-p:GameDir={game}',f'-p:SourceRevisionId={commit}'],build/(name+'_build.log'))
        assert '0 Warning(s)' in text and '0 Error(s)' in text
        print('BUILD PASS',name,flush=True)
    dll=units/'bin/Release/net481/ByzantineUnits.dll';scope=own/'checks/bin/Release/net9.0/Checks.dll';report=build/'compiled_scope.json'
    text=run(['dotnet',scope,plugin/'ByzantineUnits.dll',dll,game,receipt['version'],version,plan['baseline_dll_sha256'],report],build/'scope.log');print(text,flush=True)
    abi=delta/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
    def audit(candidate,label):
        cmd=['dotnet',abi,'--game',game,'--native','--quiet','--json',build/(label+'.json')]
        if candidate:
            cmd+=['--env',candidate,'--plugin',candidate]
            for p in sorted((game/'BepInEx/plugins').rglob('*.dll')):
                if p==plugin/'ByzantineUnits.dll' or p.is_relative_to(game/'BepInEx/plugins/000shcdese'):continue
                cmd+=['--plugin',p]
        text=run(cmd,build/(label+'.log'));assert read(build/(label+'.json'))['Summary']['Broken']==0;return text
    audit(None,'abi_baseline');print(audit(dll,'abi_candidate'),flush=True)
    assert sha(record)==plan['baseline_receipt_sha256'];deps.pinned(game,dependencies)
    result={'version':version,'sourceCommit':commit,'source':str(source),'run':str(build),'units':str(units),
        'dll':str(dll),'info':str(units/'info.json'),'dllSha256':sha(dll),'infoSha256':sha(units/'info.json'),
        'baselineDllSha256':plan['baseline_dll_sha256'],'baselineRecordSha256':plan['baseline_receipt_sha256'],
        'baselineAtlasSha256':plan['baseline_atlas_sha256'],'compiledScope':read(report),'dependencies':dependencies,
        'dependency_checker':str(checker),'dependency_checker_sha256':sha(checker),'dependency_stack_checker':str(stack_checker),
        'dependency_stack_checker_sha256':sha(stack_checker),'abicheck':str(abi),'abicheck_sha256':sha(abi),
        'install_lock_api':str(delta/'tools/game_install/install_lock.py'),'install_lock_sha256':sha(delta/'tools/game_install/install_lock.py'),
        'install_guard':str(delta/'tools/abi/install_abi_migration.py'),'install_guard_sha256':sha(delta/'tools/abi/install_abi_migration.py'),
        'dependency_currency':read(currency),'gameStarted':False}
    (root/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('BUILD READY',version,sha(dll),flush=True)

if __name__=='__main__':main()
