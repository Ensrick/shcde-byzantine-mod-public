"""Native game-elevation loops and unretouched before/after still layout."""
import json
from pathlib import Path
from PIL import Image,ImageDraw
from compose_review import BG,FONT,sha,frame
O=Path(__file__).resolve().parent
def main():
 game=json.loads((O/'game_render_manifest.json').read_bytes());before=json.loads((O/'before_manifest.json').read_bytes());after=json.loads((O/'render_manifest.json').read_bytes());outputs=[]
 for row in game['actions']:
  lookup={r['frame']:frame(r) for r in row['frames']};native=[lookup[f] for f in range(691,811,2)]
  palette=Image.new('RGB',(7*140,9*190),BG)
  for i,im in enumerate(native):palette.paste(im.resize((140,190),Image.Resampling.LANCZOS),((i%7)*140,(i//7)*190))
  pal=palette.quantize(colors=256,method=Image.Quantize.MEDIANCUT);encoded=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in native]
  duration=[(60,70,70)[i%3] for i in range(60)];path=O/(row['id']+'_game_angle.gif');encoded[0].save(path,save_all=True,append_images=encoded[1:],duration=duration,loop=0,disposal=2,optimize=False)
  with Image.open(path) as saved:
   total=0;sheet=Image.new('RGB',(4*280,3*410),BG);d=ImageDraw.Draw(sheet)
   for i in range(saved.n_frames):saved.seek(i);total+=saved.info['duration']
   assert total==4000
   for j,index in enumerate((0,5,10,15,20,25,30,35,40,45,50,59)):
    saved.seek(index);im=saved.convert('RGB').resize((280,380),Image.Resampling.LANCZOS);x=j%4*280;y=j//4*410;sheet.paste(im,(x,y+30));d.text((x+8,y+2),f'{index*2/30:.2f}s',font=FONT,fill=(20,20,20))
   decoded=O/(row['id']+'_game_decoded.jpg');sheet.save(decoded,quality=94)
  outputs.append({'path':path.name,'sha256':sha(path),'size_bytes':path.stat().st_size,'decoded':decoded.name,'decoded_sha256':sha(decoded),'duration_s':4})
 for b in before['actions']:
  a=next(r for r in after['actions'] if r['id']==b['id']);views=list(after['views']);sheet=Image.new('RGB',(1680,1600),BG);d=ImageDraw.Draw(sheet)
  for i,v in enumerate(views):
   old=next(r for r in b['frames'] if r['view']==v);new=next(r for r in a['frames'] if r['view']==v and r['frame']==751)
   sheet.paste(frame(old),(i*560,40));sheet.paste(frame(new),(i*560,840));d.text((i*560+10,9),'Before: '+v.replace('_',' '),font=FONT,fill=(20,20,20));d.text((i*560+10,809),'Sling: '+v.replace('_',' '),font=FONT,fill=(20,20,20))
  path=O/(b['id']+'_before_after.jpg');sheet.save(path,quality=96);outputs.append({'path':path.name,'sha256':sha(path)})
 (O/'extra_layout_manifest.json').write_text(json.dumps({'schema':'r146-native-extra-layout/1','outputs':outputs,'grey_backing_only':True,'author_review':'pending'},indent=2)+'\n',encoding='utf-8')
 print(json.dumps(outputs,indent=2))
if __name__=='__main__':main()
