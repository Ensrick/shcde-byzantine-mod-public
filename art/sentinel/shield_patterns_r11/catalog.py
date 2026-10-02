"""Freeze saved candidates, input sources, proof renders and review status."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
KEYS=['chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross','scalloped_star']
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
items=[]
for number,key in enumerate(KEYS,1):
    folder=HERE/key
    item=json.loads((folder/'manifest.json').read_text())
    audit=json.loads((folder/'audit.json').read_text())
    assert all(audit['checks'].values())
    assert sha(folder/f'Sentinel_{key}_R11.blend')==item['candidate_sha256']
    item.update(number=number,author_status='pending',excluded=False,
                audit_sha256=sha(folder/'audit.json'),
                review_input_sha256=item['candidate_sha256'],
                rendered_previews={p.name:sha(p) for p in sorted((folder/'out').glob('*.png'))})
    assert len(item['rendered_previews'])==8
    items.append(item)
source=json.loads((HERE/'layout.json').read_text())['source_sha256']
source['C:/Users/danjo/Downloads/Red_Chi_Rho_sign.png']='63f4ea3c9e1feddef0315feb1872fc732e7ce511e23697b4cd3e25061771ffa1'
result={'date':'2026-10-02','request':'Adapt all six Hoplite patterns to the accepted Sentinel round shield; author decides exceptions after labeled preview.',
        'baseline_acceptance':{'candidate':'../no_boss_r10/Sentinel_No_Boss_R10.blend','words':'Good','scope':'Boss removal / filled face only'},
        'patterns':items,'source_sha256':source,
        'artwork_sha256':{str(p.relative_to(HERE)).replace('\\','/'):sha(p) for p in sorted((HERE/'artwork').glob('*'))},
        'adapter_sha256':{p:sha(HERE/p) for p in ['pattern_common.py','review.py','build.py']},
        'excluded_patterns':[],'chosen_patterns':None,'selection_status':'Pending author choice; all six available, plain accepted baseline retained.',
        'coverage':'Saved scene comparisons plus static red/blue atlas-path close/full/side/three-quarter proof. No motion, sprite, installation or randomizer changes.'}
(HERE/'manifest.json').write_text(json.dumps(result,indent=2))
