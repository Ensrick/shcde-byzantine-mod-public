"""Recolor native vector layers, preserving layout and exact alpha eligibility."""
import hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
UNIT=HERE.parents[1]
ART=HERE/'artwork'
ART.mkdir(exist_ok=True)
WHITE='#ecebdc'  # exact approved crescent/star/ring fill
GOLD='#f1be6a'   # median gold-interior RGB from the original Chi-Rho sign
SOURCES={'flower_border':'shield_patterns_r11','diamond_ring':'shield_patterns_r15',
         'tetragrammatic_cross':'shield_patterns_r12','four_discs_cross':'shield_patterns_r12'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
records={}
for key,folder in SOURCES.items():
    source=UNIT/folder/'artwork'/f'{key}.json'
    original=json.loads(source.read_text())
    layers=[(points, WHITE if key in ('flower_border','diamond_ring') else GOLD)
            if fill and fill!='#151a20' else (points,fill) for points,fill in original]
    assert [p for p,c in original]==[p for p,c in layers]
    image=Image.new('RGBA',(3072,3072));draw=ImageDraw.Draw(image)
    for j,(points,fill) in enumerate(layers):
        poly=[((.5+x/2)*3072,(.5-y/2)*3072) for x,y in points]
        draw.polygon(poly,fill=fill or (0,0,0,0))
        if key=='flower_border' and j>=4:
            draw.line(poly+[poly[0]],fill='#151a20',width=round(.003/.279*3072/2),joint='curve')
    result=image.resize((1024,1024),Image.Resampling.LANCZOS)
    old=Image.open(UNIT/folder/'artwork'/f'{key}.png').convert('RGBA')
    assert np.array_equal(np.asarray(result)[:,:,3],np.asarray(old)[:,:,3]), 'Alpha changed'
    result.save(ART/f'{key}.png')
    (ART/f'{key}.json').write_text(json.dumps(layers,separators=(',',':')))
    records[key]={'source':source.relative_to(UNIT).as_posix(),'source_sha256':sha(source),
                  'artwork_sha256':sha(ART/f'{key}.png'),'vector_coordinates_exact':True,'alpha_exact':True,
                  'fill':WHITE if key in ('flower_border','diamond_ring') else GOLD}
(HERE/'artwork_checks.json').write_text(json.dumps({'white':WHITE,'gold':GOLD,'gold_reference':'Original Chi-Rho sign: median motif interior RGB with R>210/G>110/B>60; 486812 pixels. Original sign remains untouched.','patterns':records},indent=2)+'\n')
