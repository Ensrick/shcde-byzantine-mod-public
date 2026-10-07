"""Reuse matched seven-option display; add a before/after finish comparison."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=(HERE.parent/'shields_team_r62/compose.py').read_text(encoding='utf-8')
source=source.replace('sentinel_shields_team_r62/out','sentinel_shields_finish_r63/out')
source=source.replace('seven approved shield variants','seven current shield variants')
exec(compile(source,str(__file__),'exec'))

old=Path('D:/CodexArtReviews/sentinel_shields_team_r62/out')
canvas=Image.new('RGB',(8*210,2*255+60),(37,40,46));draw=ImageDraw.Draw(canvas)
draw.text((15,10),'White flower / diamonds and paler gold crosses — before / after',font=title,fill='white')
for row,color in enumerate(('red','blue')):
    for col,(number,label) in enumerate(((2,'Flower'),(7,'Diamonds'),(4,'Four Bs'),(5,'Four discs'))):
        for version,folder in enumerate((old,OUT)):
            x=(col*2+version)*210
            src=Image.open(folder/f'{number}_{color}_close.png').convert('RGBA')
            src.thumbnail((204,210),Image.Resampling.LANCZOS)
            canvas.paste(src,(x+3,80+row*255),src)
            draw.text((x+8,52+row*255),f'{label}: '+('before' if version==0 else 'after'),font=font,fill='white')
canvas.save(DEST/'finish_before_after.jpg')
checks=json.loads((HERE/'checks.json').read_text());checks['media']['finish_before_after.jpg']=hashlib.sha256((DEST/'finish_before_after.jpg').read_bytes()).hexdigest()
(HERE/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
