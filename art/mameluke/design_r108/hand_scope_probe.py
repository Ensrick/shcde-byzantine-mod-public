from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adopt import *
rows=[]
for kind in ['attentive','relaxed','look']:
    opened('scale');cap=CAP[kind]
    with bpy.data.libraries.load(cap['source'],link=False) as (src,dst):dst.actions=list(cap['actions'].values())
    for n,act in zip(cap['actions'],dst.actions):bpy.data.objects[n].animation_data.action=act
    scope=cuff_scope('scale')
    for f in ([1,73] if kind!='look' else [69,193]):
        a.frame(f);c=cuff_contacts(scope);rows.append({'kind':kind,'frame':f,'contacts':c});write('hand_scope_probe.json',rows);print('## fixed original hand face contract',kind,f,c,flush=True)
