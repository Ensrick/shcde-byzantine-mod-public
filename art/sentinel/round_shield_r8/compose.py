from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
OUT=HERE/'out';font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
def pair(name,paths,labels):
    ims=[Image.open(p).convert('RGBA') for p in paths];w=max(i.width for i in ims);h=max(i.height for i in ims)
    sheet=Image.new('RGB',(w*len(ims),h+44),(24,24,28));d=ImageDraw.Draw(sheet)
    for n,(im,label) in enumerate(zip(ims,labels)):sheet.paste(im,(n*w,44),im);d.text((n*w+12,12),label,font=font,fill='white')
    sheet.save(OUT/name)
pair('fitted_views.png',[OUT/'after_threequarter.png',OUT/'after_side.png'],['Second shield: back view','Side: curved board'])
pair('options_back.png',[HERE.parent/'round_shield_r7/out/after_back.png',OUT/'after_back.png'],['First: red shield','Second: brown wood shield'])
pair('options_side.png',[HERE.parent/'round_shield_r7/out/after_side.png',OUT/'after_side.png'],['First shield','Second shield'])
pair('source_orientation.png',[OUT/'source_front.png',OUT/'source_back.png',OUT/'source_side.png'],['Front: boss / shaped rim','Back: grip bar','Side: shallow curve'])
pair('selection_labeled.png',[OUT/'selection.png'],['4 shield parts; 669 vertices'])
