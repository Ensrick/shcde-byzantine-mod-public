import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);o=bpy.data.objects['Male_Peasant_Arms']
    coords=[list(v.co) for v in o.data.vertices];names={g.index:g.name for g in o.vertex_groups}
    weights=[{names[g.group]:g.weight for g in v.groups} for v in o.data.vertices]
    masks=[dict(name=m.name,group=m.vertex_group,invert=m.invert_vertex_group,render=m.show_render,viewport=m.show_viewport) for m in o.modifiers if m.type=='MASK']
    return dict(coords=coords,weights=weights,masks=masks,groups=list(names.values()))
a=capture(SOURCE);b=capture(R/'art/varangian/review/axe_combat_idle_r1/candidate_a.blend')
groups=sorted(set(a['groups'])|set(b['groups']))
changes={n:sum(abs(wa.get(n,0)-wb.get(n,0))>1e-7 for wa,wb in zip(a['weights'],b['weights'])) for n in groups}
record('hand_details.json',dict(vertex_count=[len(a['coords']),len(b['coords'])],coordinates_equal=a['coords']==b['coords'],weight_changes={n:v for n,v in changes.items() if v},source_masks=a['masks'],normal_masks=b['masks']))
print('HAND_DETAIL',json.dumps(json.loads((S/'hand_details.json').read_text())),flush=True)
