"""Prepare only the owned claim rows, leaving shared staged work alone."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parents[2]
text = ('2026-12-08 Sol CLAIM X-ORDERS-03 thrust garments R39. Author: Let\'s see it. '
        'Preserve approved R35 body8cdaa32c/grip/gear/materials/native bounds and prior approvals; '
        'new cloak/mantle attachment, initial fit, native bake/freeze and complete ON/OFF review only. '
        'Own art/hospitaller/thrust_cloth_r39, _work/hospitaller-thrust-cloth-r39 and '
        'C:/CodexArtReviews/hospitaller-thrust-cloth-r39 plus exact evidence rows. '
        'Inherited foot precision remains OPEN. CPU-bounded, no runtime/install/game/UI/Downloads.')
spec = dict(whole=['art/hospitaller/thrust_cloth_r39/README.md',
                   'art/hospitaller/thrust_cloth_r39/claim.py',
                   'art/hospitaller/thrust_cloth_r39/.gitignore'],
            rows=[dict(path='WORK_LOG.md', text=text)])
(here / 'commit_claim_spec.json').write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
(here / 'commit_claim_message.txt').write_text('art: claim approved thrust garment preview R39\n', encoding='utf-8')

