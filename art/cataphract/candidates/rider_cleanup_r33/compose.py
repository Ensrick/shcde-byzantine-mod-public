"""Arrange unedited Blender proofs into compact labelled review sheets."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/rider_cleanup_r33'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
def sheet(name,items,columns,size):
 rows=(len(items)+columns-1)//columns;canvas=Image.new('RGB',(columns*size,rows*(size+40)),(23,25,29));d=ImageDraw.Draw(canvas)
 for i,(label,file) in enumerate(items):
  im=Image.open(OUT/file).convert('RGBA');im.thumbnail((size,size),Image.Resampling.LANCZOS)
  x=(i%columns)*size;y=(i//columns)*(size+40)
  d.text((x+12,y+8),label,font=font,fill=(238,239,240));canvas.paste(im,(x+(size-im.width)//2,y+40+(size-im.height)//2),im)
 canvas.save(OUT/name)
sheet('before_after.png',[('Hand: before (shield hidden)','hand_before.png'),('Hand: native fist restored','hand_native_fist.png'),('Neck and helmet: before','helmet_collar_before.png'),('Bib removed / worn steel finish','helmet_collar_after.png')],2,520)
sheet('mounted_angles.png',[('Front','mounted_front.png'),('Quarter','mounted_quarter.png'),('Side','mounted_side.png'),('Back','mounted_back.png')],4,400)
sheet('arm_angles.png',[('Front: shield hidden','arm_front.png'),('Side: shield hidden','arm_side.png'),('Quarter: shield hidden','arm_quarter.png')],3,420)
print('R33 review sheets composed')
