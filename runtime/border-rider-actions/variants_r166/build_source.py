"""Read-only committed runtime build/checks. Never packages or installs artwork."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile

R = Path(__file__).resolve().parents[3]


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def run(args, out):
    result = subprocess.run([str(v) for v in args], cwd=R, capture_output=True, text=True, encoding='utf8', errors='replace')
    out.write_text(result.stdout + '\n' + result.stderr, encoding='utf8')
    assert result.returncode == 0, 'Check failed; exact output preserved: ' + str(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--commit', required=True)
    ap.add_argument('--game', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    commit = subprocess.check_output(['git', 'rev-parse', a.commit], cwd=R, text=True).strip()
    out = a.out.resolve()
    assert out.is_relative_to((R / 'runtime/border-rider-actions/variants_r166/_work').resolve())
    out.mkdir(parents=True, exist_ok=False)
    game = a.game.resolve()
    installed = game / 'BepInEx/plugins/ByzantineBorderRiderActions'
    before = {p.relative_to(installed).as_posix(): sha(p) for p in installed.rglob('*') if p.is_file()}
    run(['pwsh', '-NoProfile', '-File', R / 'tools/dependencies/check_script_extender.ps1', '-GamePath', game, '-OutputPath', out / 'currency.json'], out / 'currency.txt')
    assert json.loads((out / 'currency.json').read_bytes())['passed']
    archive = out / 'source.tar'
    subprocess.run(['git', 'archive', '--format=tar', '--output=' + str(archive), commit, 'runtime/border-rider-actions'], cwd=R, check=True)
    source = out / 'committed'
    source.mkdir()
    with tarfile.open(archive) as tar:
        tar.extractall(source, filter='data')
    own = source / 'runtime/border-rider-actions'
    run(['dotnet', 'build', own / 'BorderRiderActions.csproj', '-c', 'Release', '--no-incremental', '-v:q', '-p:GameDir=' + str(game), '-p:SourceRevisionId=' + commit, '-p:ContinuousIntegrationBuild=true', '-p:PathMap=' + str(source) + '=/_/'], out / 'build.txt')
    checks = ['dotnet', 'run', '--project', own / 'checks/Checks.csproj', '--']
    run(checks + [game, 'test'], out / 'metadata-routing.txt')
    run(checks + ['r166-variants'], out / 'variant-runtime.txt')
    run(checks + ['lifecycle', out / 'lifecycle'], out / 'lifecycle.txt')
    run(['dotnet', 'run', '--project', own / 'variants_r166/StateChecks.csproj', '-c', 'Release'], out / 'variant-state.txt')
    run([sys.executable, own / 'variants_r166/check_contract.py', out / 'lifecycle/art', out / 'promotion-checks.json'], out / 'promotion-checks.txt')
    dll = own / 'bin/Release/net481/ByzantineBorderRiderActions.dll'
    run(['dotnet', R / 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll', '--game', game, '--plugin', dll, '--native', '--quiet', '--json', out / 'abi.json'], out / 'abi.txt')
    after = {p.relative_to(installed).as_posix(): sha(p) for p in installed.rglob('*') if p.is_file()}
    assert before == after, 'Live addon changed during checks; no write by this builder'
    record = dict(schema='border-rider-r166-source-checks/1', source_commit=commit, checked_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        version=json.loads((own / 'info.json').read_bytes())['Version'], dll_sha256=sha(dll),
        checks={p.name: sha(p) for p in out.iterdir() if p.is_file() and p.suffix in ['.txt', '.json']},
        protected_installed_files=len(before), protected_installed_unchanged=True,
        review='self-audit; named fake native/archive/Unity boundaries; actual installed metadata and ABI inspected',
        native_variant_export_proven=False, full_art_package=False, installed=False, game_started=False)
    (out / 'RESULT.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf8')
    print('PASS COMMITTED R166 SOURCE CHECKS', commit, 'not a release; no game writes or launch')


if __name__ == '__main__':
    main()
