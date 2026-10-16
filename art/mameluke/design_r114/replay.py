"""-- style_stationary|style_riding AIM SOURCE_INDEX saber|lance.

Open the actual packed bank, verify bytes, replay one exact sampled full pose.
No interpolation, baking, export or save. Use render_bank.py for full sequences.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
case,a,i,weapon=sys.argv[sys.argv.index('--')+1:];style,mode=case.split('_');aim=int(a);phase=int(i);assert aim in range(1,8) and weapon in ['saber','lance'];native=json.loads((H/(case+'_native.json')).read_text());path=native_file(native);assert sha(path)==native['sha256'];x,base=load(style,mode,path);data,br,_=action(base,mode,aim);fit=next(r for r in json.loads((H/(case+'_fit.json')).read_text()) if r['aim']==aim);check=apply(x,data,br,list(data['indices']).index(phase),weapon,np.array(fit['offset_world_m']));print(json.dumps({'case':case,'aim':aim,'source_index':phase,'weapon':weapon,'checks':check,'installed':False}))
