"""Build committed Vanguard shape routing over frozen actual installed sources.

Offline only. Carry the compiled quiet-UI/sound removals forward and compare
against the actual live quiet DLL. Never compile unrelated dirty unit sources.
Art export/review and installation are separate gates.
"""
import argparse, hashlib, io, json, shutil, subprocess, tarfile
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parents[2]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text(encoding='utf-8-sig'))

def run(args, log):
    result = subprocess.run(list(map(str, args)), cwd=R, capture_output=True,
                            text=True, encoding='utf-8', errors='replace')
    log.write_text(result.stdout+result.stderr, encoding='utf-8')
    assert result.returncode == 0, (str(log), result.stdout[-2000:], result.stderr[-2000:])

def export(ref, paths, out):
    archive = subprocess.check_output(['git','archive','--format=tar',ref,'--',*paths], cwd=R)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            assert (out/member.name).resolve().is_relative_to(out.resolve())
        tar.extractall(out, filter='data')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-plan', type=Path, required=True)
    ap.add_argument('--commit', required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    plan = read(a.base_plan)
    game, plugin = Path(plan['game']), Path(plan['plugin'])
    live = plugin/'ByzantineUnits.dll'
    assert sha(live) == plan['baseline_dll_sha256'], 'live Units changed: rebase before building'
    assert sha(live) == '7791e0e35ba4a25902a0de5bdc998aaa9943474453bb53eef2848e6458edf734'
    commit = subprocess.check_output(['git','rev-parse',a.commit],cwd=R,text=True).strip()
    own = H.relative_to(R).as_posix()
    frozen_tool = subprocess.check_output(['git','show',commit+':'+own+'/build_candidate.py'],cwd=R)
    assert frozen_tool.replace(b'\r\n',b'\n') == Path(__file__).read_bytes().replace(b'\r\n',b'\n')
    out = a.out.resolve(); out.mkdir(parents=True,exist_ok=False)
    run(['pwsh','-NoProfile','-File',R/'tools/dependencies/check_script_extender.ps1',
         '-GamePath',game,'-OutputPath',out/'dependencies.json'],out/'dependencies.log')
    assert read(out/'dependencies.json')['passed']
    export(commit,[own,'art/vanguard/game_ready_r135/baseline_source',
                   'art/vanguard/game_ready_r135/baseline_source_inventory.json',
                   'art/vanguard/game_ready_r135/checks/CompiledScope.cs',
                   'art/vanguard/game_ready_r135/checks/CompiledScope.csproj'],out/'committed')
    delta = out/'committed'/own
    old = out/'committed/art/vanguard/game_ready_r135'
    source = out/'src'; shutil.copytree(old/'baseline_source',source)
    inventory = read(old/'baseline_source_inventory.json')
    retained = Path(plan['output'])/'baseline_source'
    for rel,digest in inventory.items():
        file = source/rel
        if sha(file) != digest:
            assert file.read_bytes().replace(b'\r\n',b'\n') == (retained/rel).read_bytes().replace(b'\r\n',b'\n'), rel
    units = source/'runtime/units'
    for file in (delta/'src').glob('*.cs'): shutil.copy2(file,units/'src'/file.name)
    version = '0.1.66'
    for rel in ('src/UnitsPlugin.cs','ByzantineUnits.csproj','info.json'):
        file = units/rel; text = file.read_text(encoding='utf-8-sig')
        assert plan['baseline_version'] in text
        file.write_text(text.replace(plan['baseline_version'],version),encoding='utf-8')
    changes = [rel for rel in inventory if (source/rel).read_bytes().replace(b'\r\n',b'\n') !=
               (retained/rel).read_bytes().replace(b'\r\n',b'\n')]
    assert set(changes) == {'runtime/units/src/UnitPlacement.cs','runtime/units/src/UnitSprites.cs',
                            'runtime/units/src/UnitsPlugin.cs','runtime/units/ByzantineUnits.csproj',
                            'runtime/units/info.json'}, changes
    run(['dotnet','build',units/'ByzantineUnits.csproj','-c','Release','-nologo','-v','q',
         '-p:GameDir='+str(game),'-p:SourceRevisionId='+commit,'-p:ContinuousIntegrationBuild=true',
         '-p:PathMap='+str(out)+'=/_/'],out/'build.log')
    original = units/'bin/Release/net481/ByzantineUnits.dll'
    quarantine_ref = 'ff3cefd2fbc71ee4a5cf9b24dcd6a1b5501f4619'
    export(quarantine_ref,['runtime/combat-audio/quarantine'],out/'quarantine_source')
    q = out/'quarantine_source/runtime/combat-audio/quarantine'
    recipe = read(q/'units-quiet-recipe.json')
    recipe.update(BeforeSHA256=sha(original),BeforeVersion=version,AfterVersion=version)
    recipe_path = out/'quiet_recipe.json';recipe_path.write_text(json.dumps(recipe,indent=2)+'\n')
    run(['dotnet','build',q/'QuarantineTool.csproj','-c','Release','-nologo','-v','q'],out/'quarantine_build.log')
    helper = Path(plan['output'])/'quarantine_rebase_ff3cefd2fb/src/runtime/combat-audio/quarantine/quiet-ui/bin/Release/net481/QuietUI.dll'
    assert sha(helper) == '07e57985005d831c4d71349613864895f43c9387ebf1943c048e322ab601957c'
    tool = q/'bin/Release/net9.0/QuarantineTool.dll'; candidate = out/'ByzantineUnits.dll'
    for mode in ('patch','test'):
        run(['dotnet',tool,mode,game,original,candidate,recipe_path,out/(mode+'_scope.json'),helper],out/(mode+'.log'))
    checker = out/'scope_checker';shutil.copytree(old/'checks',checker)
    file = checker/'CompiledScope.cs'
    file.write_text(file.read_text().replace('.Replace("0.1.65","RELEASE")',
                                           '.Replace("0.1.65","RELEASE").Replace("0.1.66","RELEASE")'))
    run(['dotnet','build',checker/'CompiledScope.csproj','-c','Release','-nologo','-v','q',
         '-p:GameDir='+str(game)],out/'scope_build.log')
    run(['dotnet',checker/'bin/Release/net9.0/CompiledScope.dll',live,candidate,out/'compiled_scope.json'],out/'scope.log')
    assert not read(out/'compiled_scope.json')['unexpectedDifferences']
    bow = read(R/'runtime/combat-audio/BOW_SOUND_INSTALL_2026-10-09.json')
    for rel,row in bow['files'].items(): assert sha(game/rel) == row['after']
    for rel in ('ByzantineCombatAudio/ShieldHits.dat','ByzantineUnits/ArmorOrders.dat',
                'ByzantinePreview/SpearAudio/SpearImpacts.dat'):
        assert not (game/'BepInEx/plugins'/rel).exists(), 'withdrawn pack restored'
    assert sha(live) == plan['baseline_dll_sha256'], 'live Units changed during build'
    result = {'schema':'vanguard-r137-offline-runtime/1','version':version,'sourceCommit':commit,
              'dll':str(candidate),'dllSha256':sha(candidate),'info':str(units/'info.json'),
              'infoSha256':sha(units/'info.json'),'baselineDllSha256':sha(live),
              'quarantineSourceCommit':quarantine_ref,'quarantineHelperSha256':sha(helper),
              'changedBaselineFiles':changes,'newSource':['VanguardShieldState.cs','VanguardShapeState.cs'],
              'installed':False,'promotionReady':False,
              'remaining':'Complete18 actual shape/paint banks, receiving action/mask/pixel review, candidate/whole native ABI and guarded transaction.'}
    (out/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS offline quarantine-preserving candidate; art/promotion gates remain open:',sha(candidate))

if __name__ == '__main__':
    main()
