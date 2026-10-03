"""Record actually inspected complete R26 temporal and footwork sheets."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    paths=['out/fixed_views_phases.jpg','out/decoded_footwork_complete.jpg']+[f'out/decoded_{v}_complete.jpg' for v in ('close','front','left','right','rear','game')]
    assert all((HERE/p).exists() for p in paths)
    d={'candidate_sha256':hashlib.sha256((HERE/'Sentinel_Profile_Stance_Bow_R26.blend').read_bytes()).hexdigest(),
       'reviewer':'Codex agent; decoded sampled pixel review, human approval pending','inspected':paths,
       'observations':[
         'Opened all101 decoded frames in each of five fixed equipped views and the production camera, eight complete-shot fixed phases, and the enlarged complete lower-body temporal sheet. Sampled image review, not watched video.',
         'The right foot lifts and moves farther rearward and around into a profile shooting base. The line between the boots follows the shot and shoulder direction more closely; left foot stays near start with its small shift/pivot. Both feet plant through draw/release and return during recovery.',
         'Both knees track the visible boot direction through the support turn. Weight moves between the planted boots with a small lowering to retain knee bend. Actual boot silhouettes stay coherent; complete action returns to its opening pose.',
         'The corrected shaft placement, natural hand/finger/arm poses, smooth draw/release/recovery and peak bow bend remain. Original current-material helmet, armor, belt, quiver, strap and shield appearance retained.'
       ],'remaining_defects':[],
       'limits':'Decoded sampled image review, not human approval. Existing seam/grip exclusions apply; no clinical twist/skin strain, finger pressure, swept continuous collision, dynamic balance, material stiffness, other shot-height or live-game timing certification. Native measurements separate.',
       'author_review':'pending','sprite_exported':False,'installed':False}
    (HERE/'visual_review.json').write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':main()
