"""Expanded direct-aim/release frames and actual production pixel crop."""
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';BG=(48,51,58)
def pic(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im);return bg.convert('RGB')
def main():
 for name,indices in [('aim_neighborhood',[53,65,77,89,101,111,123]),('release_neighborhood',[129,131,133,135,137,139])]:
  sheet=Image.new('RGB',(len(indices)*300,420),BG);draw=ImageDraw.Draw(sheet)
  for i,j in enumerate(indices):
   im=pic(OUT/f'front_{j:04}.png').crop((40,45,340,420));sheet.paste(im,(i*300,0));draw.text((i*300+8,389),f'{(j-1)/60:.3f}s',fill='white')
  sheet.save(OUT/(name+'.jpg'))
 fs=sorted(OUT.glob('game_*.png'));assert len(fs)==101
 boxes=[Image.open(f).getbbox() for f in fs];b=(min(x[0] for x in boxes),min(x[1] for x in boxes),max(x[2] for x in boxes),max(x[3] for x in boxes))
 sheet=Image.new('RGB',(1600,11*184),BG);draw=ImageDraw.Draw(sheet)
 for i,f in enumerate(fs):
  im=Image.open(f).convert('RGBA').crop(b);im=im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST);im.thumbnail((160,160),Image.Resampling.NEAREST);x=i%10*160;y=i//10*184;sheet.paste(im,(x+(160-im.width)//2,y),im);draw.text((x+4,y+165),f'{(int(f.stem.split("_")[-1])-1)/60:.2f}s',fill='white')
 sheet.save(OUT/'game_complete_pixel_zoom.jpg')
 sheet=Image.new('RGB',(1080,900),BG);draw=ImageDraw.Draw(sheet)
 for row,kind in enumerate(['before','after']):
  for i in range(3):
   sheet.paste(pic(OUT/f'comparison_{kind}_{i+1:04}.png'),(i*360,row*450));draw.text((i*360+8,row*450+425),f'{kind}: '+['aiming begins','draw toward target','full draw'][i],fill='white')
 sheet.save(OUT/'before_after_preparation.jpg')
if __name__=='__main__':main()
