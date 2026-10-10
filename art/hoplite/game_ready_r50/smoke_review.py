"""Native-size contact sheet of export probes; no source pixels are altered."""
from pathlib import Path
from PIL import Image,ImageDraw
OUT=Path('D:/CodexArtReviews/hoplite_game_ready_r50');sheet=Image.new('RGB',(8*140,3*160),(90,90,90));draw=ImageDraw.Draw(sheet)
folder=OUT/'smoke/chi_rho/black/frames/dig_private'
for y,p in enumerate((1,30,60)):
 for f in range(8):
  im=Image.open(folder/f'dig_private_p{p:02}_f{f}.png').convert('RGBA');box=im.getchannel('A').getbbox();im=im.crop(box)
  sheet.paste(im,(f*140+(140-im.width)//2,y*160+20),im);draw.text((f*140+4,y*160+2),f'pose {p}, facing {f}',fill='white')
sheet.save(OUT/'smoke_native_review.png')
