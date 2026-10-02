"""Review eight real Cycles shot facings with the native shooting table timing."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parents[2]/'review/shoot_directions_r36'
BG=(45,48,52,255)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
SMALL=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)

def tile(phase,facing,size=432):
    src=Image.open(OUT/'frames'/f'f{facing}'/f'{phase:02d}.png').convert('RGBA')
    assert src.size==(432,432)
    out=Image.new('RGBA',(size,size+30),BG)
    out.alpha_composite(src.resize((size,size),Image.Resampling.LANCZOS))
    ImageDraw.Draw(out).text((8,size+4),f'Facing {facing+1}',font=FONT if size==432 else SMALL,fill='white')
    return out.convert('RGB')

def main():
    report=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
    assert not report['probe'] and len(report['checks'])==32
    table=report['shot_table']
    assert len(table)==39 and report['entry_ms']==50
    for facing in range(8):
        frames=[tile(p,facing) for p in table]
        frames[0].save(OUT/f'shooting_facing{facing+1}_r36.gif',save_all=True,
            append_images=frames[1:],duration=50,loop=0,optimize=False,disposal=2)
        sheet=Image.new('RGB',(1536,1716),BG[:3])
        for k,phase in enumerate(range(1,33)):
            cell=tile(phase,facing,256)
            ImageDraw.Draw(cell).text((115,261),f'Phase {phase}',font=SMALL,fill='white')
            sheet.paste(cell,((k%6)*256,(k//6)*286))
        sheet.save(OUT/f'facing{facing+1}_all_phases.jpg',quality=95)
    grid=[]
    for phase in table:
        im=Image.new('RGB',(864,492),BG[:3])
        for f in range(8):im.paste(tile(phase,f,216),((f%4)*216,(f//4)*246))
        grid.append(im)
    grid[0].save(OUT/'shooting_eight_directions_r36.gif',save_all=True,
        append_images=grid[1:],duration=50,loop=0,optimize=False,disposal=2)
    for phase,label in ((9,'nocking'),(21,'full_draw'),(22,'release')):
        sheet=Image.new('RGB',(1728,924),BG[:3])
        for f in range(8):sheet.paste(tile(phase,f),((f%4)*432,(f//4)*462))
        sheet.save(OUT/f'{label}_eight_directions_r36.jpg',quality=95)
    for path in sorted(OUT.glob('*.gif')):
        with Image.open(path) as im:
            duration=sum((im.seek(k) or im.info['duration']) for k in range(im.n_frames))
        assert duration==1950,(path,duration)
        print(path.name,path.stat().st_size,'bytes',duration,'ms')

if __name__=='__main__':main()
