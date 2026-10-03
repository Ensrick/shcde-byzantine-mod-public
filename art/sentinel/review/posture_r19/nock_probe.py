"""Report search feasibility before choosing further loading targets."""
import importlib.util
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r19_validation',HERE/'validate.py')
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v);c=v.c
sen=c.setup();sel=c.regions(sen);perm=v.seam_permissions(sen);fs=c.frames(sen)
p=fs[3]['pose'];prm=__import__('json').loads((HERE/'frames.json').read_text())['grip'];rows=[]
for forward in (.25,.35,.43):
    target=p.head('upperarm_l')+sen.chest_front(p)*forward+c.bs.TARGET*.22+Vector((0,0,-.12))
    for sw in (-90,-45,0,45,90,135,180):
        for roll in (-60,0,60,90):
            pc,r=c.natural_arm(sen,p,'l',target,sw,roll);bow=pc.m['hand_l']@sen.bow_in_hand(prm['roll'])
            rp=bow@Vector((0,-sen.brace,c.bs.ARROW_PASS))
            row={'front':forward,'swivel':sw,'roll':roll,**r,'bow_up':bow.to_3x3().col[2].z,
                'right_shoulder_distance':(rp-p.head('upperarm_r')).length,'r_point':rp}
            if r['short_mm']<1 and r['socket_error_mm']<1 and row['bow_up']>.3 and row['right_shoulder_distance']<.6:
                sen.apply(pc);rr=v.check(sen,sel,perm,('l',))[0]['l'];row['left_contacts']=rr
            rows.append(row)
c.json_write('nock_feasibility.json',rows)
print('## plausible',c.shot.plain([r for r in rows if 'left_contacts' in r]),flush=True)
