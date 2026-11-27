"""Build a plugin reproducibly from a commit (never from the working tree) and stage it as new files.

    py -3 tools/abi/build_plugin_from_commit.py --commit <sha> --project <repo-relative .csproj> --out <dir>
                                                [--plugin-folder <name under BepInEx/plugins>] [--game <game dir>]
                                                [--with <repo-relative folder> ...] [--sdk <dotnet SDK version>]
                                                [--property NAME=VALUE ...]

Exports the project's folder at <commit> with git archive into a fresh temporary folder, builds Release
with the commit stamped into AssemblyInformationalVersion and every source path mapped to /_/, so two
builds of the same commit are byte-identical anywhere. Copies <AssemblyName>.dll and info.json (when the
project folder has one) to <out> and writes new-files.json for tools/abi/install_abi_migration.py.
--with exports another folder the project links (Units and Preview link runtime/shared, startup-art and
startup-hash sources since the 2026-10-16 re-baseline); --sdk pins the SDK with a global.json in the build
folder (rollForward disable; the re-baseline gates use 9.0.311). --property passes an MSBuild property the
project requires (for example Preview's DdsPreviewPageIndexDataSource and HeraldryReferencePath); each one is
recorded in new-files.json so the receipt names every build input outside the commit.
"""
import argparse, hashlib, io, json, re, shutil, subprocess, tarfile, tempfile
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[2]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--commit', required=True)
    ap.add_argument('--project', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--plugin-folder')
    ap.add_argument('--game')
    ap.add_argument('--with', dest='extra', action='append', default=[])
    ap.add_argument('--sdk')
    ap.add_argument('--property', dest='properties', action='append', default=[])
    a = ap.parse_args()
    commit = subprocess.run(['git', '-C', str(REPO), 'rev-parse', a.commit], capture_output=True, text=True, check=True).stdout.strip()
    project = PurePosixPath(a.project.replace('\\', '/'))
    folder = str(project.parent)
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='plugin-build-') as tmp:
        folders = [folder] + [x.replace('\\', '/').strip('/') for x in a.extra]
        data = subprocess.run(['git', '-C', str(REPO), 'archive', commit] + folders, capture_output=True, check=True).stdout
        tarfile.open(fileobj=io.BytesIO(data)).extractall(tmp, filter='data')
        if a.sdk:
            (Path(tmp) / 'global.json').write_text(json.dumps({'sdk': {'version': a.sdk, 'rollForward': 'disable'}}), encoding='utf-8')
        proj = Path(tmp) / project
        assembly = re.search(r'<AssemblyName>([^<]+)</AssemblyName>', proj.read_text(encoding='utf-8')).group(1)
        cmd = ['dotnet', 'build', str(proj), '-c', 'Release', '-nologo', '-v', 'q', '--no-incremental',
               f'-p:SourceRevisionId={commit}', '-p:ContinuousIntegrationBuild=true', f'-p:PathMap={tmp}=/_/']
        if a.game:
            cmd.append(f'-p:GameDir={a.game}')
        for prop in a.properties:
            name, sep, value = prop.partition('=')
            if not sep or not name or any(c in value for c in ';,'):
                raise SystemExit('--property needs NAME=VALUE without ; or , in the value: ' + prop)
            cmd.append(f'-p:{name}={value}')
        b = subprocess.run(cmd, capture_output=True, text=True, cwd=tmp)
        if b.returncode != 0:
            raise SystemExit('build failed:\n' + b.stdout[-4000:])
        dll = next(proj.parent.glob(f'bin/Release/*/{assembly}.dll'))
        shutil.copy2(dll, out / f'{assembly}.dll')
        files = [f'{assembly}.dll']
        if (proj.parent / 'info.json').exists():
            shutil.copy2(proj.parent / 'info.json', out / 'info.json')
            files.append('info.json')
    plugin_folder = a.plugin_folder or assembly
    version = json.loads((out / 'info.json').read_text(encoding='utf-8'))['Version'] if 'info.json' in files else None
    rows = [{'target': f'BepInEx/plugins/{plugin_folder}/{f}', 'source': f, 'sha256': sha(out / f), 'sourceCommit': commit, 'version': version}
            for f in files]
    if a.properties:
        for row in rows:
            row['buildProperties'] = {p.partition('=')[0]: {'value': p.partition('=')[2],
                                      'sha256': sha(p.partition('=')[2]) if Path(p.partition('=')[2]).is_file() else None}
                                      for p in a.properties}
    (out / 'new-files.json').write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
    print(f'BUILT {assembly} {version} from {commit[:12]}: {rows[0]["sha256"]}')


if __name__ == '__main__':
    main()
