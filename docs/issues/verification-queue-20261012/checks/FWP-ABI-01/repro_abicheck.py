# FWP-ABI-01 offline check: rebuild AbiCheck from the committed c5f98e91 sources in scratch, once per
# checkout HEAD that the shared build would have stamped (SourceRevisionId + SourceLink URL), with the
# scratch project folder path-mapped to the repository's AbiCheck folder. Read-only for the repo.
import hashlib, json, subprocess, sys
from pathlib import Path

REPO = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod')
ORIG_PROJ = str(REPO / 'tools' / 'abi' / 'AbiCheck') + '\\'
OUT = Path(sys.argv[1])            # scratch folder for the builds
SRC_COMMIT = 'c5f98e917d01b5f41eabace253b4caf3cc899cfc'
STAMPS = {                          # HEAD at each shared rebuild (git reflog)
    '6811FA86 expected (2026-10-11 23:40, HEAD c5f98e91)': 'c5f98e917d01b5f41eabace253b4caf3cc899cfc',
    '14ECCF3D expected (2026-10-12 15:58:42, HEAD a5a35016)': 'a5a3501681da3e504773a023f84a5ac6aa5f96fc',
    '1ADB4355 expected (2026-10-12 20:40:13, HEAD 4acc6bbc)': '4acc6bbc4f4b68d83ff5300232b08e8cd7764d0b',
}

def sh(*a, **k):
    return subprocess.run(list(a), capture_output=True, **k)

results = []
for label, head in STAMPS.items():
    proj = OUT / ('b-' + head[:8]) / 'AbiCheck'
    if proj.exists():
        sys.exit('use a fresh output folder: ' + str(proj))
    proj.mkdir(parents=True)
    for name in ('AbiCheck.csproj', 'Program.cs'):
        blob = sh('git', '-C', str(REPO), 'show', f'{SRC_COMMIT}:tools/abi/AbiCheck/{name}').stdout
        (proj / name).write_bytes(blob)
    # The shared build runs in the git checkout, where the SDK's SourceLink embeds untracked sources
    # (the three generated files under obj/) into the PDB; reproduce that without a .git folder.
    (proj.parent / 'Directory.Build.targets').write_bytes(b'''<Project>
  <ItemGroup>
    <EmbeddedFiles Include="obj\\Release\\net9.0\\.NETCoreApp,Version=v9.0.AssemblyAttributes.cs" />
    <EmbeddedFiles Include="obj\\Release\\net9.0\\AbiCheck.AssemblyInfo.cs" />
    <EmbeddedFiles Include="obj\\Release\\net9.0\\AbiCheck.GlobalUsings.g.cs" />
  </ItemGroup>
</Project>
''')
    sl = proj.parent / 'sourcelink.json'
    sl.write_bytes(('{"documents":{"C:\\\\Users\\\\danjo\\\\source\\\\repos\\\\shcde-byzantine-mod\\\\*":'
                    f'"https://gitlab.com/ensrick7/shcde-byzantine-mod/-/raw/{head}/*"}}}}').encode())
    args = ['dotnet', 'build', str(proj / 'AbiCheck.csproj'), '-c', 'Release', '-nologo', '-v', 'q',
            f'-p:SourceRevisionId={head}', '-p:EnableSourceControlManagerQueries=false',
            '-p:EnableSourceLink=false', f'-p:SourceLink={sl}',
            f'-p:PathMap={proj}\\={ORIG_PROJ}']
    p = sh(*args, text=True)
    dll = proj / 'bin' / 'Release' / 'net9.0' / 'AbiCheck.dll'
    digest = hashlib.sha256(dll.read_bytes()).hexdigest().upper() if dll.exists() else None
    info = (proj / 'obj' / 'Release' / 'net9.0' / 'AbiCheck.AssemblyInfo.cs')
    iv = [l for l in info.read_text().splitlines() if 'InformationalVersion' in l] if info.exists() else []
    results.append({'label': label, 'head': head, 'exit': p.returncode, 'sha256': digest,
                    'informationalVersion': iv, 'buildTail': (p.stdout + p.stderr)[-1500:]})

print(json.dumps(results, indent=2))
(OUT / 'repro-results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
