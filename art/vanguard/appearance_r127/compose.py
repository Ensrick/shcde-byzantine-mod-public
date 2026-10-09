from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path('C:/CodexArtReviews/vanguard-r127');V=O/'review'
old=Path('C:/CodexArtReviews/vanguard-r125/review')
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
sheet=Image.new('RGB',(800,860),(56,53,46));draw=ImageDraw.Draw(sheet)
def paste(path,x,y,w,h):
    image=Image.open(path).convert('RGBA');image=image.crop(image.getchannel('A').getbbox());image.thumbnail((w,h),Image.Resampling.LANCZOS)
    sheet.paste(image,(x+(w-image.width)//2,y),image)
for i,(key,label) in enumerate([('cross_bs_gold','Four-B cross'),('four_discs_gold','Four-disc cross')]):
    x=i*400;draw.text((x+12,8),label,font=font,fill='white');paste(V/(key+'_shield.png'),x+70,40,260,420)
    draw.text((x+8,480),'Earlier top row',font=font,fill='white');draw.text((x+208,480),'Restored, no boss',font=font,fill='white')
    paste(old/('pattern_'+key+'.png'),x+5,515,190,330);paste(V/(key+'_body.png'),x+205,515,190,330)
sheet.save(V/'two_cross_layout_review.png');print(V/'two_cross_layout_review.png')
