"""Prepare a receipted six-file update; preserve installed assets and the SDK."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, shutil, datetime

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STRUCTURES = ROOT.parent / 'stronghold-static-preview'
SDK = ROOT.parent / 'shcde-script-extender'
OUT = HERE / 'recruitment-release'
OUT.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
units_old = json.loads((ROOT / 'runtime/units/installed.json').read_text())
baseline = Path(units_old['buildFolder'])
game = Path(json.loads((HERE / 'armorer_ui_installed.json').read_text())['game'])
# Rebase onto the latest RECEIPTED installed export, never another worker's
# unfinished combat changes in the shared checkout.
working_version = json.loads((ROOT/'runtime/units/info.json').read_text())['Version']
units_version = '0.1.' + str(max(int(units_old['version'].split('.')[2]), int(working_version.split('.')[2])) + 1)
unitroot = OUT / ('units-source-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
shutil.copytree(baseline, unitroot, ignore=shutil.ignore_patterns('bin','obj','.git'))
units_allowed = {'runtime/units/src/GarrisonReceiptBridge.cs', 'runtime/units/src/GarrisonEquipmentContract.cs',
                 'runtime/units/src/UnitsPlugin.cs', 'runtime/units/ByzantineUnits.csproj', 'runtime/units/info.json'}
for relative in ['runtime/units/src/GarrisonReceiptBridge.cs','runtime/units/src/GarrisonEquipmentContract.cs']:
    shutil.copyfile(ROOT/relative, unitroot/relative)
for relative in ['runtime/units/ByzantineUnits.csproj','runtime/units/src/UnitsPlugin.cs','runtime/units/info.json']:
    p=unitroot/relative
    p.write_text(p.read_text(encoding='utf-8-sig').replace(units_old['version'], units_version),encoding='utf-8')

def run(name, args, cwd):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    (OUT / (name + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(f'{name} failed: {result.stdout[-2500:]} {result.stderr[-2500:]}')
    return result.stdout

for name, project, cwd in [
    ('armorer-build', 'runtime/economy/ByzantineArmorerUI.csproj', ROOT),
    ('units-build', 'runtime/units/ByzantineUnits.csproj', unitroot),
    ('garrison-build', 'StrongholdStaticPreview.csproj', STRUCTURES)]:
    text = run(name, ['dotnet', 'build', project, '-c', 'Release', '--nologo'], cwd)
    assert '0 Warning(s)' in text and '0 Error(s)' in text
garrison = run('garrison-checks', ['dotnet', 'run', '--project', 'native-integration/checks/NativeIntegrationChecks.csproj', '-c', 'Release', '--no-restore'], STRUCTURES)
count = int(re.search(r'PASS: (\d+) production-source', garrison)[1])
assert count >= 1512
run('economy-checks', ['dotnet', 'run', '--project', 'runtime/economy/armorer-ui-checks/ArmorerUIChecks.csproj', '-c', 'Release', '--no-restore'], ROOT)
run('receipt-checks', ['dotnet', 'run', '--project', 'runtime/units/receipt-checks/ReceiptChecks.csproj', '-c', 'Release', '--no-restore'], ROOT)
assert 'ALL CHECKS PASSED' in run('units-checks', ['dotnet', 'run', '--project', 'runtime/units/checks/UnitsChecks.csproj', '-c', 'Release', '--', str(game), str(unitroot/'runtime/units'), str(ROOT/'runtime/preview/out'), 'source'], unitroot)
run('armorer-package', [sys.executable, str(HERE / 'build_armorer_ui_package.py')], ROOT)

old = json.loads((STRUCTURES / 'native-integration-installed.json').read_text())
game = Path(json.loads((HERE / 'armorer_ui_installed.json').read_text())['game'])
plugins = game / 'BepInEx/plugins'
assert sha(Path(old['sdk'])) == old['sdkSha256'].lower()
# The production SDK used by the controlled tests is exactly the receipted installed source.
for entry in old['sourceInputs']:
    path = Path(entry['path'])
    if path.is_relative_to(SDK):
        assert sha(path) == entry['sha256'].lower(), f'Unrelated SDK source change: {path}'
sources = set()
for folder in [ROOT / 'runtime/economy/armorer-ui', unitroot / 'runtime/units/src', STRUCTURES / 'src',
               STRUCTURES / 'native-integration/checks']:
    sources.update(folder.glob('*.cs'))
sources.update(unitroot / path for path in ['runtime/units/ByzantineUnits.csproj','runtime/units/info.json',
    'runtime/units/assets/fire_siphoner_sockets.tsv','runtime/fire-siphoner-flame/FlamePlan.cs',
    'runtime/shared/HorseCoatState.cs','runtime/shared/CataphractVariantState.cs'])
sources.update(ROOT/path for path in ['runtime/economy/ByzantineArmorerUI.csproj','runtime/economy/armorer-ui/info.json',
    'runtime/units/src/GarrisonReceiptBridge.cs','runtime/units/src/GarrisonEquipmentContract.cs'])
# Unit runtime inputs outside this correction must match the installed build export.
for path in sorted(sources):
    if path.is_relative_to(unitroot):
        relative = path.relative_to(unitroot).as_posix()
        if relative not in units_allowed:
            prior = baseline / relative
            # Git exports and the working checkout can have different CRLF/LF.
            equal = prior.exists() and (path.read_text(encoding='utf-8-sig') == prior.read_text(encoding='utf-8-sig')
                if path.suffix in {'.cs','.csproj','.json','.tsv'} else sha(path) == sha(prior))
            assert equal, f'Unrelated unit input changed: {relative}'
sources.update([STRUCTURES/'StrongholdStaticPreview.csproj', STRUCTURES/'info.json',
    STRUCTURES/'native-integration/checks/NativeIntegrationChecks.csproj',
    ROOT/'runtime/economy/recruitment-fixture/MediumRecruitmentFixture.csproj',
    ROOT/'runtime/economy/armorer-ui-checks/ArmorerUIChecks.csproj',
    ROOT/'runtime/units/receipt-checks/ReceiptChecks.csproj',
    SDK/'src/SHCDESE.BepInEx/API/GameRecruitmentAPI.cs',
    SDK/'src/SHCDESE.BepInEx/API/GameSimulationAPI.cs', Path(__file__), HERE/'install_medium_recruitment.ps1'])
sources.update(Path(entry['path']) for entry in old['sourceInputs'] if Path(entry['path']).is_relative_to(SDK))
sources.update((ROOT/'runtime/economy/armorer-ui-checks').glob('*.cs'))
files=[]
for name, version, dll, info in [
    ('ByzantineArmorerUI','0.2.4',HERE/'bin/Release/net481/ByzantineArmorerUI.dll',HERE/'armorer-ui/info.json'),
    ('ByzantineUnits',units_version,unitroot/'runtime/units/bin/Release/net481/ByzantineUnits.dll',unitroot/'runtime/units/info.json'),
    ('StrongholdStaticPreview','0.5.4',STRUCTURES/'bin/Release/net481/StrongholdStaticPreview.dll',STRUCTURES/'info.json')]:
    assert json.loads(info.read_text())['Version'] == version
    for source in [dll,info]:
        target=plugins/name/source.name
        files.append({'source':str(source),'target':str(target),'sha256':sha(source),
                      'baselineSha256':sha(target),'bytes':source.stat().st_size,'plugin':name,'version':version})
record={'schema':'medium_recruitment_release/1','files':files,
    'unitsVersion':units_version,'unitsBuildRoot':str(unitroot),'unitsBaselineVersion':units_old['version'],
    'unitsBaselineCommit':units_old.get('sourceCommit'),'unitsBaselineDllSha256':next(x['sha256'] for x in units_old['files'] if x['path']=='ByzantineUnits.dll'),
    'sourceInputs':[{'path':str(p),'sha256':sha(p)} for p in sorted(sources)],
    'sdk':old['sdk'],'sdkSha256':old['sdkSha256'], 'nativeSha256':old['nativeSha256'],
    'controlledChecks':count,'liveGameVerified':False,
    'armorerManifestSha256':sha(HERE/'package/manifest.json'),
    'checks':'Three zero-warning builds; production-source Garrison/SDK checks execute real Medium state and reflection API; market/recruit/sell/rebuy, bulk exhaustion, ownership, stale requests, failed purchase, save/load, V2 unit receipts. Existing economy, unit metadata/art/audio and Varangian receipt checks pass. SDK and unrelated unit sources preserved.'}
(OUT/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
print(f'Validated coordinated update: six DLL/metadata files, {count} controlled integration checks; SDK/art unchanged; live acceptance pending.')
