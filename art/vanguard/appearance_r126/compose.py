from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;O=Path('C:/CodexArtReviews/vanguard-r126');V=O/'review'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
keys=['cross_bs_gold','four_discs_gold','chi_rho_gold'];labels=['Four-B cross','Four-disc cross','Gold Chi-Rho']
sheet=Image.new('RGB',(1050,890),(56,53,46));draw=ImageDraw.Draw(sheet)
for i,(key,label) in enumerate(zip(keys,labels)):
    x=i*350;draw.text((x+14,8),label,font=font,fill='white')
    for view,y,size in [('shield',40,(210,400)),('body',460,(320,390))]:
        im=Image.open(V/(key+'_'+view+'.png')).convert('RGBA');im=im.crop(im.getchannel('A').getbbox());im.thumbnail(size,Image.Resampling.LANCZOS)
        sheet.paste(im,(x+(350-im.width)//2,y),im)
sheet.save(V/'crosses_and_gold_chi_review.png')
print(V/'crosses_and_gold_chi_review.png')
