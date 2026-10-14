"""Read-only comparison of three visually suspect sheet cells to decoded pixels."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import numpy as np
from PIL import Image

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN.parent))
from common import FF

BANK = Path('__R39_BIND_WORK_FWD__/media/inspection_body_v6_source_v4')
OUT = BANK / 'review/diagnostic_sheet_cells_g52'
OUT.mkdir(exist_ok=False)
VIDEO = BANK / 'review/right_side/inspection_source_right_side.mp4'
observations = []
for index in (23, 33, 48):
    decoded = OUT / f'decoded_{index:03d}.png'
    command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-threads', '2',
               '-i', str(VIDEO), '-filter_threads', '1', '-vf',
               f'select=eq(n\\,{index}),scale=in_color_matrix=bt709:in_range=tv:out_range=full',
               '-frames:v', '1', '-n', str(decoded)]
    subprocess.run(command, check=True, capture_output=True, timeout=60)
    sheet_index, cell = divmod(index, 20)
    sheet = BANK / f'review/right_side/frames_{sheet_index + 1:03d}.jpg'
    with Image.open(sheet) as image:
        x, y = cell % 5 * 320, cell // 5 * 412
        crop = image.crop((x, y, x + 320, y + 384))
        crop.save(OUT / f'sheet_cell_{index:03d}.png')
        crop.close()
    with Image.open(decoded) as image, Image.open(BANK / f'right_side/frames/{index:04d}.png') as source:
        error = np.abs(np.asarray(image.convert('RGB'), np.int16) - np.asarray(source.convert('RGB'), np.int16))
        observations.append({'output_index': index, 'scene_frame': 2 * index,
                             'decoded_source_mean_abs_rgb': float(error.mean()),
                             'leg_region_mean_abs_rgb': float(error[370:500, 175:265].mean()),
                             'decoded_sha256': hashlib.sha256(decoded.read_bytes()).hexdigest()})
(OUT / 'OBSERVATIONS.json').write_text(json.dumps(observations, indent=2) + '\n', encoding='utf-8')
print(json.dumps(observations, indent=2))
