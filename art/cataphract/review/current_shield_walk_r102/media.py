"""Small phone-viewable copies of complete native review GIFs; existing FFmpeg."""
from pathlib import Path
import json,hashlib,subprocess,re
H=Path(__file__).resolve().parent;W=H/'_work'
exe=Path('C:/Users/danjo/AppData/Local/Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe');assert exe.is_file()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((H/'finish_receipt.json').read_text(encoding='utf8'));rows=[]
for item in rec['media']:
 src=H/item['path'];assert sha(src)==item['sha256'];dest=src.with_suffix('.mp4');assert not dest.exists()
 args=[str(exe),'-hide_banner','-nostdin','-n','-i',str(src),'-threads','1','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
 p=subprocess.run(args,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=60);(W/(src.stem+'_encode.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode(errors='replace')
 p=subprocess.run([str(exe),'-hide_banner','-nostdin','-i',str(dest),'-threads','1','-vf','showinfo','-f','null','-'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=60);(W/(src.stem+'_decode.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0
 text=p.stderr.decode(errors='replace');frames=re.findall(r'\[Parsed_showinfo[^\n]*\bn:\s*(\d+).*?pts_time:([\d.]+)',text);assert len(frames)==32 and [int(i) for i,t in frames]==list(range(32));assert abs(float(frames[-1][1])-3.1)<1e-6
 assert 'Duration: 00:00:03.20' in text
 rows.append({'path':dest.name,'sha256':sha(dest),'size_bytes':dest.stat().st_size,'decoded_frames':32,'duration_seconds':3.2,'last_presentation_time_seconds':3.1,'source_gif_sha256':item['sha256']})
(H/'media_receipt.json').write_text(json.dumps({'ffmpeg':str(exe),'ffmpeg_sha256':sha(exe),'clips':rows,'scope':'Existing FFmpeg; single encoder/decoder thread; full native review timing retained. No rendering/material/motion changes.'},indent=2)+'\n',encoding='utf8');print('R102 complete MP4 copies decoded',rows)
