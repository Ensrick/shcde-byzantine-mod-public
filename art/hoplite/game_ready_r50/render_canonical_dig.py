"""Final native exports after freezing every shader/config dependency."""
import json,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];data=json.loads((H/'inputs.json').read_bytes());OUT=Path(data['external_out'])
for beard in data['beards']:
 out=OUT/'render/scalloped_star'/beard/'raw/dig_private';archive=OUT/'before_config_freeze'/beard/'dig_private';assert out.exists() and not archive.exists();archive.parent.mkdir(parents=True,exist_ok=True);out.rename(archive)
 log=OUT/f'canonical_final_dig_{beard}.log';assert not log.exists()
 cmd=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','-b','--factory-startup','-t','2','--python-exit-code','1','-P',str(H/'render_dig.py'),'--','--pattern','scalloped_star','--beard',beard]
 with log.open('wb') as f:subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
 print('FINAL CANONICAL DIG',beard,flush=True)
