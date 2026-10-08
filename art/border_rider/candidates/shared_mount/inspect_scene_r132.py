import bpy,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[4]
bpy.ops.wm.open_mainfile(filepath=str(R/'art/border_rider/review/empty_case_r131/_work/Border_Rider_Standing_Shot_Empty_Case_R131.blend'))
bpy.context.scene.frame_set(691)
rows=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.hide_render:continue
 orig=o.name.removeprefix('BR_R89_Display_');native=bpy.data.objects.get(orig)
 rows.append(dict(name=o.name,vertices=len(o.data.vertices),orig=native.name if native else None,parent=native.parent.name if native and native.parent else None,bone=native.parent_bone if native else None,groups=list(native.vertex_groups.keys()) if native and 'Warrior_Part' in orig else [],keys=list(native.data.shape_keys.key_blocks.keys())[:5] if native and native.data.shape_keys else [],mods=[(m.name,m.type,m.object.name if m.type=='ARMATURE' and m.object else None) for m in native.modifiers] if native else []))
print('## surfaces',json.dumps(rows),flush=True)
