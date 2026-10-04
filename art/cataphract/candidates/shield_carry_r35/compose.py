"""Arrange actual Blender renders for review; no artwork edits."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_carry_r35'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
def sheet(name,items,size):
 im=Image.new('RGB',(len(items)*size,size+42),(24,26,29));d=ImageDraw.Draw(im)
 for i,(label,path) in enumerate(items):
  src=Image.open(path).convert('RGBA');src.thumbnail((size,size),Image.Resampling.LANCZOS)
  d.text((i*size+10,8),label,fill=(240,240,240),font=font);im.paste(src,(i*size+(size-src.width)//2,42+(size-src.height)//2),src)
 im.save(OUT/name)
sheet('arm_angles.png',[(n,OUT/(p+'.png')) for n,p in [('Front — shield hidden','arm_front'),('Side — shield hidden','arm_side'),('Quarter — shield hidden','arm_quarter')]],480)
sheet('before_after.png',[('Previous: palm turned up',R/'art/cataphract/review/shield_hand_r34/arm_front.png'),('Palm turned inward',OUT/'arm_front.png')],580)
sheet('shield_and_hand.png',[('Shield carried',OUT/'shield_on.png'),('Inner hand — gear hidden',OUT/'hand_inner.png')],520)
print('R35 review sheets assembled')
