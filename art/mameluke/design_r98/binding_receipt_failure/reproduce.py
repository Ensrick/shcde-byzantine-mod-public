"""Actual old and corrected library loading, with saved sources untouched."""
from pathlib import Path
import sys,json,hashlib,importlib.util
import bpy
H=Path(__file__).resolve().parent;P=H.parent
sys.path.insert(0,str(P));import motion as corrected
old={ '__file__':str(P/'motion.py'), '__name__':'frozen_motion_failure'}
exec(compile((H/'motion.py').read_text(),str(H/'motion.py'),'exec'),old)
rows=[]
for label,fit in [('old',old['fitted_walk']),('corrected',corrected.fitted_walk)]:
 bpy.ops.wm.open_mainfile(filepath=corrected.S['scene']);corrected.frame(1)
 mapping,hidden=fit()
 try:
  text=json.dumps(mapping);serializable=True
 except TypeError as error:
  text=str(error);serializable=False
 assert serializable==(label=='corrected'),(label,mapping)
 rows.append({'version':label,'json_serializable':serializable,'key_types':sorted({type(k).__name__ for k in mapping}),'evidence':text[:900]})
old_helper=corrected.R/'art/tools/contact_geometry.py'
new_helper=corrected.R/'art/cataphract/review/shield_collision_r71/contact_geometry.py'
assert not old_helper.exists() and new_helper.is_file()
spec=importlib.util.spec_from_file_location('actual_contact_check',new_helper)
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
assert callable(helper.crossing_pairs)
report={'rows':rows,'old_contact_helper_missing':True,'corrected_contact_helper':str(new_helper),'helper_sha256':corrected.g.sha(new_helper),'failed_walk_scene_sha256':corrected.g.sha(corrected.O/'Mameluke_R98_Scale_Walk_Saber_Review_v2.blend'),'failed_scripts':{n:corrected.g.sha(H/n) for n in ['motion.py','build.py','contacts.py']},'approved_source_unchanged':corrected.g.sha(corrected.S['scene'])==corrected.S['scene_sha256'],'scope':'No geometry/pose/threshold changes: old mutable request-name list gives Object JSON keys, corrected independent string list serializes actual loaded objects. Contact helper import resolves its actual maintained location. Native contact verdict remains separate.'}
(H/'regression.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
