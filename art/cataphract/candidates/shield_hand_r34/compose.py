from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_hand_r34'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
def sheet(name,items,columns,size):
 rows=(len(items)+columns-1)//columns;im=Image.new('RGB',(columns*size,rows*(size+42)),(24,26,29));d=ImageDraw.Draw(im)
 for i,(label,file) in enumerate(items):
  src=Image.open(file).convert('RGBA');src.thumbnail((size,size),Image.Resampling.LANCZOS);x=(i%columns)*size;y=(i//columns)*(size+42)
  d.text((x+12,y+8),label,fill=(240,240,240),font=font);im.paste(src,(x+(size-src.width)//2,y+42+(size-src.height)//2),src)
 im.save(OUT/name)
sheet('before_after.png',[('Previous: wrist folded backwards',R/'art/cataphract/review/rider_cleanup_r33/arm_front.png'),('Corrected wrist / source-based fist',OUT/'arm_front.png')],2,580)
sheet('hand_closeups.png',[('Front (shield hidden)',OUT/'neutral_front.png'),('Outer (shield hidden)',OUT/'neutral_outer.png'),('Inner (horse armor hidden)',OUT/'hand_inner_unobstructed.png')],3,480)
sheet('arm_angles.png',[('Front',OUT/'arm_front.png'),('Side',OUT/'arm_side.png'),('Quarter',OUT/'arm_quarter.png')],3,480)
print('R34 review sheets assembled')
