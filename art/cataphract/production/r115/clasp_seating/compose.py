"""Use the exercised complete-action encoder for the clasp's actual native views."""
from pathlib import Path
H=Path(__file__).resolve().parent
source=H.parent/'shoulder_follow/compose.py';code=source.read_text(encoding='utf8')
changes=[("['front_arms','quarter','shoulder']","['close','quarter','whole']"),('shoulder_follow_{view}','clasp_seating_{view}'),("'_work/probe/front_{frame:03d}.png'","'_work/preview_A/before_front_{frame:03d}.png'"),("'_work/review/shoulder/{frame:03d}.png'","'_work/native_review_C/close/{frame:03d}.png'"),('shoulder_before_after.jpg','clasp_before_after.jpg'),('Shoulder: three','Clasp: three')]
for old,new in changes:
 assert code.count(old)==(2 if old=='shoulder_before_after.jpg' else 1),(old,code.count(old));code=code.replace(old,new)
exec(compile(code,str(source),'exec'),{'__file__':str(H/'compose.py'),'__name__':'__main__'})
