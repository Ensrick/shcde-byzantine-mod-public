from pathlib import Path
import bpy,json,sys,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];A=sys.argv[-1];d=json.loads((H/'sources.json').read_text())[A];p=Path(d['scene']);p=p if p.is_absolute() else R/p;assert hashlib.sha256(p.read_bytes()).hexdigest()==d['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(s.frame_start);bpy.context.view_layer.update()
rows=[]
for o in s.objects:
 if o.name.startswith(('Cataphract','R50','R72','R79')) or o.type=='ARMATURE':
  rows.append({'name':o.name,'type':o.type,'hidden':o.hide_render,'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'vertices':len(o.data.vertices) if o.type=='MESH' else None,'mods':[(m.type,m.name,m.show_viewport) for m in o.modifiers],'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'properties':list(o.keys())})
(H/'_work'/f'{A}_inventory.json').write_text(json.dumps({'start':s.frame_start,'end':s.frame_end,'fps':s.render.fps,'objects':rows},indent=2));print('##',A,'inventory',s.frame_start,s.frame_end,s.render.fps,flush=True)
