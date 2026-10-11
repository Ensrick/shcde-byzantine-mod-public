"""Versioned .67 presentation-only binary delta over the actual failed .66.

Compile donor code from frozen committed source; transplant ONLY two drawing
callers, one new exact read-only motion method, and VanguardGait. Preserve the
real baseline's Sentinel R80, sound removals and all nonowned compiled methods.
This command cannot install, launch the game or control the desktop.
"""
import argparse,hashlib,io,json,shutil,subprocess,tarfile
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
FROZEN='3132995fe58c6879d65f24795ea324fa53df60c8'
BASE_SHA='eb57a0a55fd6ca439e6d5da5d1b00a1ed98fac2d1422ff390f6a1f35c90f223c'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def export(ref,paths,out):
    raw=subprocess.check_output(['git','archive','--format=tar',ref,'--',*paths],cwd=R)
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        assert all((out/m.name).resolve().is_relative_to(out.resolve()) for m in t.getmembers())
        t.extractall(out,filter='data')
def run(args,log,red=False):
    p=subprocess.run(list(map(str,args)),cwd=R,capture_output=True,text=True,encoding='utf8',errors='replace')
    log.write_text(p.stdout+p.stderr,encoding='utf8')
    assert (p.returncode==2 if red else p.returncode==0),(log,p.returncode,p.stdout[-1400:],p.stderr[-1400:])
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--captured',type=Path,required=True);a=ap.parse_args()
    game=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
    baseline=a.captured/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
    live=game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
    assert sha(baseline)==BASE_SHA and sha(live)==BASE_SHA,'Baseline advanced; preserve/rebase instead of replacing'
    commit=subprocess.check_output(['git','rev-parse',a.commit],cwd=R,text=True).strip()
    own=H.relative_to(R).as_posix()
    frozen=subprocess.check_output(['git','show',commit+':'+own+'/build_gait_candidate.py'],cwd=R)
    assert frozen.replace(b'\r\n',b'\n')==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    run(['pwsh','-NoProfile','-File',R/'tools/dependencies/check_script_extender.ps1','-GamePath',game,'-OutputPath',out/'dependencies.json'],out/'dependencies.log')
    assert json.loads((out/'dependencies.json').read_text())['passed']
    export(commit,[own],out/'committed');delta=out/'committed'/own
    export(FROZEN,['art/vanguard/game_ready_r135/baseline_source','art/vanguard/game_ready_r137/src'],out/'frozen')
    source=out/'donor_source';shutil.copytree(out/'frozen/art/vanguard/game_ready_r135/baseline_source',source)
    units=source/'runtime/units'
    for folder in (out/'frozen/art/vanguard/game_ready_r137/src',delta/'src'):
        for file in folder.glob('*.cs'):shutil.copy2(file,units/'src'/file.name)
    project=units/'ByzantineUnits.csproj';text=project.read_text();start=text.index('<Version>')+9;end=text.index('</Version>',start)
    project.write_text(text[:start]+'0.1.66'+text[end:],encoding='utf8')
    run(['dotnet','build',project,'-c','Release','-nologo','-v','q','-p:GameDir='+str(game),'-p:SourceRevisionId='+commit],out/'donor_build.log')
    donor=units/'bin/Release/net481/ByzantineUnits.dll'
    run(['dotnet','build',delta/'GaitTool.csproj','-c','Release','-nologo','-v','q','-o',out/'tool'],out/'tool_build.log')
    tool=out/'tool/VanguardR139GaitTool.dll';candidate=out/'ByzantineUnits.dll'
    run(['dotnet',tool,'regression',game,baseline,out/'baseline_red.json'],out/'baseline_red.log',red=True)
    run(['dotnet',tool,'patch',game,baseline,donor,candidate],out/'patch.log')
    run(['dotnet',tool,'scope',game,baseline,candidate,donor,out/'scope.json'],out/'scope.log')
    run(['dotnet',tool,'regression',game,candidate,out/'gait_green.json'],out/'gait_green.log')
    info=json.loads((game/'BepInEx/plugins/ByzantineUnits/info.json').read_text());info['version']='0.1.67'
    (out/'info.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
    assert sha(live)==BASE_SHA,'Live baseline advanced during offline build'
    record={'schema':'vanguard-r139-gait-candidate/1','sourceCommit':commit,'failedBaseline':BASE_SHA,
            'candidateSHA256':sha(candidate),'infoSHA256':sha(out/'info.json'),
            'version':'0.1.67','installed':False,'promotionReady':False,
            'scope':'Read-only exact Vanguard default walk/faster-only run and capped final-assignment provenance diagnostics. No stats, ammo, depot, art bank or audio changes.',
            'remaining':'Production entry/lifecycle native motion-read fixture, independent review, current whole ABI/coexistence and full required art/ammo release coverage; author live acceptance.'}
    (out/'build.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    print('PASS offline compiled gait candidate; NOT INSTALLED:',record['candidateSHA256'])
if __name__=='__main__':main()
