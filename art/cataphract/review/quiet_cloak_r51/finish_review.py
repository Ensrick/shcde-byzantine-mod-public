"""Publish only the verified offline review pointer; infer no author approval."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent;R=H.parents[3]
receipt=json.loads((H/'review_receipt.json').read_text(encoding='utf-8'))
assert receipt['evidence']['geometry_samples']==33
assert receipt['evidence']['bard_leg_triangle_intersections']==0
assert len(receipt['evidence']['plume_closeup']['post_render_checks'])==32
assert all(c['pose_drift']==0 for c in receipt['evidence']['plume_closeup']['post_render_checks'])
p=R/'art/cataphract/CURRENT_RIDER_REVIEW.json';current=json.loads(p.read_text(encoding='utf-8'))
assert current['walk_review'] in ['art/cataphract/review/heavy_walk_r50/README.md','art/cataphract/review/quiet_cloak_r51/README.md']
current['walk_review']='art/cataphract/review/quiet_cloak_r51/README.md'
current['walk_status']='R51 PROPOSED: quieter cloak using separately documented temporal damping of stable R50 baked physics; new native plume with stronger headwind and 0.80 solver time scale. R50 body barding coordinates, original guarded gait/grips and deep team materials retained exactly. All 33 checked phases have zero rendered barding/leg intersections; 128 main renders plus 32 tighter plume renders retain frozen poses. Saved animated assembly reopened and tested. Author visual verdict and sprite/export integration pending; no deployment.'
current['walk_preview_scene_receipt']='art/cataphract/review/quiet_cloak_r51/preview_scene.json'
current['walk_secondary_motion_review']='art/cataphract/review/quiet_cloak_r51/README.md'
p.write_text(json.dumps(current,indent=2)+'\n',encoding='utf-8')
p=R/'art/cataphract/APPROVALS.md';text=p.read_text(encoding='utf-8')
row='| Quieter walking cloak and stronger/slower plume response | PROPOSED R51, 2026-10-04 | review/quiet_cloak_r51 | author found R50 better but cloak too wiggly and plume response hard to see; explicit stable-bake cloak damping, new native plume physics, exact protected barding, complete four-camera walk and tighter plume loop; saved assembly reopened | author secondary-motion verdict, other equipment/actions and sprite/runtime integration pending |\n'
if '| PROPOSED R51, 2026-10-04 |' not in text:
    assert text.count('\n\nIn-game ACCEPTED')==1
    text=text.replace('\n\nIn-game ACCEPTED','\n'+row+'\nIn-game ACCEPTED')
    p.write_text(text,encoding='utf-8')
print('R51 verified review pointers updated; author approval not inferred')
