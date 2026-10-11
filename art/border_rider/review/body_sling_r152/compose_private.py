from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
source=R/'art/border_rider/review/right_shoulder_carry_r150/compose_g.py';code=source.read_text()
for old,new in {'render_manifest_g.json':'render_manifest_private.json','_right_carry_g.gif':'_body_sling_private.gif','_all_frames_g.jpg':'_all_frames_private.jpg','_rest_turn_g.jpg':'_rest_turn_private.jpg','layout_manifest_g.json':'layout_manifest_private.json','r150-native-layout/1':'r152-private-layout/1'}.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(source),'exec'))
