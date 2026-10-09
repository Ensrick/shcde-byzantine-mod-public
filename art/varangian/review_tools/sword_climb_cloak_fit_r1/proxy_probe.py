"""Determine whether detailed helmet surfaces have exact rigid native binding."""
import bpy,sys,json,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert sha(SOURCE)==SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
rows=[]
for name in ('Varangian_Helmet_Mail','Varangian_Helmet_Coif'):
 o=bpy.data.objects[name];groups={g.index:g.name for g in o.vertex_groups};hist=collections.Counter(tuple((groups[g.group],round(g.weight,5)) for g in v.groups if g.weight>1e-6) for v in o.data.vertices)
 rows.append(dict(name=name,vertices=len(o.data.vertices),parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,weight_patterns=hist.most_common(12),modifiers=[dict(type=m.type,object=m.object.name if m.type=='ARMATURE' else None,preserve_volume=m.use_deform_preserve_volume if m.type=='ARMATURE' else None) for m in o.modifiers]))
record('helmet_binding_probe.json',dict(source_sha256=SOURCE_SHA,rows=rows));print('HELMET_BINDING',rows,flush=True)
