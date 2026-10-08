"""Compose native complete-action gaze review, no pixel painting or interpolation."""
import json,subprocess,sys
from pathlib import Path
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
import compose_shoulder_draw_r127 as media
O=R/'art/border_rider/review/head_target_r130'

def main():
    rec=json.loads((O/'native_frames.json').read_text());videos={}
    for name,row in rec['actions'].items():
        assert row['sample_count']==40 and row['fps']==40 and row['loop_seconds']==1.
        assert media.sha(R/row['candidate'])==row['candidate_sha256']
        for path,digest in row['frames'].items():assert media.sha(O/path)==digest
        dest=O/f'{name}_steady_gaze_r130.mp4';exe=media.imageio_ffmpeg.get_ffmpeg_exe()
        proc=subprocess.Popen([exe,'-hide_banner','-loglevel','error','-y',
            '-f','rawvideo','-pixel_format','rgb24','-video_size','1800x630',
            '-framerate','40','-i','pipe:0','-an','-c:v','libx264','-preset','fast',
            '-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],
            stdin=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        for _ in range(4):
            for i in range(40):
                canvas=Image.new('RGB',(1800,630),media.BG)
                for k,view in enumerate(('side','quarter','head')):
                    p=O/f'_work/frames/{name}/{view}/{i+1:03d}.png'
                    canvas.paste(media.panel(p,f'{name.title()} / {view} / 1.00s attack / {i/40:.2f}s'),(600*k,0))
                proc.stdin.write(canvas.tobytes())
        proc.stdin.close();proc.stdin=None
        _,err=proc.communicate();assert proc.returncode==0,err.decode()
        check=subprocess.run([exe,'-hide_banner','-i',str(dest),'-f','null','-'],capture_output=True,text=True,creationflags=0x08000000)
        assert check.returncode==0 and 'frame=160' in check.stderr.replace(' ','')
        assert '40 fps' in check.stderr and 'Duration: 00:00:04.00' in check.stderr
        videos[name]=dict(video=dest.relative_to(R).as_posix(),sha256=media.sha(dest),fps=40,
            attack_seconds=1.,repeats=4,decoded_frames=160,full_decode=True)
    sheets={}
    for view in ('side','quarter','head'):
        canvas=Image.new('RGB',(1800,990),media.BG)
        for k,name in enumerate(('medium','high','low')):
            for j,i in enumerate((0,8,16,24,32,39)):
                path=O/f'_work/frames/{name}/{view}/{i+1:03d}.png'
                canvas.paste(media.panel(path,f'{name.title()} / {i/40:.2f}s',300),(300*j,330*k))
        dest=O/f'{view}_whole_cycle_r130.jpg';canvas.save(dest,quality=94)
        sheets[dest.relative_to(R).as_posix()]=media.sha(dest)
    (O/'media_receipt.json').write_text(json.dumps(dict(actions=videos,sheets=sheets,
        native_frames_sha256=media.sha(O/'native_frames.json'),composer_sha256=media.sha(__file__),
        author_review='pending',installed=False),indent=2)+'\n',newline='\n')
    print('R130 complete native one-second gaze previews encoded and decoded')

if __name__=='__main__':main()
