from pathlib import Path
import sys,json,importlib.util,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import arm,fit_clearance as fc
x=arm.open_source();source=json.loads((H.parent/'design_r106/scene_receipt.json').read_text());assert arm.p.a.g.sha(source['scene'])==source['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=source['scene']);x['r']=bpy.data.objects[arm.p.a.ACTOR];x['w']=bpy.data.objects[arm.p.a.SWORD];x['sh']=bpy.data.objects[arm.p.a.SHIELD]
actions={n:bpy.data.objects[n].animation_data.action for n in arm.p.NAMES};rows=[];scope=fc.c.install_cuff_scope()
for compensated in [False,True]:
 for phase in [1,25,69,101,145,193,225,257,289]:
  for n in actions:bpy.data.objects[n].animation_data.action=actions[n]
  arm.p.a.frame(phase)
  for n in [arm.p.a.ACTOR,arm.p.a.SWORD]:bpy.data.objects[n].animation_data.action=None
  seconds=(phase-1)/40;g=arm.p.glance(seconds*8/7.2);values=[0,-26,10,15]
  if compensated:values[0]+=max(0,-g)*5
  data=arm.set_arm(x,values);hand=fc.hand_gear();saber=fc.c.saber_contacts(x);cuff=fc.c.cuff_contacts(scope);rows.append({'frame':phase,'compensated':compensated,'controls':values,'hand_gear':hand,'saber':saber,'cuff':cuff});print('## full source path contact',json.dumps(rows[-1]),flush=True)
fc.c.remove_cuff_scope(scope);(H/'path_contacts.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
