# Reproduce the 0.1.60 compile (9919b7d9) per art/vanguard/game_ready_r124/build.py at 73fb9bb9
import io, shutil, subprocess, sys, tarfile, hashlib
from pathlib import Path
REPO = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod')
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition'
commit = '73fb9bb9c89911738f57e718f01337deb743555e'
out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=False)
raw = subprocess.check_output(['git','-c','core.autocrlf=false','archive','--format=tar',commit,'--','art/vanguard/game_ready_r124'], cwd=REPO)
with tarfile.open(fileobj=io.BytesIO(raw)) as t: t.extractall(out/'delta', filter='data')
own = out/'delta/art/vanguard/game_ready_r124'
src = out/'src'; shutil.copytree(own/'baseline_source', src)
r = subprocess.run([sys.executable,'-I',str(own/'integrate.py'),'--source',str(src),'--old-version','0.1.58','--version','0.1.60'],capture_output=True,text=True)
print('integrate', r.returncode, r.stdout.strip(), r.stderr.strip()[-400:])
units = src/'runtime/units'
r = subprocess.run(['dotnet','build',str(units/'ByzantineUnits.csproj'),'-c','Release','--nologo','--no-incremental','-p:TreatWarningsAsErrors=true','-p:GameDir='+GAME,'-p:SourceRevisionId='+commit], capture_output=True, text=True)
(out/'build.log').write_text(r.stdout+r.stderr)
dll = units/'bin/Release/net481/ByzantineUnits.dll'
print('exit', r.returncode, 'sha256', hashlib.sha256(dll.read_bytes()).hexdigest() if dll.exists() else None)
