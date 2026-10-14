"""Bounded extra existing garment-fit test on saved strike phases."""
import bpy,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path.insert(0,str(H));import geometry
bpy.ops.wm.open_mainfile(filepath=str(O/'candidate_f.blend'),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];key=bpy.data.objects['Varangian_Armour_Torso'].data.shape_keys.key_blocks['R4 fitted right armpit'];key.slider_max=1.3;rows=[]
for f in [24,26,28,30,31,32,33,34,35,36,37,38,40]:
 sc.frame_set(f);turn.rotation_euler.z=0
 for value in [1.,1.1,1.2,1.3]:
  key.value=value;bpy.context.view_layer.update();g=geometry.elbow_report(rig);rows.append({'frame':f,'value':value,'geometry':g})
(O/'shape_probe_f.json').write_text(json.dumps({'state':'BOUNDED_EXISTING_KEY_EXTRA_FIT_DIAGNOSTIC','key':key.name,'rows':rows,'source_saved':False,'bound':'Extra0..15.6mm before world skin rotation from existing52mm source key; original payload preserved.'},indent=2)+'\n');print('R4_EXTRA_FIT',[(r['frame'],r['value'],r['geometry']['parts']['Varangian_Armour_Torso']['disjoint_chest_pairs']) for r in rows],flush=True)
