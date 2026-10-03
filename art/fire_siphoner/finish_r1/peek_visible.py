import bpy,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import finish_common
r=json.loads((HERE/'final_receipt.json').read_text());finish_common.pose(r,'aim',1)
for o in bpy.data.objects:
 if o.type=='MESH' and not o.hide_render:print('VISIBLE',o.name,'parent',o.parent.name if o.parent else None,'materials',[m.name if m else '' for m in o.data.materials],flush=True)
