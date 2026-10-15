"""Build and check a committed R164 source candidate. Never stages or installs art.

The incomplete pilot has no release marker. The regular stage.py remains the
only release builder and refuses until the complete corrected bank is present.
"""
import argparse
import datetime
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

R = Path(__file__).resolve().parents[3]


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def run(args, log):
    result = subprocess.run([str(x) for x in args], cwd=R, capture_output=True,
                            text=True, encoding='utf-8', errors='replace')
    log.write_text(result.stdout + '\n' + result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(f'{args[0]} failed ({result.returncode}); see {log.name}')
    return result.stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--commit', required=True)
    parser.add_argument('--game', required=True)
    parser.add_argument('--out', required=True)
    a = parser.parse_args()
    commit = subprocess.check_output(['git', 'rev-parse', a.commit], cwd=R, text=True).strip()
    game = Path(a.game).resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    run(['pwsh', '-NoProfile', '-File', R / 'tools/dependencies/check_script_extender.ps1',
         '-GamePath', game, '-OutputPath', out / 'currency.json'], out / 'currency.txt')
    currency = json.loads((out / 'currency.json').read_bytes())
    assert currency['passed'], 'Official dependency currency is required'
    archive = subprocess.check_output(['git', 'archive', commit, 'runtime/border-rider-actions',
                                       'art/border_rider/production/r164'], cwd=R)
    source = out / 'committed'
    source.mkdir()
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(source, filter='data')
    own = source / 'runtime/border-rider-actions'
    fixture = out / 'actual-atlas-fixture'
    run([__import__('sys').executable, own / 'correction_r164/atlas_fixture.py',
         '--out', fixture], out / 'pilot-fixture.txt')
    assert not (fixture / 'layer-contract.tsv').exists(), 'Pilot must remain nonreleasable'
    run(['dotnet', 'build', own / 'BorderRiderActions.csproj', '-c', 'Release', '-v:q',
         '--no-incremental', f'-p:GameDir={game}', f'-p:SourceRevisionId={commit}',
         '-p:ContinuousIntegrationBuild=true', f'-p:PathMap={source}=/_/'], out / 'build.txt')
    checks = ['dotnet', 'run', '--project', own / 'checks/Checks.csproj', '--']
    # First check real installed interfaces without pretending the historical
    # bank's stale Preview pin is current. Then bind only an explicit fixture
    # to that validated dependency. It still has no corrected-release marker.
    run(checks + [game, 'test'], out / 'metadata.txt')
    contract_fixture = out / 'contract-fixture'
    shutil.copytree(fixture, contract_fixture)
    preview = game / 'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll'
    (contract_fixture / 'preview.sha256').write_text(sha(preview) + '\n')
    (contract_fixture / 'sha256.tsv').write_text(''.join(
        sha(p) + '\t' + p.relative_to(contract_fixture).as_posix() + '\n'
        for p in sorted(contract_fixture.rglob('*'))
        if p.is_file() and p.name != 'sha256.tsv'))
    assert not (contract_fixture / 'layer-contract.tsv').exists()
    run(checks + [game, 'test', contract_fixture], out / 'contracts.txt')
    run(checks + ['lifecycle', out / 'lifecycle-fixture'], out / 'lifecycle.txt')
    run(checks + ['r164', fixture], out / 'actual-atlas.txt')
    run(checks + ['r164-playback', out / 'playback_plan.json'], out / 'playback.txt')
    assert sha(out / 'playback_plan.json') == sha(own / 'correction_r164/evidence/playback_plan.json')
    run([__import__('sys').executable, own / 'correction_r164/test_release_gate.py'], out / 'release-gate.txt')
    dll = own / 'bin/Release/net481/ByzantineBorderRiderActions.dll'
    run(['dotnet', R / 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll',
         '--game', game, '--plugin', dll, '--native', '--quiet', '--json', out / 'abi.json'], out / 'abi.txt')
    references = {}
    for folder, names in (
        ('BepInEx/plugins/000shcdese', ['SHCDESE.dll']),
        ('BepInEx/core', ['BepInEx.dll', 'MonoMod.RuntimeDetour.dll', 'MonoMod.Utils.dll']),
        ('BepInEx/plugins/ByzantinePreview', ['ByzantinePreview.dll']),
        ('Stronghold Crusader Definitive Edition_Data/Managed', ['UnityEngine.dll',
         'UnityEngine.CoreModule.dll', 'UnityEngine.ImageConversionModule.dll',
         'Assembly-CSharp.dll', 'Noesis.NoesisGUI.dll'])):
        for name in names:
            path = game / folder / name
            references[path.relative_to(game).as_posix()] = sha(path)
    result = dict(schema='border-rider-r164-source-build/1', source_commit=commit,
                  checked_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  version=json.loads((own / 'info.json').read_bytes())['Version'],
                  dll_sha256=sha(dll), reference_hashes=references,
                  currency='currency.json', checks=['metadata.txt', 'contracts.txt', 'lifecycle.txt',
                  'actual-atlas.txt', 'playback.txt', 'release-gate.txt', 'abi.json'],
                  installed=False, full_art_bank=False,
                  boundary='Committed source build/actual metadata/simulated lifecycle/native pilot. Contract fixture uses historical other tracks and a fresh explicitly test-only Preview pin; no release marker, installation, live activation or pixel acceptance.')
    (out / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('PASS committed source candidate', commit, result['dll_sha256'], 'NOT INSTALLED')


if __name__ == '__main__':
    main()
