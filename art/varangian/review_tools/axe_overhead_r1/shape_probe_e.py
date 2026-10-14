"""Actual R4 armpit corrective value test on complete saved E, no source edits."""
import bpy,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path.insert(0,str(H));import geometry
bpy.ops.wm.open_mainfile(filepath=str(O/'candidate_e.blend'),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];key=bpy.data.objects['Varangian_Armour_Torso'].data.shape_keys.key_blocks['R4 fitted right armpit'];rows=[]
for f in [0,8,12,16,20,26,28,32,34,40,48,56,64]:
 sc.frame_set(f);turn.rotation_euler.z=0
 for value in [1.,.5,0.]:
  key.value=value;bpy.context.view_layer.update();g=geometry.elbow_report(rig);rows.append({'frame':f,'value':value,'geometry':g})
(O/'shape_probe_e.json').write_text(json.dumps({'state':'ACTUAL_EXISTING_KEY_FEASIBILITY_DIAGNOSTIC','key':key.name,'rows':rows,'source_saved':False},indent=2)+'\n');print('R4_SHAPE_FEASIBILITY',[(r['frame'],r['value'],r['geometry']['parts']['Varangian_Armour_Torso']['disjoint_chest_pairs']) for r in rows],flush=True)
