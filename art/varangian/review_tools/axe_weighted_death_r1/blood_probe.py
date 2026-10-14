import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
p=read('fit_receipt.json');bpy.ops.wm.open_mainfile(filepath=str(O/p['candidate']),load_ui=False);sc=bpy.context.scene;objects=[o for o in sc.objects if o.type=='MESH' and 'blood' in o.name.lower()];data={}
for o in objects:
 a=o.animation_data;data[o.name]={'action_curves':[fc.data_path for fc in a.action.fcurves] if a and a.action else [],'drivers':[{'path':fc.data_path,'expression':fc.driver.expression} for fc in a.drivers] if a else [],'samples':[]}
for f in [0,2,40,41,50,100,162]:
 sc.frame_set(f);bpy.context.view_layer.update()
 for o in objects:data[o.name]['samples'].append({'frame':f,'hidden':o.hide_render})
write('blood_probe.json',data);print('ACTUAL_BLOOD_VISIBILITY',data,flush=True)
