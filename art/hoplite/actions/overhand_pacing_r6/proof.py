"""Matched elapsed-time recovery complaint proof; exact R3-locked cameras."""
from pathlib import Path
import sys
from PIL import Image
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1]
sys.path.insert(0,str(HOP/'review/tools'));sys.dont_write_bytecode=True
from atlas_gif import tinted,TEAMS,with_bands
OUT=HOP/'review/overhand_pacing_r6_2026-10-03';OUT.mkdir(parents=True,exist_ok=True)
sheet=Image.new('RGB',(864,816))
for row,view in enumerate(('game','side')):
    im=Image.new('RGB',(864,352))
    for col,root in enumerate((HERE.parent/'overhand_pacing_r5',HERE)):
        key=f'overhand_level_{view}_020';folder=root/'out/review'
        beauty=Image.open(folder/(key+'.png'));mask=Image.open(folder/(key+'_mask.png'))
        im.paste(tinted(beauty,mask,TEAMS['red']),(col*432,0))
    sheet.paste(with_bands(im,f'{view} view | previous R5 (left), slower recovery R6 (right)',
        'Same elapsed time: 500 ms from start / 175 ms after contact | pose path unchanged'),(0,row*408))
sheet.save(OUT/'before_after_recovery.png')
