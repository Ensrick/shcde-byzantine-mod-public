# Reproduce the 0.1.66 compile (da5e9f37) per art/vanguard/game_ready_r137/build_candidate.py at 940052eb (lines: export, copytree, overlay, version replace, dotnet build)
import io, shutil, subprocess, sys, tarfile, hashlib
from pathlib import Path
REPO = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod')
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition'
commit = '940052eb1990a065a9aaa03942d5b079395fad3e'
out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=False)
raw = subprocess.check_output(['git','archive','--format=tar',commit,'--','art/vanguard/game_ready_r135/baseline_source','art/vanguard/game_ready_r137/src'], cwd=REPO)
with tarfile.open(fileobj=io.BytesIO(raw)) as t: t.extractall(out/'committed', filter='data')
src = out/'src'; shutil.copytree(out/'committed/art/vanguard/game_ready_r135/baseline_source', src)
units = src/'runtime/units'
for f in (out/'committed/art/vanguard/game_ready_r137/src').glob('*.cs'): shutil.copy2(f, units/'src'/f.name)
for rel in ('src/UnitsPlugin.cs','ByzantineUnits.csproj','info.json'):
    p = units/rel; text = p.read_text(encoding='utf-8-sig'); assert '0.1.60' in text
    p.write_text(text.replace('0.1.60','0.1.66'), encoding='utf-8')
r = subprocess.run(['dotnet','build',str(units/'ByzantineUnits.csproj'),'-c','Release','-nologo','-v','q','-p:GameDir='+GAME,'-p:SourceRevisionId='+commit,'-p:ContinuousIntegrationBuild=true','-p:PathMap='+str(out)+'=/_/'], capture_output=True, text=True)
(out/'build.log').write_text(r.stdout+r.stderr)
dll = units/'bin/Release/net481/ByzantineUnits.dll'
print('exit', r.returncode, 'sha256', hashlib.sha256(dll.read_bytes()).hexdigest() if dll.exists() else None)
