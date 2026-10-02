from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
OUT=HERE/'out'
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
def pair(name,files,labels):
    images=[Image.open(OUT/p).convert('RGBA') for p in files]
    w=max(im.width for im in images);h=max(im.height for im in images)
    sheet=Image.new('RGB',(w*len(images),h+44),(24,24,28));draw=ImageDraw.Draw(sheet)
    for i,(im,label) in enumerate(zip(images,labels)):
        draw.text((i*w+12,12),label,fill='white',font=font)
        sheet.paste(im,(i*w,44),im)
    sheet.save(OUT/name)
pair('back_comparison.png',['before_back.png','after_back.png'],['Previous flat shield','Downloaded curved shield'])
pair('side_comparison.png',['before_side.png','after_side.png'],['Previous mount','Curved shield fitted on back'])
pair('source_orientation.png',['source_front.png','source_back.png','source_side.png'],['SOURCE FRONT: boss + metal bar','SOURCE BACK: two straps','SOURCE SIDE: shallow curve'])
pair('fitted_views.png',['after_threequarter.png','after_side.png'],['Back three-quarter','Side: outward curve'])
im=Image.open(OUT/'selection.png').convert('RGBA');sheet=Image.new('RGB',(im.width,im.height+44),(24,24,28));sheet.paste(im,(0,44),im)
ImageDraw.Draw(sheet).text((10,12),'Shield only: 1,736 verts / 1,762 faces',font=small,fill='white');sheet.save(OUT/'selection_labeled.png')
