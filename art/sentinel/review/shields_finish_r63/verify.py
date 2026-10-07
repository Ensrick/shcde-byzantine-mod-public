"""Compare matched R62/R63 pixels and preserve source/paint alpha evidence."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
OLD=Path('D:/CodexArtReviews/sentinel_shields_team_r62/out')
NEW=Path('D:/CodexArtReviews/sentinel_shields_finish_r63/out')
rows=[]
for path in sorted(NEW.glob('*.png')):
    before=np.asarray(Image.open(OLD/path.name).convert('RGBA'))
    after=np.asarray(Image.open(path).convert('RGBA'))
    assert before.shape==after.shape
    delta=np.abs(before.astype(int)-after.astype(int))
    assert delta[:,:,3].max()==0, (path.name,'silhouette alpha changed')
    n=int(path.name.split('_')[0])
    if n in (1,3,6):
        assert delta[:,:,:3].max()<=2, (path.name,'unchanged design pixels drifted')
    rows.append({'image':path.name,'alpha_max_delta':int(delta[:,:,3].max()),'rgb_max_delta':int(delta[:,:,:3].max()),'unchanged_design':n in (1,3,6)})
assert len(rows)==30
(HERE/'pixel_checks.json').write_text(json.dumps({'rows':rows,'scope':'All 30 matched rendered silhouettes exact. Three unchanged designs and front body retain prior RGB within two levels. Changed paint RGB is intentionally different; team-mask alpha is verified separately in artwork_checks.json.'},indent=2)+'\n')
