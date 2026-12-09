"""Quantify whether aiming directions actually repeat the rendered lower layer."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image


RAW = Path(__file__).resolve().parent.parent/'r164/_work/raw'


def decode(folder, row):
    payload = (folder/row['path']).read_bytes()
    if sha256(payload).hexdigest() != row['sha256']:
        raise ValueError('Raw sprite hash changed')
    with Image.open(BytesIO(payload)) as image:
        return np.asarray(image.convert('RGBA'))


def main():
    result = []
    phases = {0, 8, 24, 35, 52, 63}
    for family, tracks in [('moving',range(8)),('standing',range(4))]:
        seen = {}
        for track in tracks:
            folder = RAW/f'{family}_aim_{track}'
            receipt = json.loads((folder/'frames.json').read_bytes())
            rows = [row for row in receipt['frames'] if row['phase_index'] in phases]
            assert len(rows)==len(phases)*8 and receipt['complete']
            observations = dict(family=family, aim=track, pairs=len(rows), rgba_exact=0, alpha_exact=0,
                                id_red_exact=0, seat_exact=0, maximum_rgb_delta=0, maximum_alpha_delta=0)
            for row in rows:
                key = row['key']
                image = decode(folder,row['images']['lower'])
                ids = decode(folder,row['images']['lower_id'])[:, :, 0]
                anchor = row['seat_anchor_px']
                if track==0:
                    seen[key]=(image,ids,anchor)
                    continue
                baseline, reference_ids, prior = seen[key]
                alpha = image[:,:,3]
                d = np.abs(image.astype(np.int16)-baseline.astype(np.int16))
                rgb = d[:,:,0:3][(alpha>0)|(baseline[:,:,3]>0)]
                observations['rgba_exact'] += int(not d.any())
                observations['alpha_exact'] += int(not d[:,:,3].any())
                observations['id_red_exact'] += int(np.array_equal(ids,reference_ids))
                observations['seat_exact'] += int(anchor==prior)
                observations['maximum_rgb_delta'] = max(observations['maximum_rgb_delta'],int(rgb.max(initial=0)))
                observations['maximum_alpha_delta'] = max(observations['maximum_alpha_delta'],int(d[:,:,3].max(initial=0)))
            if track:
                result.append(observations)
    print(json.dumps(dict(scope='lower layer, same phase and facing versus aim zero within standing or moving',
                          phase_indices=sorted(phases), comparisons=result),indent=2))


if __name__=='__main__':
    main()
