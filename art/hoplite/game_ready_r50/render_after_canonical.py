"""Continue paint variants once the isolated canonical exports have finished."""
import json,subprocess,time,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];data=json.loads((H/'inputs.json').read_bytes());OUT=Path(data['external_out']);groups=list(json.loads((H/'sprite_config.json').read_bytes())['blocks'])
while not all((OUT/'render/scalloped_star'/b/'raw'/g/'frames.json').exists() for b in data['beards'] for g in groups):time.sleep(10)
while not all((OUT/'render/scalloped_star'/b/'raw/dig_private/frames.json').exists() and (OUT/f'canonical_final_dig_{b}.log').exists() for b in data['beards']):time.sleep(10)
print('CANONICAL COMPLETE; START REMAINING APPEARANCES',flush=True)
subprocess.run([sys.executable,str(H/'run_render.py'),'--run','render_run4'],cwd=ROOT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
