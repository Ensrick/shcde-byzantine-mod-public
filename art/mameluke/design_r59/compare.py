"""Layout-only comparison; both subjects are native Blender render pixels."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path('D:/CodexArt/shcde-mameluke-design/design_r59');B=O.parent/'design_r58'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
sheet=Image.new('RGB',(1024,548),(35,38,42));draw=ImageDraw.Draw(sheet)
for col,(root,label) in enumerate(((B,'R58: visible lance'),(O,'R59: hidden throughout shooting'))):
    im=Image.open(root/'probe/stationary_forward_side.png').convert('RGBA')
    bg=Image.new('RGBA',im.size,(208,210,212,255));bg.alpha_composite(im)
    sheet.paste(bg.convert('RGB'),(col*512,36));draw.text((col*512+12,8),label,font=font,fill='white')
sheet.save(O/'lance_visibility_before_after.jpg',quality=94)
