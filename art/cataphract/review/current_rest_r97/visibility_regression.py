from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
from appearance_visibility import set_source_visibility,freeze_appearance_action
bpy.ops.wm.open_mainfile(filepath=str(H/'_work/failed_b/Cataphract_Current_head_turn_R97.blend'))
o=bpy.data.objects['R97_Cataphract_Shield'];before=o.matrix_world.copy();count=len(o.data.vertices);red=not o.hide_render;assert red
set_source_visibility(o,False);assert o.hide_render and o.matrix_world==before and len(o.data.vertices)==count
support=bpy.data.objects['R97_R72_Round_Shared_Ground_Contact'];old_action=support.animation_data.action;assert old_action and 'Ground_Contact' in old_action.name
before=support.matrix_basis.copy();freeze_appearance_action(support);assert support.animation_data is None and support.matrix_basis==before and old_action.use_fake_user
(H/'visibility_regression.json').write_text(json.dumps({'actual_failed_native_extra_surface_reproduced':red,'actual_corrected_helper_keeps_carrier_geometry_but_hides_it':True,'unrelated_death_only_support_action_detached_not_destroyed':True,'coverage':'Actual failed saved scene/production helpers; no anatomical, cloth or whole-action quality verdict.'},indent=2)+'\n')
print('## R97 actual carrier visibility/action RED/GREEN passed',flush=True)
