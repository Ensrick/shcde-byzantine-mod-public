"""Actual slowed-source and accelerated review playback; native timing retained."""
import argparse,hashlib,json,subprocess,os
from pathlib import Path
import imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont

ap=argparse.ArgumentParser();ap.add_argument('--frames',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
FR,OUT=Path(a.frames),Path(a.out);OUT.mkdir(parents=True,exist_ok=True)
r=json.loads((FR/'render_receipt.json').read_text());frames=r['frames'];factor=r['intended_playback_factor']
assert frames[-1]==r['active_end'] and factor in (3,9) and r['preview_tail_frames']==0
font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/arial.ttf'),13)
source_frames=r.get('source_frames',[85+(f-frames[0])/factor for f in frames])
assert len(source_frames)==len(frames) and all(b>a for a,b in zip(source_frames,source_frames[1:]))
images={v:[Image.open(FR/f'{v}_{i:03}.png').convert('RGB') for i in range(len(frames))] for v,_,_ in r['views']}
tiles=[]
for i,f in enumerate(frames):
    tile=Image.new('RGB',(576,400),'#222426');d=ImageDraw.Draw(tile)
    for j,v in enumerate(('quarter','side')):
        tile.paste(images[v][i].resize((288,384),Image.Resampling.LANCZOS),(j*288,0))
        d.text((j*288+6,384),f'{v} | {(source_frames[i]-source_frames[0])/30:.2f}s',font=font,fill='white')
    tiles.append(tile)
atlas=Image.new('RGB',(144*8,100*5))
for i,t in enumerate(tiles):atlas.paste(t.resize((144,100)),(i%8*144,i//8*100))
palette=atlas.quantize(colors=96,method=Image.Quantize.MEDIANCUT)
indexed=[t.quantize(palette=palette,dither=Image.Dither.NONE) for t in tiles]
last_end=frames[-1]+1
dur=[round((source_frames[i+1]-source_frames[0])/30*100)*10-round((f-source_frames[0])/30*100)*10 if i+1<len(frames) else 10 for i,f in enumerate(source_frames)]
assert min(dur)>=10
gif=OUT/'cut_settled_fast.gif'
indexed[0].save(gif,save_all=True,append_images=indexed[1:],loop=0,duration=dur,disposal=2,optimize=False)
with Image.open(gif) as g:
    assert g.n_frames==len(frames)
    for i,dt in enumerate(dur):g.seek(i);assert g.info['duration']==dt
assert gif.stat().st_size<5_000_000
decoded={}
for label,fps in [('fast',90),('source',30)]:
    video=OUT/f'cut_settled_{label}.mp4'
    p=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','576x400','-r',str(fps),'-i','-','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
    for i,t in enumerate(tiles):
        timeline=source_frames if label=='fast' else frames
        start_tick=round((timeline[i]-timeline[0])*fps/30)
        end_tick=round((timeline[i+1]-timeline[0])*fps/30) if i+1<len(frames) else start_tick+1
        copies=max(1,end_tick-start_tick)
        for _ in range(copies):p.stdin.write(t.tobytes())
    p.stdin.close();assert p.wait()==0
    stream=imageio_ffmpeg.read_frames(str(video),pix_fmt='rgb24');metadata=next(stream);count=sum(1 for _ in stream)
    expected=round((timeline[-1]-timeline[0])*fps/30)+1
    assert count==expected and metadata['fps']==fps
    decoded[label]={'decoded_frames':count,'fps':fps,'seconds_including_last_sample':count/fps}
for v in images:
    sheet=Image.new('RGB',(144*8,208*((len(frames)+7)//8)),'#222426');d=ImageDraw.Draw(sheet)
    for i,im in enumerate(images[v]):
        x,y=i%8*144,i//8*208;sheet.paste(im.resize((144,192),Image.Resampling.LANCZOS),(x,y));d.text((x+3,y+192),f'{v} f{frames[i]:g}',font=font,fill='white')
    sheet.save(OUT/f'sheet_{v}.jpg',quality=94)
join=Image.new('RGB',(288*4,400),'#222426');d=ImageDraw.Draw(join)
for j,(v,i,label) in enumerate([('quarter',0,'start'),('quarter',len(frames)-1,'actual end'),('side',0,'start'),('side',len(frames)-1,'actual end')]):
    join.paste(images[v][i].resize((288,384),Image.Resampling.LANCZOS),(j*288,0));d.text((j*288+6,384),f'{v} | {label} f{frames[i]}',font=font,fill='white')
join.save(OUT/'boundary_pair.jpg',quality=96)
files={p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in OUT.iterdir() if p.suffix in ('.jpg','.gif','.mp4')}
(OUT/'media_receipt.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'native_frames':frames,'source_frames':source_frames,'clock':r.get('clock'),'intended_playback_factor':factor,'fast_gif_durations_ms':dur,'video_decodes':decoded,'preview_tail_frames':0,'agent_review':'pending','author_review':'pending','method':'Actual Cycles renders. Fixed cameras, resampling, labels, fixed 96-color GIF palette only; fast video inverts native clock into original phase time; source video retains native intervals. Final sample retained once. No cloth filtering or forced return.','files':files},indent=2)+'\n')
print('Verified playback',decoded,'GIF bytes',gif.stat().st_size)
