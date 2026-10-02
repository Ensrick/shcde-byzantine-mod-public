from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
for view in ['rear','side']:
    sheet=Image.new('RGB',(960,548),(43,45,46));draw=ImageDraw.Draw(sheet)
    draw.text((14,8),'Sentinel helmet leather — '+view+' view',font=font,fill='white')
    for i,(which,label) in enumerate([('before','Before: leather bound in old walking pose'),('after','After: fitted to corrected standing pose')]):
        im=Image.open(OUT/(which+'_'+view+'.png')).convert('RGBA');bg=Image.new('RGBA',im.size,(43,45,46,255));bg.alpha_composite(im);sheet.paste(bg.convert('RGB'),(i*480,38));draw.text((i*480+14,522),label,font=font,fill='white')
    sheet.save(OUT/(view+'_comparison.png'))
