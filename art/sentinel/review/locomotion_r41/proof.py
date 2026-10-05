"""Matched before/after complaint proof, including uncovered right arm."""
import importlib.util,math
from pathlib import Path
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r41_proof',HERE/'r41.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
sen=r.a.setup(True);root=r.a.m.prior.prior.source;root.OUT=r.OUT
first=r.n.native(sen,'walk',0);front=sen.H.to_3x3()@sen.chest_front(first['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
for kind,j in [('walk',0),('run',32)]:
    if kind=='run':
        for obj in sen.review_shield:obj.hide_render=True
    for version in ('before','after'):
        action=r.a.ACTIONS[kind]
        if version=='before':r.a.ACTIONS[kind]='Sentinel_'+kind.title()+'_R40'
        f=r.n.native(sen,kind,j/64);r.a.ACTIONS[kind]=action
        for label,angle in [('front',zero),('right',zero-90),('quarter',45)]:root.render(sen,f,'complaint_'+kind+'_'+version+'_'+label,angle)
