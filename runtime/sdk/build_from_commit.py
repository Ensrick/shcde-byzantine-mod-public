"""Build ByzantineSdk.dll reproducibly from a commit (never from the working tree).

    py -3 runtime/sdk/build_from_commit.py --commit <sha> --out <dir> [--game <game dir>] [--api-shared <APIShared.dll>]

Exports runtime/sdk at <commit> with git archive into a fresh temporary folder, builds Release with the
commit stamped into AssemblyInformationalVersion and every source path mapped to /_/, so two builds of
the same commit and dependency bytes are byte-identical anywhere. Copies ByzantineSdk.dll and info.json to <out> and prints
their SHA-256 and a new-files.json for tools/abi/install_abi_migration.py.
"""
import argparse, hashlib, io, json, os, shutil, subprocess, tarfile, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--commit', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--game')
    ap.add_argument('--api-shared', type=Path)
    a = ap.parse_args()
    commit = subprocess.run(['git', '-C', str(REPO), 'rev-parse', a.commit], capture_output=True, text=True, check=True).stdout.strip()
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='byzsdk-') as tmp:
        data = subprocess.run(['git', '-C', str(REPO), 'archive', commit, 'runtime/sdk'], capture_output=True, check=True).stdout
        tarfile.open(fileobj=io.BytesIO(data)).extractall(tmp, filter='data')
        proj = Path(tmp) / 'runtime' / 'sdk'
        cmd = ['dotnet', 'build', str(proj / 'ByzantineSdk.csproj'), '-c', 'Release', '-nologo', '-v', 'q', '--no-incremental',
               f'-p:SourceRevisionId={commit}', '-p:ContinuousIntegrationBuild=true', f'-p:PathMap={tmp}=/_/']
        if a.game:
            cmd.append(f'-p:GameDir={a.game}')
        if a.api_shared:
            cmd.append(f'-p:ApiSharedPath={a.api_shared.resolve(strict=True)}')
        build_env = os.environ.copy()
        build_env.update(
            DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',
            DOTNET_GENERATE_ASPNET_CERTIFICATE='false',
        )
        b = subprocess.run(cmd, capture_output=True, text=True, env=build_env)
        if b.returncode != 0:
            raise SystemExit('build failed:\n' + b.stdout[-4000:])
        dll = proj / 'bin' / 'Release' / 'net481' / 'ByzantineSdk.dll'
        shutil.copy2(dll, out / 'ByzantineSdk.dll')
        shutil.copy2(proj / 'info.json', out / 'info.json')
    version = json.loads((out / 'info.json').read_text(encoding='utf-8'))['Version']
    rows = [{'target': 'BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll', 'source': 'ByzantineSdk.dll', 'sha256': sha(out / 'ByzantineSdk.dll'),
             'sourceCommit': commit, 'version': version},
            {'target': 'BepInEx/plugins/ByzantineSdk/info.json', 'source': 'info.json', 'sha256': sha(out / 'info.json'),
             'sourceCommit': commit, 'version': version}]
    (out / 'new-files.json').write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
    print(f'BUILT ByzantineSdk {version} from {commit[:12]}: {rows[0]["sha256"]}')


if __name__ == '__main__':
    main()
