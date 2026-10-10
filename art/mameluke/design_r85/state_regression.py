"""Causal RED/GREEN for frame-mismatched state audit, original source only."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
I=json.loads((H/'intake.json').read_text());assert old.sha(I['source_scene'])==I['source_sha256'];bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene
s.frame_set(1);bpy.context.view_layer.update();names=[o.name for o in s.objects if o.type in ['MESH','ARMATURE','CURVE']];first={n:old.c.state(bpy.data.objects[n]) for n in names}
for f in [1,19,37,55,73]:s.frame_set(f);bpy.context.view_layer.update()
end={n:old.c.state(bpy.data.objects[n]) for n in names};bad=[n for n in names if first[n]!=end[n]];assert 'Mameluke_Sabre_Roll_Corrected_R10' in bad,'RED not reproduced'
s.frame_set(1);bpy.context.view_layer.update();returned={n:old.c.state(bpy.data.objects[n]) for n in names};assert returned==first,'Matched-phase original source still differs'
diff={n:{k:dict(frame1=first[n][k],frame73=end[n][k]) for k in first[n] if first[n][k]!=end[n][k]} for n in bad}
(H/'state_regression.json').write_text(json.dumps(dict(original_source_sha256=I['source_sha256'],red_original_failed_comparator_reproduced=True,red_mismatched_frame_objects=diff,green_same_frame_original_state_exact=True,coverage='Unedited original native scene. Endpoint differences are not a candidate modification; every sampled rig/surface remains independently checked. Reset comparison to actual recorded frame1 without tolerance relaxation.'),indent=2));print('## R85 causal original state RED/GREEN',bad,flush=True)
