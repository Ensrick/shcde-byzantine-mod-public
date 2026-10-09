"""Review complete native-slot playback using C# production-selector plans.
Never changes exported pixels/models. RGB tint is illustrative, not shader QA.
"""
import json,hashlib
from PIL import Image,ImageDraw
from review_pixels import frame,work,O

def main():
 plan=json.loads((O/'evidence/playback-plan.json').read_bytes());out=O/'evidence/playback';out.mkdir(exist_ok=True);receipts=[]
 previous={}
 if (out/'manifest.json').exists():previous={a['action']:a for a in json.loads((out/'manifest.json').read_bytes())['actions']}
 for bank in plan['banks']:
  name=bank['name']
  if not (work/name/'frames.json').exists():continue
  frame_sha=hashlib.sha256(json.dumps(bank['frames'],sort_keys=True).encode()).hexdigest();gif=out/(name+'.gif');old=previous.get(name)
  if old and old.get('frames_sha256')==frame_sha and gif.exists() and hashlib.sha256(gif.read_bytes()).hexdigest()==old['sha256']:
   with Image.open(gif) as movie:
    cached=[];delays=[]
    for i in range(movie.n_frames):movie.seek(i);cached.append(movie.convert('RGB').copy());delays.append(movie.info['duration'])
   expected=round(len(bank['frames'])*bank['milliseconds']/10)*10
   if sum(delays)!=expected:
    # GIF has10ms time units; preserve the total measured native duration.
    # Previously fixed25ms intervals were truncated to20ms by Pillow.
    scale=expected/sum(delays);elapsed=0;retimed=[]
    for dt in delays:
     end=elapsed+dt*scale;retimed.append(max(10,(round(end/10)-round(elapsed/10))*10));elapsed=end
    cached[0].save(gif,save_all=True,append_images=cached[1:],duration=retimed,loop=0,optimize=False,disposal=2)
   receipts.append(dict(action=name,frames=len(bank['frames']),native_milliseconds=bank['milliseconds'],frames_sha256=frame_sha,gif=gif.relative_to(O).as_posix(),sha256=hashlib.sha256(gif.read_bytes()).hexdigest()));continue
  images=[]
  for views in bank['frames']:
   canvas=Image.new('RGB',(4*384,2*404),(51,53,56));draw=ImageDraw.Draw(canvas)
   for v in views:
    im=frame(v['action'],v['upper'],v['facing'],v['lower']);im=im.crop((0,0,384,384))
    # Fixed ground pivot: no pose-specific resize/recenter. World origin is
    # at source pixel192,256; each tile uses this same placement.
    canvas.paste(im,((v['facing']%4)*384,(v['facing']//4)*404+20),im)
    draw.text(((v['facing']%4)*384+6,(v['facing']//4)*404+3),f"{name} f{v['facing']} u{v['upper']} l{v['lower']}",fill='white')
   images.append(canvas)
  delays=[max(10,(round((i+1)*bank['milliseconds']/10)-round(i*bank['milliseconds']/10))*10) for i in range(len(images))]
  images[0].save(gif,save_all=True,append_images=images[1:],duration=delays,loop=0,optimize=False,disposal=2)
  # Temporal sheet retains8facings for six landmarks of the complete loop.
  sheet=Image.new('RGB',(384*3,404*6))
  for row,i in enumerate([0,len(images)//5,2*len(images)//5,3*len(images)//5,4*len(images)//5,len(images)-1]):
   for col,f in enumerate([1,3,7]):sheet.paste(images[i].crop((f%4*384,f//4*404,f%4*384+384,f//4*404+404)),(col*384,row*404))
  jpg=out/(name+'-landmarks.jpg');sheet.save(jpg,quality=94)
  receipts.append(dict(action=name,frames=len(images),native_milliseconds=bank['milliseconds'],frames_sha256=frame_sha,gif=gif.relative_to(O).as_posix(),sha256=hashlib.sha256(gif.read_bytes()).hexdigest()))
 (out/'manifest.json').write_text(json.dumps(dict(schema=1,boundary=plan['boundary'],plan_sha256=hashlib.sha256((O/'evidence/playback-plan.json').read_bytes()).hexdigest(),actions=receipts,author_acceptance=False),indent=2)+'\n')
 if len(receipts)==24:
  canvas=Image.new('RGB',(4*384,4*404),(51,53,56));draw=ImageDraw.Draw(canvas)
  for moving in (False,True):
   for aim in range(8):
    name=('moving_aim_' if moving else 'standing_aim_')+str(aim);bank=next(b for b in plan['banks'] if b['name']==name);v=bank['frames'][20][3]
    im=frame(name,v['upper'],3,v['lower']);row=(2 if moving else 0)+aim//4;x=(aim%4)*384;y=row*404
    canvas.paste(im,(x,y+20),im);draw.text((x+8,y+4),f'{name}: native aim21, horse-facing3',fill='white')
  canvas.save(O/'evidence/all-aims-seated-proof.png')
 print('WROTE',len(receipts),'production-selector paired animation proofs; game QA pending')
if __name__=='__main__':main()
