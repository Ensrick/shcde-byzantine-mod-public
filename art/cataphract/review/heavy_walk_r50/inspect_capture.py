import bpy,json
from pathlib import Path
H=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath='D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50/Captured_Walk_R50.blend')
meta=json.loads((H/'capture_receipt.json').read_text());out={}
for n in meta['armor']+meta['cloth']:
 ob=bpy.data.objects[n];t=bpy.data.objects[meta['templates'][n]]
 out[n]={'template_vertices':len(t.data.vertices),'template_memberships':sum(len(v.groups) for v in t.data.vertices),'group_counts':{g.name:sum(any(w.group==g.index and w.weight>.99 for w in v.groups) for v in t.data.vertices) for g in t.vertex_groups},'original_coordinates':[(i,list(ob.data.vertices[i].co)) for i in [0,64,128,129,12*129,16*129,24*129,32*129] if i<len(ob.data.vertices)]}
(H/'capture_inspection.json').write_text(json.dumps(out,indent=2));print('## templates',json.dumps(out),flush=True)
