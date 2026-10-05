from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parent
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
def sheet(name,entries,width=1200,height=550):
 result=Image.new('RGB',(width,height),'#202026');draw=ImageDraw.Draw(result);cell=width//len(entries)
 for i,(path,title) in enumerate(entries):
  im=Image.open(path).convert('RGBA');im.thumbnail((cell,height-45),Image.Resampling.LANCZOS)
  result.paste(im,(i*cell+(cell-im.width)//2,45),im);draw.text((i*cell+12,8),title,font=font,fill='white')
 result.save(root/name,quality=94)
sheet('left_overhand_review.jpg',[(root/'frames'/f'{v}.png',label) for v,label in [('front','Front'),('quarter','Three-quarter'),('left','Left side')]])
sheet('left_hand_before_after.jpg',[(root.parent/'guard_r5_tilted/frames/front.png','Previous: palm up'),(root/'frames/front.png','New: overhand')],900,610)
sheet('arm_diagnostic.jpg',[(root/'frames'/f'{v}.png',label) for v,label in [('unobstructed_front','Kit hidden: front'),('unobstructed_left','Kit hidden: left')]],800,550)
print('R6 review sheets composed from actual saved-scene renders.')
