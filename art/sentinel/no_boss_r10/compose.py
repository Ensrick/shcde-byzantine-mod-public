from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';R9=HERE.parent/'team_shield_r9/out'
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
def pair(name,paths,labels):
    ims=[Image.open(p).convert('RGBA') for p in paths];w=max(im.width for im in ims);h=max(im.height for im in ims)
    sheet=Image.new('RGB',(w*len(ims),h+44),(24,24,28));d=ImageDraw.Draw(sheet)
    for n,(im,label) in enumerate(zip(ims,labels)):sheet.paste(im,(n*w,44),im);d.text((n*w+12,12),label,font=font,fill='white')
    sheet.save(OUT/name)
pair('boss_comparison.png',[R9/'red_close.png',OUT/'red_close.png'],['Previous central boss','Boss removed; center filled'])
pair('team_close.png',[OUT/'red_close.png',OUT/'blue_close.png'],['Red team','Blue team'])
pair('team_full.png',[OUT/'red_back.png',OUT/'blue_back.png'],['Red team','Blue team'])
pair('fitted_views.png',[OUT/'red_threequarter.png',OUT/'red_side.png'],['Back three-quarter','Side: curved board'])
pair('selection_labeled.png',[OUT/'selection.png'],['Selected boss: 219 verts / 386 faces'])
