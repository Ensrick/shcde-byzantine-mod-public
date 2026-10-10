"""Inspect isolated3-object donor gear only; no actor, render or source write."""
import hashlib, json, sys
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(H.parent/'game_ready_r135'));import resources
out=Path(sys.argv[sys.argv.index('--')+1]);resources.require(out.parent,minimum_commit=8*2**30,minimum_disk=2**30)
catalog=json.loads((R/'art/cataphract/shields/catalog.json').read_text())
entry=next(e for e in catalog['entries'] if e['key']=='long_kite/cross_bs_gold')
p=R/entry['library'];assert p.stat().st_size<10*2**20 and hashlib.sha256(p.read_bytes()).hexdigest()==entry['library_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));assert set(bpy.data.objects.keys())==set(entry['objects'].values())
board=bpy.data.objects[entry['objects']['board']];rows=[]
for i,m in enumerate(board.data.materials):
 rows.append({'index':i,'name':m.name,'tags':{k:str(m[k]) for k in m.keys()},'faces':sum(f.material_index==i for f in board.data.polygons),
              'nodes':[{'name':n.name,'type':n.type,'inputs':[{'name':v.name,'default':str(getattr(v,'default_value',None)),'links':[(l.from_node.name,l.from_socket.name) for l in v.links]} for v in n.inputs]} for n in m.node_tree.nodes] if m.node_tree else []})
out.write_text(json.dumps({'entry':entry,'boardBounds':[(min(v.co[k] for v in board.data.vertices),max(v.co[k] for v in board.data.vertices)) for k in range(3)],'materials':rows,'objectCount':len(bpy.data.objects)},indent=2)+'\n')
print('Inspected isolated gear source; no actor/GPU/game/source changes',flush=True)
