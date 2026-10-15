"""Replay a captured native proof pose without invoking the old source builders.

Blender -b --python replay.py -- SETUP.blend SOURCE_INDEX saber|lance
Use an exact captured source index (0,3,...120 plus25/55/62/70/119).
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outfit import *
args=sys.argv[sys.argv.index('--')+1:];assert len(args)==3
path=Path(args[0]);phase=int(args[1]);weapon=args[2];assert weapon in ['saber','lance']
bpy.ops.wm.open_mainfile(filepath=str(path));p=json.loads(bpy.context.scene['Mameluke_R112_Setup']);record=p['cache']
cache=Path(record['cache'])
if not cache.exists():
    choices=[path.parent/cache.name,path.parent.parent/cache.name]
    cache=next((p for p in choices if p.exists()),choices[0])
assert sha(cache)==record['sha256']
with np.load(cache) as d:data={k:d[k] for k in d.files}
x={k:bpy.data.objects[p[k]] for k in ['rig','bow','string','arrow','lance']};x['gear']=[bpy.data.objects[n] for n in p['gear']];x['neck_offset']=p['neck_offset']
check=apply(x,data,record['indices'].index(phase),weapon)
print(json.dumps({'native_setup':str(path),'source_index':phase,'seconds':phase/30,'weapon_loadout':weapon,'source_checks':check,'scope':'Exact captured pose only; not a new baked timeline or game asset.'}))
