"""Pack all phase sheets into two complete inspection mosaics per view."""
from pathlib import Path
import json,sys
from PIL import Image
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());root=Path(m['raw_render_root'])/'review'
for view in sys.argv[1:] or ('front_quarter','side','rear_quarter','sword_side'):
    for band in range(2):
        result=Image.new('RGB',(1280,2168),(35,35,35));panels=[]
        for i in range(band*5+1,band*5+6):
            im=Image.open(root/f'qa_{view}_{i}.jpg')
            for j in range(8 if i!=10 else 6):panels.append(im.crop((j%4*256,j//4*271,j%4*256+256,j//4*271+271)))
        for i,im in enumerate(panels):result.paste(im,(i%5*256,i//5*271))
        result.save(root/f'all_phases_{view}_{band+1}.jpg',quality=94)
