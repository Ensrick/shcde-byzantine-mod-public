"""Preserve no-pixel V2 refusal; bind actual16-sample still without assumptions."""
from pathlib import Path
import ast, json, hashlib
own=Path(__file__).resolve().parent
external=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/fold_walk_media')
intent=json.loads((external/'media_fold_walk_v1/review__right_side/intent.json').read_text())
assert intent['cycles_samples']==8 and intent['still_cycles_samples']==16
for name in ('media_common','render','bind_candidate','package_video','adopt_side','freeze_recovery'):
    old=own/(name+'_v2.py')
    text=old.read_text().replace('_v2','_v3').replace('FREEZE_V2','FREEZE_V3').replace('NATIVE_INPUTS_V2','NATIVE_INPUTS_V3')
    if name=='adopt_side':
        text=text.replace("original['still_cycles_samples']==8", "original['still_cycles_samples']==16")
        text=text.replace("240,c.STILL_SIZE,8)", "240,c.STILL_SIZE,16)")
    path=own/(name+'_v3.py');assert not path.exists();ast.parse(text)
    with path.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
record={'status':'V2 PRE-PIXEL ADOPTION REFUSAL PRESERVED',
        'cause':'Actual original still uses16samples; V2 adoption incorrectly assumed8. Guard refused before folders/images.',
        'native_writes':0,'new_pixels':0,'recipe_freeze_sha256':hashlib.sha256((own/'FREEZE_V2.json').read_bytes()).hexdigest(),
        'resolution':'V3 binds actual16sample still unchanged; actual60walk images remain8samples.'}
with (own/'V2_ADOPTION_REFUSAL.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
print('Fresh V3 prepared; V2 no-pixel refusal retained.',flush=True)
