"""Layout native renders with grey backing, stable GIF palette and phase review.

Never alter textures, equipment placement, geometry, poses or character pixels.
"""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
BG=(139,139,139);FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
LABELS={'back_quarter':'Rear quarter','game':'Game view'}
def read(row):
 p=O/row['file'];assert sha(p)==row['sha256'];s=Image.open(p).convert('RGBA');d=Image.new('RGBA',s.size,BG+(255,));d.alpha_composite(s);return d.convert('RGB')
def gif(path,frames):
 sw=Image.new('RGB',(8*256,((len(frames)+7)//8)*180),BG)
 for i,im in enumerate(frames):sw.paste(im.resize((256,180),Image.Resampling.LANCZOS),((i%8)*256,(i//8)*180))
 pal=sw.quantize(colors=256,method=Image.Quantize.MEDIANCUT);out=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in frames]
 duration=[(60,70,70)[i%3] for i in range(len(out))];duration[-1]=500
 out[0].save(path,save_all=True,append_images=out[1:],duration=duration,loop=0,optimize=False,disposal=2)
 with Image.open(path) as saved:
  count=saved.n_frames;clocks=[];total=0
  for i in range(count):saved.seek(i);clocks.append(total);total+=saved.info['duration']
  assert total==sum(duration)
  sheet=Image.new('RGB',(4*560,3*350),BG)
  for k,index in enumerate((0,5,10,15,20,25,30,35,40,45,50,60)):
   elapsed=sum(duration[:index]);j=max(i for i,t in enumerate(clocks) if t<=elapsed);saved.seek(j);im=saved.convert('RGB');im.thumbnail((560,325),Image.Resampling.LANCZOS)
   x=(k%4)*560;y=(k//4)*350;sheet.paste(im,(x,y+25));ImageDraw.Draw(sheet).text((x+4,y),f'{index*2/30:.2f}s',font=FONT,fill=(20,20,20))
  decoded=path.with_name(path.stem+'_decoded.jpg');sheet.save(decoded,quality=94)
 return {'file':path.name,'sha256':sha(path),'source_frames':len(frames),'decoded_frames':count,'duration_s':total/1000,'decoded_sheet':decoded.name,'decoded_sha256':sha(decoded)}
def main():
 manifest=json.loads((O/'render_manifest.json').read_bytes());views=list(manifest['views']);outputs=[];lookup={}
 for action in manifest['actions']:
  for r in action['frames']:lookup[(action['id'],r['view'],r['native_frame'])]=read(r)
  if not action['complete_action']:continue
  frames=[]
  for f in range(691,812,2):
   panel=Image.new('RGB',(1120,700),BG);d=ImageDraw.Draw(panel)
   for x,view in enumerate(views):
    mode='Standing' if action['id'].startswith('standing') else 'Moving';aim='forward shot' if action['id'].endswith('_0') else 'rear shot'
    panel.paste(lookup[(action['id'],view,f)],(x*560,40));d.text((x*560+8,8),f'{mode} {aim} — {LABELS[view]}',font=FONT,fill=(20,20,20))
   frames.append(panel)
  outputs.append(gif(O/(action['id']+'_carry.gif'),frames))
 for mode in ('standing','moving'):
  sheet=Image.new('RGB',(4*400,2*500),BG);d=ImageDraw.Draw(sheet)
  for aim in range(8):
   im=lookup[(f'{mode}_aim_{aim}','back_quarter',751)].copy();im.thumbnail((400,465),Image.Resampling.LANCZOS);x=(aim%4)*400;y=(aim//4)*500
   sheet.paste(im,(x+(400-im.width)//2,y+32));d.text((x+8,y+4),f'{mode.capitalize()} — direction {aim+1}',font=FONT,fill=(20,20,20))
  dest=O/(mode+'_eight_aims.jpg');sheet.save(dest,quality=95);outputs.append({'file':dest.name,'sha256':sha(dest)})
 details=Image.new('RGB',(3*700,860),BG);d=ImageDraw.Draw(details)
 for x,row in enumerate(manifest['details']):details.paste(read(row),(x*700,40));d.text((x*700+12,8),row['view'].replace('_',' ').capitalize(),font=FONT,fill=(20,20,20))
 dest=O/'fitting_details.jpg';details.save(dest,quality=96);outputs.append({'file':dest.name,'sha256':sha(dest)})
 (O/'layout_manifest.json').write_text(json.dumps({'schema':'r144-native-review-layout/1','render_manifest_sha256':sha(O/'render_manifest.json'),'background_rgb':BG,'native_model_pixels_unchanged':True,'original_shot_timing':True,'outputs':outputs,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8',newline='\n')
 print('R144 complete native shot GIFs, eight-direction sheets and carry fastening details')
if __name__=='__main__':main()
