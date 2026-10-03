"""Record actually inspected complete R27 temporal and footwork sheets."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    paths=['out/fixed_views_phases.jpg','out/decoded_footwork_complete.jpg','out/before_after_full_draw.jpg','out/before_after_footwork.jpg']+[f'out/decoded_{v}_complete.jpg' for v in ('close','front','left','right','rear','game')]
    assert all((HERE/p).exists() for p in paths)
    d={'candidate_sha256':hashlib.sha256((HERE/'Sentinel_Rear_Foot_Bow_R27.blend').read_bytes()).hexdigest(),
       'reviewer':'Codex agent; decoded sampled pixel review, human approval pending','inspected':paths,
       'observations':[
         'Opened all101 decoded frames in each of five fixed equipped views and the production camera, eight complete-shot fixed phases, the enlarged complete lower-body temporal sheet, and matched R26/R27 native-frame133 before/after figure and lower-body comparisons. Sampled image review, not watched video.',
         'The right foot lifts and moves a little farther around and behind the current profile base. Left placement/pivot remains near the same anchor; the line between the boots stays nearly parallel to the shot. Both feet plant through draw/release, then return during recovery.',
         'Both knees track the visible boot direction through the support turn. Weight moves between the planted boots with a small lowering to retain knee bend. Actual boot silhouettes stay coherent; complete action returns to its opening pose.',
         'The corrected shaft placement, natural hand/finger/arm poses, smooth draw/release/recovery and peak bow bend remain. Original current-material helmet, armor, belt, quiver, strap and shield appearance retained.'
       ],'remaining_defects':[],
       'limits':'Decoded sampled image review, not human approval. Existing seam/grip exclusions apply; no clinical twist/skin strain, finger pressure, swept continuous collision, dynamic balance, material stiffness, other shot-height or live-game timing certification. Native measurements separate.',
       'author_review':'pending','sprite_exported':False,'installed':False}
    (HERE/'visual_review.json').write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':main()
