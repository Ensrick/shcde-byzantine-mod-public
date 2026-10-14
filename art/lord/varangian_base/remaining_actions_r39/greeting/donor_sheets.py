"""Compact sheets of all original donor samples; images only, no source mutation."""
from pathlib import Path
from PIL import Image

ROOT = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/donor_v1')
frames = sorted((ROOT/'labelled/Idle_Talking_Loop').glob('*.png'))
assert len(frames) == 37
out = ROOT/'all_phase_sheets'
out.mkdir(exist_ok=False)
cell = (256,290)
for index, path in enumerate(frames):
    if index % 12 == 0:
        canvas = Image.new('RGB', (cell[0]*4,cell[1]*3), (24,24,24))
    with Image.open(path) as source:
        image = source.convert('RGB')
        image.thumbnail(cell)
        canvas.paste(image, ((index%12)%4*cell[0], (index%12)//4*cell[1]))
    if index%12 == 11 or index == len(frames)-1:
        destination = out/f'sheet_{index//12+1}.jpg'
        canvas.save(destination, quality=94)
        print(destination)
