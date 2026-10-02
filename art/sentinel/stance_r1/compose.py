from pathlib import Path
import importlib.util
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('body_review_sheets',HERE.parent/'hoplite_body_candidate/compose.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.HERE=HERE;module.OUT=HERE/'out';module.main()
angles=['front','threequarter','side','back']
module.sheet('comparison.png','Sentinel carry: old folded arms and corrected stance',[[f'{kind}_{a}.png' for a in angles] for kind in ['before','after']],['Front','Three-quarter','Side','Back'])
module.sheet('preview.png','Sentinel: relaxed carry with the bow beside his hip',[[f'after_{a}.png' for a in ['front','threequarter','side','back']]],['Front','Three-quarter','Side','Back'])
from PIL import Image,ImageDraw
im=Image.open(module.OUT/'comparison.png');d=ImageDraw.Draw(im)
for i,label in enumerate(['Front','Three-quarter','Side','Back']):
    x,y=i*288,54+384+352
    d.rectangle((x,y,x+288,y+32),fill=module.BG);d.text((x+12,y),'Corrected / '+label,font=module.FONT,fill='white')
im.save(module.OUT/'comparison.png')
im=Image.new('RGB',(576,442),module.BG);d=ImageDraw.Draw(im);d.text((16,12),'Sentinel carry stance',font=module.TITLE,fill='white')
for i,kind in enumerate(['before','after']):
    im.paste(module.tile(module.OUT/f'{kind}_threequarter.png'),(i*288,54));d.text((i*288+12,406),'Before' if i==0 else 'Corrected carry',font=module.FONT,fill='white')
im.save(module.OUT/'before_after.png')
