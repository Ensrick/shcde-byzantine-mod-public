from pathlib import Path
import bpy,json,hashlib
H=Path(__file__).resolve().parent
S=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r74/lance/Mameluke_R74_Relaxed_lance_Review.blend')
bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene;s.frame_set(1)
rows=[]
for o in s.objects:
 if o.type not in ['MESH','CURVE','ARMATURE']:continue
 rows.append(dict(name=o.name,type=o.type,hidden=o.hide_render,parent=o.parent.name if o.parent else None,bone=o.parent_bone,verts=len(o.data.vertices) if o.type=='MESH' else None,modifiers=[dict(name=m.name,type=m.type,enabled=m.show_viewport,render=m.show_render,object=getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers],keys=([k.name for k in o.data.shape_keys.key_blocks][:5]+['count='+str(len(o.data.shape_keys.key_blocks))]) if o.type=='MESH' and o.data.shape_keys else [],action=o.animation_data.action.name if o.animation_data and o.animation_data.action else None,groups=[g.name for g in o.vertex_groups] if o.type=='MESH' else []))
D=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/horse/Horse_Gaits.blend')
with bpy.data.libraries.load(str(D),link=False) as (a,b): names=list(a.actions)
(H/'inventory.json').write_text(json.dumps(dict(source=str(S),sha256=hashlib.sha256(S.read_bytes()).hexdigest(),objects=rows,gait_source=str(D),gait_sha256=hashlib.sha256(D.read_bytes()).hexdigest(),gait_actions=names),indent=2))
print('## R81 inventory complete',len(rows),names,flush=True)
