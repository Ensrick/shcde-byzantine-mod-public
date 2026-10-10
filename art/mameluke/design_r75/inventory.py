from pathlib import Path
import json,sys,hashlib
import bpy
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());rows={}
for label,r in I['sources'].items():
 assert hashlib.sha256(Path(r['scene']).read_bytes()).hexdigest()==r['sha256']
 bpy.ops.wm.open_mainfile(filepath=r['scene']);s=bpy.context.scene;s.frame_set(s.frame_start);bpy.context.view_layer.update()
 rigs=[o for o in s.objects if o.type=='ARMATURE']
 rows[label]={'frames':[s.frame_start,s.frame_end],'fps':s.render.fps,'rigs':{o.name:{'bones':len(o.data.bones),'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'world':[list(v) for v in o.matrix_world]} for o in rigs},'actions':[{'name':a.name,'frames':list(a.frame_range),'curves':len(a.fcurves)} for a in bpy.data.actions], 'objects':[o.name for o in s.objects if not o.hide_render and o.type in ['MESH','CURVE']], 'shape_keys':{o.name:[k.name for k in o.data.shape_keys.key_blocks][:4] for o in s.objects if o.type=='MESH' and o.data.shape_keys}}
 print('## inventory',label,rows[label]['rigs'],[(a['name'],a['frames']) for a in rows[label]['actions'] if 'Gallop' in a['name'] or 'gal' in a['name'].lower()],flush=True)
(H/'inventory.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
