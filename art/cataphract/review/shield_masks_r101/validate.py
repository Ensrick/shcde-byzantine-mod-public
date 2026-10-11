"""Read back actual native rendered probe outputs; fail closed on missing coverage."""
from pathlib import Path
import json,hashlib,numpy as np
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[3];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((H/'receipt.json').read_text(encoding='utf8'));assert len(d['rows'])==16
results=[]
for row in d['rows']:
 images={}
 for v in row['views']:
  p=R/v['path'];assert sha(p)==v['sha256'];images[v['kind']]=np.asarray(Image.open(p).convert('RGBA'),dtype=np.int16)
 assert set(images)=={'red','blue','green','mask','legacy'}
 mask=images['mask'];core=mask[:,:,3]>252;eligible=mask[:,:,0];fixed=core&(eligible==0);team=core&(eligible==255);assert fixed.sum()>100 and team.sum()>100
 delta=np.max(np.abs(images['red'][:,:,:3]-images['blue'][:,:,:3]),axis=2);assert delta[fixed].max()<=1;assert delta[team].min()>64
 for alternate in ['blue','green']:
  response=np.max(np.abs(images['red'][:,:,:3]-images[alternate][:,:,:3]),axis=2);assert response[fixed].max()<=1;assert response[team].min()>64;assert np.array_equal(mask[:,:,3],images[alternate][:,:,3])
 assert np.array_equal(mask[:,:,3],images['red'][:,:,3]);assert not np.any(core&(eligible==0)&(delta>8))
 # A baseline mismatch is a required observed negative, never silently called a pass.
 old=images['legacy'];missed=int(np.count_nonzero(team&(old[:,:,0]<247)));over=int(np.count_nonzero(fixed&(old[:,:,0]>8)))
 results.append({'key':row['key'],'fixed_art_color_response_maximum_8bit':int(delta[fixed].max()),'fully_team_field_color_response_minimum_8bit':int(delta[team].min()),'source_alpha_exact':True,'source_shaded_art_fixed_in_rgb_probes':True,'legacy_team_field_pixels_missed':missed,'legacy_fixed_pixels_wrongly_tinted':over,'legacy_guard_rejects':bool(missed or over)})
assert sum(x['legacy_guard_rejects'] for x in results)==7
assert all(sha(R/p)==d for p,d in d['inputs'].items())
cat=json.loads((R/'art/cataphract/review/shield_packages_r100/catalog.json').read_text(encoding='utf8'));assert all(sha(R/v['library'])==v['sha256'] for v in cat['entries'])
(H/'regression.json').write_text(json.dumps({'status':'PASS isolated native 3D mask probes; legacy negative reproduced on7styles','checks':results,'native_images_read_back':80,'protected_libraries_unchanged':True,'scope':'One isolated front view, Raw/emissive geometry/render outputs. Fixed art change<=one8bit step; team-field change>64steps, alpha exact. Not lit all-angle/action sprites, texture/depth calibration or game QA.'},indent=2)+'\n',encoding='utf8')
print('PASS16 shields /80 native images; legacy eligibility rejected on7styles; original R100 library SHA unchanged.')
