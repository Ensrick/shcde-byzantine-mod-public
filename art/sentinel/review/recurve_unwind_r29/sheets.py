"""Reproduce the opened bow diagnostic sheets from actual rendered pixels."""
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';BG=(48,51,58)
def main():
 sheet=Image.new('RGB',(720,450),BG);d=ImageDraw.Draw(sheet)
 for i,label in enumerate(['before','after']):
  im=Image.open(OUT/f'{label}_profile_0160.png').convert('RGBA');sheet.paste(im,(i*360,0),im);d.text((i*360+10,427),['Previous reverse curve','Opened at full draw'][i],fill='white')
 sheet.save(OUT/'before_after_bow.jpg')
 sheet=Image.new('RGB',(6*300,420),BG);d=ImageDraw.Draw(sheet)
 for i,j in enumerate([165,167,169,171,173,175]):
  im=Image.open(OUT/f'front_{j:04}.png').convert('RGBA').crop((40,45,340,420));sheet.paste(im,(i*300,0),im);d.text((i*300+8,389),f'{(j-1)/60:.3f}s',fill='white')
 sheet.save(OUT/'release_neighborhood.jpg')
 fs=sorted(OUT.glob('game_*.png'));assert len(fs)==119;boxes=[Image.open(f).getbbox() for f in fs]
 b=(min(x[0] for x in boxes),min(x[1] for x in boxes),max(x[2] for x in boxes),max(x[3] for x in boxes))
 sheet=Image.new('RGB',(10*160,12*184),BG);d=ImageDraw.Draw(sheet)
 for i,f in enumerate(fs):
  im=Image.open(f).convert('RGBA').crop(b);im=im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST);im.thumbnail((160,160),Image.Resampling.NEAREST);x=i%10*160;y=i//10*184;sheet.paste(im,(x+(160-im.width)//2,y),im);d.text((x+4,y+165),f'{(int(f.stem.split("_")[-1])-1)/60:.2f}s',fill='white')
 sheet.save(OUT/'game_complete_pixel_zoom.jpg')
if __name__=='__main__':main()
