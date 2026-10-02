"""Package actual three-camera Cycles frames at the carrier's 1.8s cadence."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/melee_lance_r39'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
BG=(45,48,52,255)
def main():
    report=json.loads((OUT/'manifest.json').read_text())
    assert not report['probe'] and len(report['checks'])==18
    strips={}
    for view in ('game','side','front'):
        frames=[]
        for k in range(1,19):
            with Image.open(OUT/'frames'/view/f'{k:02d}.png') as im:
                im=im.convert('RGBA');assert im.size==(480,480)
                bbox=im.getchannel('A').getbbox();assert bbox and min(bbox)>0 and max(bbox)<480,(view,k,bbox)
                tile=Image.new('RGBA',(480,514),BG);tile.alpha_composite(im)
                ImageDraw.Draw(tile).text((10,484),f'Lance melee / {view} - 1.8 s',font=FONT,fill='white')
                frames.append(tile.convert('RGB'))
        path=OUT/f'border_rider_lance_{view}_r39.gif'
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False,disposal=2)
        with Image.open(path) as gif:
            total=0
            for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
            assert total==1800
        strips[view]=frames
        print(view,path.stat().st_size,'bytes')
    sheets=Image.new('RGB',(4*480,3*514),BG[:3])
    for row,view in enumerate(('game','side','front')):
        for col,k in enumerate((4,8,13,17)):sheets.paste(strips[view][k-1],(col*480,row*514))
    sheets.save(OUT/'lance_keyframes_r39.jpg',quality=94)
if __name__=='__main__':main()
