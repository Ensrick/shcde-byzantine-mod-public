"""Native high/low complete loops and whole-cycle review sheets, without repaint."""
import sys,json
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import compose_shoulder_draw_r127 as media
from PIL import Image
R=media.R

def main():
    name=sys.argv[1];out=R/f'art/border_rider/review/height_{name}_r128';media.O=out
    rec=json.loads((out/'native_frames.json').read_text());n=rec['samples']
    assert n==90 and rec['fps']==30
    for path,digest in rec['frames'].items():assert media.sha(out/path)==digest,path
    root=out/'_work/frames';outputs={}
    def grid(i):
        p=Image.new('RGB',(1800,630),media.BG)
        for k,view in enumerate(('side','quarter','game')):
            p.paste(media.panel(root/view/f'{i+1:03d}.png',f'{name.title()} thrust / {view} / {i/30:.2f}s'),(k*600,0))
        return p
    file=f'{name}_complete_thrust_r128.mp4';outputs[file]=media.encode(file,grid,'1800x630',n)
    for view in ('side','quarter','game'):
        indices=list(range(0,n,5))+[n-1];p=Image.new('RGB',(1800,330*((len(indices)+5)//6)),media.BG)
        for k,i in enumerate(indices):
            p.paste(media.panel(root/view/f'{i+1:03d}.png',f'{name} / {view} / {i/30:.2f}s',300),((k%6)*300,(k//6)*330))
        file=f'{view}_whole_cycle.jpg';p.save(out/file,quality=94);outputs[file]=media.sha(out/file)
    rec=dict(media=outputs,native_frames_sha256=media.sha(out/'native_frames.json'),composer_sha256=media.sha(Path(__file__)),
        samples=90,native_fps=30,decoded_video_frames=270,full_decode=True,loop_seconds=3.,
        pose_interpolation=False,asset_repainting=False,author_review='pending',installed=False)
    (out/'media_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',newline='\n')
    print('R128 complete native review composed',name)

if __name__=='__main__':main()
