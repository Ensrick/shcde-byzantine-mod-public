"""Read the saved physical mass weights; labels are not proof of free vertices."""
import bpy,json,sys,hashlib
from pathlib import Path
ob=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in ob.modifiers if m.type=='CLOTH')
group=ob.vertex_groups[cl.settings.vertex_group_mass]
weights={vertex.index:g.weight for vertex in ob.data.vertices for g in vertex.groups if g.group==group.index and g.weight>0}
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),group=group.name,vertices=len(ob.data.vertices),positive_weights=len(weights),weight_values=sorted(set(round(w,6) for w in weights.values())),pins=list(weights),pass_neckline_only=len(weights)==29 and all(abs(w-1)<1e-7 for w in weights.values()))
(Path(bpy.data.filepath).parent/'pin_weight_audit.json').write_text(json.dumps(result,indent=2))
print('## Saved actual pins',result['positive_weights'],'of',result['vertices'],'pass',result['pass_neckline_only'],flush=True)
if sys.argv[-1]=='expect-cleared':assert result['pass_neckline_only']
