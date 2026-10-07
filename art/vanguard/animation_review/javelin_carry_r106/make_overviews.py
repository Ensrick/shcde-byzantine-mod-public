"""All material phases in one inspection mosaic for each short gait/view."""
import json,sys,math
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;kind=sys.argv[1];m=json.loads((HERE/f'manifest_{kind}.json').read_text());root=Path(m['raw_render_root'])/'review';count=(m['frames'][1]-m['frames'][0])//2
for view in sys.argv[2:] or ('front_quarter','side','sword_side','rear_quarter'):
    out=Image.new('RGB',(1280,271*math.ceil(count/5)),(35,35,35))
    for i in range(count):
        sheet=Image.open(root/f'qa_{view}_{i//8+1}.jpg');j=i%8;panel=sheet.crop((j%4*256,j//4*271,j%4*256+256,j//4*271+271));out.paste(panel,(i%5*256,i//5*271))
    out.save(root/f'all_phases_{view}.jpg',quality=94)
