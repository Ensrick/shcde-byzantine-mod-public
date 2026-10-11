from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
source=R/'art/border_rider/review/right_shoulder_carry_r150/compose_g.py';code=source.read_text()
changes={"render_manifest_g.json":"render_manifest.json","_right_carry_g.gif":"_flank_anchor.gif","_all_frames_g.jpg":"_all_frames.jpg","_rest_turn_g.jpg":"_rest_turn.jpg","layout_manifest_g.json":"layout_manifest.json","r150-native-layout/1":"r151-native-layout/1"}
for old,new in changes.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(source),'exec'))
