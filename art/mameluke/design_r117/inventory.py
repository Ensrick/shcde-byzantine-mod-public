from pathlib import Path
import bpy,json,numpy as np,hashlib
H=Path(__file__).parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r117');O.mkdir(exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
sources={}
for rev,key in [(70,'ordinary_saber'),(71,'arrow_saber'),(72,'ordinary_lance'),(73,'arrow_lance'),(79,'cheer_saber'),(80,'cheer_lance')]:
 r=json.loads((H.parent/f'design_r{rev}/scene_receipt.json').read_text());sources[key]={'scene':r['scene'],'sha256':r.get('sha256',r.get('scene_sha256')),'frames':r['frames'],'fps':r['fps'],'receipt':str(H.parent/f'design_r{rev}/scene_receipt.json')}
current=json.loads((H.parent/'design_r111/CURRENT_REVIEW.json').read_text())['native_banks'];records={}
for key,r in {**{k:{'scene':v['scene'],'sha256':v['sha256']} for k,v in current.items()},**sources}.items():
 assert sha(r['scene'])==r['sha256'];bpy.ops.wm.open_mainfile(filepath=r['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();rigs=[];visible=[]
 for ob in s.objects:
  if ob.type=='ARMATURE':rigs.append({'name':ob.name,'bones':{b.name:{'parent':b.parent.name if b.parent else None,'rest':np.array(b.matrix_local).tolist()} for b in ob.data.bones},'action':ob.animation_data.action.name if ob.animation_data and ob.animation_data.action else None,'world':np.array(ob.matrix_world).tolist()})
  if ob.type in ['MESH','CURVE'] and not ob.hide_render:visible.append({'name':ob.name,'verts':len(ob.data.vertices) if ob.type=='MESH' else None,'parent':ob.parent.name if ob.parent else None,'bone':ob.parent_bone,'armatures':[m.object.name if m.object else None for m in ob.modifiers if m.type=='ARMATURE'],'materials':[m.name if m else None for m in ob.data.materials]})
 records[key]={'source':r,'rigs':rigs,'visible':visible,'scene_keys':list(s.keys())};print('## inventory',key,len(visible),[(q['name'],len(q['bones'])) for q in rigs],flush=True)
(H/'inventory.json').write_text(json.dumps(records,indent=2)+'\n');(H/'sources.json').write_text(json.dumps(sources,indent=2)+'\n')
