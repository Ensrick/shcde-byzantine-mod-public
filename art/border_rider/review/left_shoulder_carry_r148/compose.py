"""Label and lay out unchanged native RGBA renders; no painted equipment."""
import json,hashlib,os
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tile(row,size=(420,570)):
    path=O/row['file'];assert sha(path)==row['sha256'];im=Image.open(path).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS);out=Image.new('RGB',size,(139,139,139));out.paste(im,((size[0]-im.width)//2,(size[1]-im.height)//2),im);return out
def main():
    full=os.environ.get('R148_FULL')=='1';m=json.loads((O/('render_manifest.json' if full else 'proof_manifest.json')).read_bytes());records=[]
    for ident in ('standing_aim_0','moving_aim_4'):
        rows=[r for r in m['frames'] if r['action']==ident];views=list(dict.fromkeys(r['view'] for r in rows));frames=sorted({r['frame'] for r in rows});proof_frames=[691,751]
        sheet=Image.new('RGB',(420*len(views),600*len(proof_frames)),(139,139,139));d=ImageDraw.Draw(sheet)
        for i,f in enumerate(proof_frames):
            for j,view in enumerate(views):
                row=next(r for r in rows if r['frame']==f and r['view']==view);sheet.paste(tile(row),(j*420,i*600+30));d.text((j*420+12,i*600+8),view+' | '+str(f),fill=(20,20,20))
        dest=O/(ident+('_review.jpg' if full else '_proof_a.jpg'));sheet.save(dest,quality=93);records.append({'file':dest.name,'sha256':sha(dest)})
        if full:
            timing=[60,70,70]*20;clips=[]
            for f in frames[:-1]:
                canvas=Image.new('RGB',(420*len(views),600),(139,139,139));draw=ImageDraw.Draw(canvas)
                for j,view in enumerate(views):
                    row=next(r for r in rows if r['frame']==f and r['view']==view);canvas.paste(tile(row),(j*420,30));draw.text((j*420+12,8),view+' | '+str(round((f-691)/30,2))+'s',fill=(20,20,20))
                clips.append(canvas)
            dest=O/(ident+'_left_shoulder.gif');clips[0].save(dest,save_all=True,append_images=clips[1:],duration=timing,loop=0,optimize=False,disposal=2);assert dest.stat().st_size<5*1024*1024;records.append({'file':dest.name,'sha256':sha(dest),'frames':60,'duration_ms':4000})
            # Decode actual shipped GIF, not its source PNGs, to inspect recovery.
            gif=Image.open(dest);grid=Image.new('RGB',(420*len(views),600*8),(139,139,139))
            for j,k in enumerate((0,10,20,30,32,34,40,50)):
                gif.seek(k);grid.paste(gif.convert('RGB'),(0,600*j))
            decoded=O/(ident+'_decoded.jpg');grid.save(decoded,quality=93);records.append({'file':decoded.name,'sha256':sha(decoded)})
    (O/('layout_manifest.json' if full else 'proof_layout_a.json')).write_text(json.dumps({'schema':'r148-native-layout/1','files':records},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
