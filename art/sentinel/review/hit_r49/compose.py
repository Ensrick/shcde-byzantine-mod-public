"""Complete chest-hit previews with a labelled neutral interval between hits."""
import importlib.util,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;MEDIA=Path('D:/CodexArtReviews/sentinel_hit_r49');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('sheets',HERE.parent/'idle_r32/compose.py');s=importlib.util.module_from_spec(sp);sp.loader.exec_module(s)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 h=json.loads((HERE/'preservation.json').read_text())['candidate_sha256'];records={};durations=[20]*30+[400]
 for view in ('front','left','right','rear','quarter','game'):
  paths=sorted(OUT.glob('hit_'+view+'_*.png'));assert len(paths)==31;frames=[s.picture(p) for p in paths];dest=MEDIA/f'sentinel_hit_{view}_r49.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False);gif=Image.open(dest);decoded=[];times=[];total=0
  for i in range(gif.n_frames):gif.seek(i);decoded.append(gif.convert('RGB'));times.append(total/1000);total+=gif.info['duration']
  assert total==1000;sheet=OUT/f'decoded_hit_{view}_complete.jpg';s.sheet(decoded,[view+' '+str(round(t,2))+'s' for t in times],sheet,w=240,h=280,cols=6);records[view]={'path':dest.as_posix(),'sha256':sha(dest),'decoded_frames':gif.n_frames,'duration_ms':total,'sheet':sheet.as_posix(),'sheet_sha256':sha(sheet)}
 frames=[]
 for j in range(31):
  p=Image.new('RGB',(720,444),s.BG);d=ImageDraw.Draw(p)
  for col,view in enumerate(('quarter','right')):p.paste(s.picture(OUT/f'hit_{view}_{j+1:04}.png'),(col*360,24));d.text((col*360+8,5),'Hit reaction - '+view,font=s.FONT,fill='white')
  frames.append(p)
 dest=MEDIA/'sentinel_hit_r49.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False);records['display']={'path':dest.as_posix(),'sha256':sha(dest),'duration_ms':1000,'timing_note':'0.6s native motion plus0.4s neutral interval between repeated hits.'}
 (HERE/'media_audit.json').write_text(json.dumps({'candidate_sha256':h,'actions':{'hit':records},'coverage':'All31rendered phases included in six decoded production previews; duplicate settled poses may be GIF-coalesced without timing change.0.6s motion plus0.4s display pause.'},indent=2)+'\n',encoding='utf-8',newline='\r\n')
if __name__=='__main__':main()
