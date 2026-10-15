"""Extract original rendered motion without the separate four-second cloth hold."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SOURCE = Path('D:/CodexArtReviews/icon_bearer_thrust_r94')
SCENE_SHA = '8cfbf0e32351778d72e4ae1a85a76e1b3f7ec502fbba7d2f924d071d66bda560'

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    media=json.loads((SOURCE/'media_receipt.json').read_text())
    assert media['candidate_sha256']==SCENE_SHA
    assert sha(SOURCE/'icon_bearer_thrust_r94_LOCAL.blend')==SCENE_SHA
    assert sha(SOURCE/'thrust_review.gif')==media['files']['walk_review.gif']['sha256']
    a.out.mkdir(parents=True,exist_ok=False)
    # The old media receipt calls these files walk_*; bind the actual source hash above.
    frame_indices=[i for i,f in enumerate(media['frames']) if 85<=f<=157]
    assert frame_indices==list(range(37))
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    frames=[]
    for i in frame_indices:
        images=[Image.open(SOURCE/'frames'/f'{v}_{i:03d}.png').convert('RGB') for v in ('quarter','side','game')]
        w,h=images[0].size
        assert all(im.size==(w,h) for im in images)
        canvas=Image.new('RGB',(w*3,h+54),(35,35,35))
        draw=ImageDraw.Draw(canvas)
        draw.text((8,5),f'Original Icon Bearer R94 thrust | frame {media["frames"][i]} | no cloth-settle hold',font=font,fill='white')
        for col,(v,im) in enumerate(zip(('quarter','side','game'),images)):
            canvas.paste(im,(col*w,54))
            draw.text((col*w+8,29),v,font=font,fill='white')
        canvas.save(a.out/f'frame_{i:03d}.png')
        frames.append(canvas)
    palette=Image.new('RGB',(frames[0].width,frames[0].height*5))
    for row,i in enumerate((0,8,16,26,36)):
        palette.paste(frames[i],(0,row*frames[0].height))
    palette=palette.quantize(colors=256)
    encoded=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
    path=a.out/'icon_original_thrust.gif'
    durations=media['durations_ms'][:37]
    encoded[0].save(path,save_all=True,append_images=encoded[1:],duration=durations,loop=0,disposal=2,optimize=False)
    with Image.open(path) as im:
        assert im.n_frames==37
        times=[]
        for i in range(im.n_frames):
            im.seek(i)
            times.append(im.info['duration'])
        assert times==durations
    sheets=[]
    for col,v in enumerate(('quarter','side','game')):
        sheet=Image.new('RGB',(w*7,(h+22)*6),(35,35,35))
        draw=ImageDraw.Draw(sheet)
        for i,im in enumerate(frames):
            x,y=i%7*w,i//7*(h+22)
            sheet.paste(im.crop((col*w,54,(col+1)*w,54+h)),(x,y+22))
            draw.text((x+6,y+2),str(media['frames'][i]),font=font,fill='white')
        target=a.out/f'source_{v}.png'
        sheet.save(target)
        sheets.append(dict(path=str(target),sha256=sha(target)))
    (a.out/'receipt.json').write_text(json.dumps(dict(source_scene_sha256=SCENE_SHA,
        source_media_sha256=sha(SOURCE/'thrust_review.gif'),source_frames=media['frames'][:37],
        gif=str(path),gif_sha256=sha(path),duration_ms=sum(durations),sheets=sheets,
        scope='Original saved Cycles frames, same chronological poses/timing, long separate cloth hold omitted; no motion edits or transfer.'),indent=2)+'\n')
    print('ORIGINAL ICON PREVIEW',path,sum(durations),path.stat().st_size)

if __name__=='__main__':
    main()
