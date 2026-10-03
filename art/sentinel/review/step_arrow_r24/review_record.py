"""Record only the candidate pixels actually opened during this review."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    paths=['out/fixed_views_phases.jpg','out/decoded_placement_complete.jpg']+[f'out/decoded_{v}_complete.jpg' for v in ('close','front','left','right','rear','game')]
    assert all((HERE/p).exists() for p in paths)
    d={'candidate_sha256':hashlib.sha256((HERE/'Sentinel_Step_Arrow_R24.blend').read_bytes()).hexdigest(),
       'reviewer':'Codex agent; actual decoded image review, human motion approval pending','inspected':paths,
       'observations':[
         'Opened all101 decoded frames for each of five fixed equipped views and the production camera as complete temporal strips, eight full-shot fixed phases, and33 enlarged decoded native placement frames at0.53–1.60s. These are sampled pixels, not a watched full-motion video.',
         'The shaft transitions from extraction to pointing through the moving bow rest during placement. It remains a straight rigid arrow at the right-hand contact; the enlarged placement strip shows the corrected direction through the nocking join. Original hand/finger/arm local channels remain natural.',
         'The left boot travels farther out and the pelvis follows the supported step; both sides and rear show the wider staggered base throughout draw/release. Recovery returns the boots and the whole figure to the opening carry.',
         'Smooth full-body shot, stronger peak limb flex, visible fixed-length string, short release/follow-through and connected lowering recovery remain. Current helmet, armor, belt, quiver, strap and shield appearance remain coherent in the inspected current-material samples.'
       ],'remaining_defects':[],
       'limits':'Decoded sampled image review, not human approval. Existing seam/grip exclusions apply; no finger pressure, continuous swept collision, cloth strain, dynamic balance, material stiffness, other shot-height or live-game timing certification. Complete native numeric coverage is recorded separately.',
       'author_review':'pending','sprite_exported':False,'installed':False}
    (HERE/'visual_review.json').write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':main()
