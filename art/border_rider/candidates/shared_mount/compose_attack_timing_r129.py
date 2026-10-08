"""Complete one-second previews, using every unchanged native rendered frame."""
import json, sys, subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import compose_shoulder_draw_r127 as media
from PIL import Image
R=media.R
O=R/'art/border_rider/review/attack_timing_r129'

def main():
    rec=json.loads((O/'timing_receipt.json').read_text())
    outputs={}
    for name,row in rec['actions'].items():
        assert media.sha(R/row['candidate'])==row['candidate_sha256']
        source=R/row['source_native_frames']
        assert media.sha(source)==row['source_native_frames_sha256']
        frames=json.loads(source.read_text())
        assert frames['samples']==row['sample_count']
        for p,digest in frames['frames'].items():assert media.sha(source.parent/p)==digest
        n=row['sample_count'];fps=row['fps']
        dest=O/f'{name}_one_second_r129.mp4'
        exe=media.imageio_ffmpeg.get_ffmpeg_exe()
        proc=subprocess.Popen([exe,'-hide_banner','-loglevel','error','-y',
            '-f','rawvideo','-pixel_format','rgb24','-video_size','1800x630',
            '-framerate',str(fps),'-i','pipe:0','-an','-c:v','libx264',
            '-preset','fast','-crf','19','-threads','2','-pix_fmt','yuv420p',
            '-movflags','+faststart',str(dest)],stdin=subprocess.PIPE,stderr=subprocess.PIPE,
            creationflags=0x08000000)
        for _ in range(6):
            for i in range(n):
                canvas=Image.new('RGB',(1800,630),media.BG)
                for k,view in enumerate(('side','quarter','game')):
                    p=source.parent/f'_work/frames/{view}/{i+1:03d}.png'
                    canvas.paste(media.panel(p,f'{name.title()} / {view} / 1.00s attack / {i/fps:.2f}s'),(600*k,0))
                proc.stdin.write(canvas.tobytes())
        proc.stdin.close();proc.stdin=None
        _,err=proc.communicate();assert proc.returncode==0,err.decode()
        check=subprocess.run([exe,'-hide_banner','-i',str(dest),'-f','null','-'],capture_output=True,
                             text=True,creationflags=0x08000000)
        assert check.returncode==0 and f'frame={n*6}' in check.stderr.replace(' ','')
        assert f'{fps} fps' in check.stderr and 'Duration: 00:00:06.00' in check.stderr
        outputs[name]=dict(video=dest.relative_to(R).as_posix(),sha256=media.sha(dest),
            frames_per_attack=n,video_fps=fps,loop_seconds=1.,repeats=6,
            decoded_frames=n*6,full_decode=True,all_native_frames_retained=True)
        print('## R129 complete one-second preview',name,flush=True)
    (O/'media_receipt.json').write_text(json.dumps(dict(actions=outputs,
        timing_receipt_sha256=media.sha(O/'timing_receipt.json'),composer_sha256=media.sha(__file__),
        geometry_changes=False,asset_repainting=False,author_review='pending',installed=False),indent=2)+'\n',newline='\n')

if __name__=='__main__':main()
