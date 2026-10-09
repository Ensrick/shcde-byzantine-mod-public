"""Native frame composition; common motion, two shapes and appearance gallery."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from PIL import Image,ImageDraw
import subprocess,imageio_ffmpeg

frames=[]
for i,f in enumerate(range(1,194,2)):
    im=Image.new('RGB',(960,510),(40,42,44));d=ImageDraw.Draw(im)
    for j,shape in enumerate(['round','teardrop']):
        path=W/shape/'game'/f'p{f:03d}.png';assert path.is_file(),path
        im.paste(Image.open(path).convert('RGB'),(j*480,30))
        d.text((j*480+14,9),f'{shape} / SAME shared drop / {(f-1)/40:.2f}s',fill='white')
    frames.append(im)
sample=Image.new('RGB',(960,1530))
for i,f in enumerate([0,32,64]):sample.paste(frames[f],(0,i*510))
palette=sample.quantize(colors=128)
encoded=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
gif=H/'cataphract_shared_shield_drop_r72.gif'
encoded[0].save(gif,save_all=True,append_images=encoded[1:],duration=50,loop=0,optimize=False)
mp4=H/'cataphract_shared_shield_drop_r72.mp4'
encoder=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error',
    '-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24','-s','960x510','-r','20',
    '-i','pipe:0','-an','-vcodec','libx264','-threads','2','-crf','22','-pix_fmt',
    'yuv420p','-movflags','+faststart',str(mp4)],stdin=subprocess.PIPE)
for frame in frames:encoder.stdin.write(frame.tobytes())
encoder.stdin.close();assert encoder.wait()==0
audit=W/'decoded_audit';audit.mkdir(exist_ok=True)
with Image.open(gif) as src:
    assert src.n_frames==97
    for start in range(0,97,16):
        sheet=Image.new('RGB',(1920,1020),(40,42,44));d=ImageDraw.Draw(sheet)
        for i in range(start,min(start+16,97)):
            src.seek(i);x=(i-start)%4*480;y=(i-start)//4*255
            sheet.paste(src.convert('RGB').resize((480,255)),(x,y))
        sheet.save(audit/f'comparison_{start//16:02d}.jpg',quality=94)

rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
catalog=Image.new('RGB',(1600,1720),(40,42,44));draw=ImageDraw.Draw(catalog)
labels={'chevrons_white':'White chevrons','chevrons_gold':'Gold chevrons',
        'diagonal_white':'White diagonal stripes','diagonal_gold':'Gold diagonal stripes',
        'chi_rho_gold':'Gold Chi Rho','cross_bs_gold':'Gold B cross',
        'four_discs_gold':'Gold four-disc cross','crescent_star':'Crescent and star',
        'flower_border':'Flower and border','chi_rho':'Chi Rho',
        'tetragrammatic_cross':'B cross','four_discs_cross':'Four-disc cross',
        'scalloped_star':'Scalloped star','diamond_ring':'Diamond and ring'}
for i,item in enumerate(rec['variants']):
    x=i%4*400;y=i//4*430
    catalog.paste(Image.open(W/'catalog'/f'{i:02d}.png').convert('RGB').resize((400,400)),(x,y+25))
    family='Round' if item['shape']=='sentinel_small_round' else 'Teardrop'
    draw.text((x+10,y+8),family+': '+labels[item['key'].split('/')[1]],fill='white')
catalog.save(H/'cataphract_shields_on_shared_drop_r72.jpg',quality=94)
contacts=Image.new('RGB',(1920,3570),(40,42,44));draw=ImageDraw.Draw(contacts)
for row,f in enumerate([1,17,21,33,49,73,193]):
    for col,(shape,view) in enumerate([('round','right'),('round','opposite'),('teardrop','right'),('teardrop','opposite')]):
        path=W/shape/view/f'p{f:03d}.png';assert path.is_file()
        contacts.paste(Image.open(path).convert('RGB'),(col*480,row*510+30))
        draw.text((col*480+10,row*510+8),f'{shape}/{view}/{f}',fill='white')
contacts.save(H/'shared_drop_contact_angles_r72.jpg',quality=94)
media={'scene_sha256':rec['scene_sha256'],'animation':{'path':gif.name,'sha256':sha(gif),'frames':97,'duration_ms':4850,'size':[960,510]},'gallery':{'path':'cataphract_shields_on_shared_drop_r72.jpg','sha256':sha(H/'cataphract_shields_on_shared_drop_r72.jpg'),'appearances':16},'contact_sheet':{'path':'shared_drop_contact_angles_r72.jpg','sha256':sha(H/'shared_drop_contact_angles_r72.jpg'),'phases':7,'views_per_shape':2},'status':'Native media produced; full decoded self-review and author verdict still required'}
media['video']={'path':mp4.name,'sha256':sha(mp4),'frames':97,'fps':20,'duration_ms':4850,'size':[960,510],'bytes':mp4.stat().st_size}
(H/'media_receipt.json').write_text(json.dumps(media,indent=2)+'\n',encoding='utf-8')
print(json.dumps(media,indent=2))
