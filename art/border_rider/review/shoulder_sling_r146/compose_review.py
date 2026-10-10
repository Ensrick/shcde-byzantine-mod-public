"""Layout native frames; GIFs keep the original four-second shooting cycle."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent
BG=(139,139,139);FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def frame(row):
 path=O/row['file'];assert sha(path)==row['sha256']
 image=Image.open(path).convert('RGBA');out=Image.new('RGBA',image.size,BG+(255,));out.alpha_composite(image)
 return out.convert('RGB')

def main():
 manifest=json.loads((O/'render_manifest.json').read_bytes());views=list(manifest['views']);outputs=[]
 for action in manifest['actions']:
  lookup={(r['view'],r['frame']):frame(r) for r in action['frames']};frames=[]
  for f in range(691,811,2):
   out=Image.new('RGB',(1680,800),BG);draw=ImageDraw.Draw(out)
   for i,v in enumerate(views):
    out.paste(lookup[(v,f)],(i*560,40));draw.text((i*560+12,9),v.replace('_',' ').title(),font=FONT,fill=(20,20,20))
   frames.append(out)
  palette_sheet=Image.new('RGB',(8*336,8*160),BG)
  for i,im in enumerate(frames):palette_sheet.paste(im.resize((336,160),Image.Resampling.LANCZOS),((i%8)*336,(i//8)*160))
  palette=palette_sheet.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
  encoded=[im.resize((1260,600),Image.Resampling.LANCZOS).quantize(palette=palette,dither=Image.Dither.NONE) for im in frames];duration=[(60,70,70)[i%3] for i in range(60)]
  path=O/(action['id']+'_shoulder_sling.gif');encoded[0].save(path,save_all=True,append_images=encoded[1:],duration=duration,loop=0,optimize=False,disposal=2)
  with Image.open(path) as saved:
   clock=[];total=0
   for i in range(saved.n_frames):saved.seek(i);clock.append(total);total+=saved.info['duration']
   assert total==4000
   samples=(0,5,10,15,20,25,30,35,40,45,50,59);sheet=Image.new('RGB',(4*840,3*430),BG);d=ImageDraw.Draw(sheet)
   for k,index in enumerate(samples):
    time=sum(duration[:index]);j=max(i for i,t in enumerate(clock) if t<=time);saved.seek(j);im=saved.convert('RGB').resize((840,400),Image.Resampling.LANCZOS)
    x=k%4*840;y=k//4*430;sheet.paste(im,(x,y+30));d.text((x+8,y+2),f'{index*2/30:.2f}s',font=FONT,fill=(20,20,20))
   decoded=O/(action['id']+'_decoded_phases.jpg');sheet.save(decoded,quality=94)
  # Full native front/side/rear at release. No invented view or character edit.
  still=Image.new('RGB',(1680,800),BG);d=ImageDraw.Draw(still)
  for i,v in enumerate(views):still.paste(lookup[(v,751)],(i*560,40));d.text((i*560+12,9),v.replace('_',' ').title(),font=FONT,fill=(20,20,20))
  stillpath=O/(action['id']+'_three_angles.jpg');still.save(stillpath,quality=96)
  outputs.append({'action':action['id'],'gif':path.name,'gif_sha256':sha(path),'size_bytes':path.stat().st_size,'gif_resolution':[1260,600],'duration_s':4,'native_fps':30,'preview_fps':15,'decoded_phases':decoded.name,'decoded_sha256':sha(decoded),'still':stillpath.name,'still_sha256':sha(stillpath)})
 (O/'layout_manifest.json').write_text(json.dumps({'schema':'r146-native-review-layout/1','render_manifest_sha256':sha(O/'render_manifest.json'),'outputs':outputs,'grey_backing_only':True,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
 print(json.dumps(outputs,indent=2))
if __name__=='__main__':main()
