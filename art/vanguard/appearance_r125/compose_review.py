import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
O=Path('C:/CodexArtReviews/vanguard-r125');V=O/'review'
receipt=json.loads((O/'review_receipt.json').read_text())
def crop(path):
    im=Image.open(path).convert('RGBA');return im.crop(im.getchannel('A').getbbox())
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
def panel(files,labels,cols,w=240,h=360):
    rows=(len(files)+cols-1)//cols;sheet=Image.new('RGB',(cols*w,rows*h),(56,53,46));d=ImageDraw.Draw(sheet)
    for i,(file,label) in enumerate(zip(files,labels)):
        x=(i%cols)*w;y=(i//cols)*h;im=crop(file);im.thumbnail((w-16,h-42),Image.Resampling.LANCZOS)
        sheet.paste(im,(x+(w-im.width)//2,y+30+(h-42-im.height)//2),im);d.text((x+8,y+5),label,font=font,fill='white')
    return sheet
panel([r['path'] for r in receipt['patterns']],[r['key'].replace('_',' ') for r in receipt['patterns']],7,w=180,h=300).save(V/'all_painted_shields.png')
panel([V/'source_before.png',V/'team_red.png',V/'team_blue.png',V/'team_green.png'],['Source / before','Candidate / red','Candidate / blue','Candidate / green'],4).save(V/'armor_and_team_review.png')
panel([V/('model_'+s+'.png') for s in ['front','side','rear']],['Front','Side','Back'],3).save(V/'turnaround.png')
counts={}
for name in ['legacy_team_mask','unique_mesh_team_mask','paint_team_mask']:
    a=np.array(Image.open(V/(name+'.png')).convert('RGBA'));counts[name]=int(((a[:,:,0]>200)&(a[:,:,3]>100)).sum())
assert counts['unique_mesh_team_mask']>counts['legacy_team_mask']*2,counts
assert 0<counts['paint_team_mask']<counts['unique_mesh_team_mask'],counts
(O/'mask_pixel_regression.json').write_text(json.dumps({'pixels':counts,'coverage':'Exact current R105 mesh, same fixed camera/lighting/pose. Legacy material clearing RED; in-place replacement GREEN; emblems excluded from the shader-derived mask.','author_review':'pending'},indent=2)+'\n')
print(counts)
