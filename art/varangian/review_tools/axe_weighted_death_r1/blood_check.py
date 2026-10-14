import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from variants import configure,apply,NAMES
from review_gate import require_ready
old=__import__('json').loads((O/'failures/prop_contacts_and_blood/native_checks.json').read_text())
try:require_ready(old,old['candidate_sha256']);raise RuntimeError('Actual failed contacts accepted')
except AssertionError:pass
p=read('fit_receipt.json');assert sha(O/p['candidate'])==p['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(O/p['candidate']),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects[NAMES[0]].hide_render=True;sc.frame_set(50);missed=[n for n in NAMES[1:] if not bpy.data.objects[n].hide_render and bpy.data.objects[n].scale.x>0];assert len(missed)==4,'Reproduce actual omitted animated droplets'
effects=configure();actions={o.name:o.animation_data.action.name for o in effects};rows=[]
for variant in ['disease','melee']:
 for f in range(163):sc.frame_set(f);apply(effects,variant);rows.append({'variant':variant,'frame':f,'hidden':{o.name:o.hide_render for o in effects}})
assert actions=={o.name:o.animation_data.action.name for o in effects}
write('blood_visibility.json',{'candidate_sha256':p['candidate_sha256'],'actual_old_pool_only_override_missed_drops':missed,'actual_failed_prop_report_refused':True,'samples':rows,'coverage':'Actual five-object source effect inventory,326 per-frame native visibility states. Original growth/transform actions retained; no visibility animation reset was found. Renderer uses the same configure/apply helpers.'});print('VISIBILITY_AND_GATE_REGRESSION_PASS',326,flush=True)
