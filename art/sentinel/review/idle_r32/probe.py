import importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('idle_probe',HERE/'rejected_initial_recipe.py');x=importlib.util.module_from_spec(sp);sp.loader.exec_module(x)
# Reproduce the original three-way contact trial, before cyclic closure. If the
# final five-bone extraction replaced the input, restore original donor channels.
if not set(x.CHANGED).issubset(json.loads((HERE/'donor.json').read_text())['rotations'][0]):x.extract()
sen=x.setup();v=x.m.old.geom.v;selected=v.c.regions(sen);allowed=v.seam_permissions(sen);original=x.CHANGED[:];reports=[]
for name,changed in [('all',original),('torso_only',original[:5]),('torso_clavicles',original[:5]+['clavicle_l','clavicle_r'])]:
    x.CHANGED=changed;rows=x.fit_rows(sen)
    for j in (0,10,45,75,115,130,150):
        f=rows[j];x.m.old.show(sen,f);contact,_=v.check(sen,selected,allowed)
        grip=sen.H@f['bow'].translation
        props={n:sum(x.c.bs.crossings_away(o,[b],[grip],.12) for b in sen.body+sen.review_shield+[sen.quiver]) for n,o in [('bow',sen.bow),('string',sen.string)]}
        reports.append({'variant':name,'frame':j,'contact':contact,'props':props})
        print('## PROBE',name,j,contact,props,flush=True)
x.write('adaptation_probe.json',reports)
