from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
SMALL=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
def tile(file,w,h):
    image=Image.open(OUT/file).convert('RGBA');image.thumbnail((w,h));background=Image.new('RGBA',(w,h),(43,45,46,255));background.alpha_composite(image,((w-image.width)//2,(h-image.height)//2));return background.convert('RGB')
sheet=Image.new('RGB',(800,528),(43,45,46));draw=ImageDraw.Draw(sheet);draw.text((14,10),'Sentinel — standing carry study',font=FONT,fill='white')
for i,(which,label) in enumerate([('before','Existing standing rest'),('after','New arm / wrist study')]):
    sheet.paste(tile('saved_'+which+'_threequarter.png',400,466),(400*i,42));draw.text((400*i+14,503),label,font=SMALL,fill='white')
sheet.save(OUT/'standing_comparison.png')
sheet=Image.new('RGB',(1280,700),(43,45,46));draw=ImageDraw.Draw(sheet);draw.text((14,10),'Standing carry — front / side / three-quarter / back',font=FONT,fill='white')
for i,suffix in enumerate(['front','side','threequarter','back']):sheet.paste(tile('saved_after_'+suffix+'.png',320,640),(320*i,42))
sheet.save(OUT/'standing_views.png')
sheet=Image.new('RGB',(1200,440),(43,45,46));draw=ImageDraw.Draw(sheet);draw.text((14,10),'Standing arm diagnostic — equipment hidden',font=FONT,fill='white')
for i,suffix in enumerate(['front','side','threequarter']):sheet.paste(tile('saved_after_bare_'+suffix+'.png',400,400),(400*i,40))
sheet.save(OUT/'arms_close.png')
