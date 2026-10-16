"""Read back complete native framing, motion, global-palette GIF and six sheets."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--review',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    render=json.loads((a.review/'render/render.json').read_text())
    media=json.loads((a.review/'proof/media.json').read_text())
    sheets=json.loads((a.review/'sheets/sheets.json').read_text())
    assert render['candidate_sha256']==media['candidate_sha256']==sheets['candidate_sha256']
    assert render['engine']=='CYCLES' and render['states']==['bare'] and not render['live_physics']
    assert render['frames']==list(range(121,198,2)) and len(render['views'])==6
    framing=[]
    for view in render['views']:
        minimum_margin=10000
        for index in range(len(render['frames'])):
            neutral=np.asarray(Image.open(a.review/f'render/neutral_bare_{view}_{index:03d}.png').convert('RGBA'))
            mask=np.asarray(Image.open(a.review/f'render/mask_bare_{view}_{index:03d}.png').convert('RGBA'))
            assert np.array_equal(neutral[:,:,3],mask[:,:,3])
            y,x=np.nonzero(neutral[:,:,3]>0)
            assert len(x)>1000
            margin=min(x.min(),y.min(),neutral.shape[1]-1-x.max(),neutral.shape[0]-1-y.max())
            minimum_margin=min(minimum_margin,int(margin))
        assert minimum_margin>2,(view,minimum_margin)
        framing.append(dict(view=view,frames=39,minimum_alpha_margin_pixels=minimum_margin))
    animation=media['animations'][0]
    gif=Path(animation['path'])
    assert sha(gif)==animation['sha256']
    errors=[]
    movement=0
    with Image.open(gif) as decoded:
        assert decoded.n_frames==39
        before=None
        for index,row in enumerate(media['outputs']):
            decoded.seek(index)
            assert decoded.info['duration']==animation['frame_durations_ms'][index]
            source=Path(row['path'])
            assert sha(source)==row['sha256']
            actual=np.asarray(decoded.convert('RGB'),dtype=np.int16)
            expected=np.asarray(Image.open(source).convert('RGB'),dtype=np.int16)
            errors.append(float(np.abs(actual-expected).mean()))
            if before is not None:
                movement+=int(np.count_nonzero(actual!=before))
            before=actual
        assert movement>10000 and max(errors)<3.,(movement,max(errors))
    assert len(sheets['outputs'])==6
    for row in sheets['outputs']:
        path=Path(row['path'])
        assert row['frames']==39 and sha(path)==row['sha256']
        with Image.open(path) as im: im.verify()
    a.out.write_text(json.dumps(dict(candidate_sha256=media['candidate_sha256'],
        status='PASS native six-view framing and media readback',framing=framing,
        gif_sha256=sha(gif),frames=39,playback_seconds=animation['playback_duration_seconds'],
        maximum_gif_quantization_mean_absolute_error=max(errors),
        decoded_changed_colour_samples=movement,sheets=sheets['outputs'],
        scope='File-based verification, not author motion/cloth/game approval.'),indent=2)+'\n')
    print('PASS 234 framed native views, 39 decoded GIF frames and six chronological sheets')


if __name__=='__main__': main()
