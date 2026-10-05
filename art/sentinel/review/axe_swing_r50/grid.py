"""Audition bounded whole upper-arm path changes against the actual equipped meshes."""
import importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Vector,Quaternion
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r50_grid',HERE/'r50.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
sen=r.setup();rows=r.read('fitted.json')['basis']['swing'];sel=r.a.v.c.regions(sen);allowed=r.a.v.seam_permissions(sen);boot=r.a.boots(sen);r.root.OUT=r.OUT
results=[]
for degrees in (10,20,30,40):
    fitted=[];checks=[]
    for j in (0,8,12,44,48,64):
        p=r.pose(sen,rows[j]);p.rotate('upperarm_r',Quaternion(-sen.chest_front(p),math.radians(degrees)))
        c=r.contacts(sen,p,j,sel,allowed,boot);fitted.append({'j':j,'basis':p.basis()});checks.append(c)
        if j in (8,12,48):
            f=r.frame(sen,p,'swing',j)
            for view,angle in [('front',0),('right',90)]:r.root.render(sen,f,'grid_'+str(degrees)+'_'+view,angle)
    row={'right_upperarm_outward_deg':degrees,'rows':checks,'hits':sum(c['body_hits']+sum(c['axe'].values())+sum(c['quiver'].values()) for c in checks)};results.append(row);print('R50 GRID',degrees,row['hits'],[(c['phase'],c['body_hits'],c['axe'],c['quiver']) for c in checks],flush=True)
r.write('grid.json',{'rows':results,'scope':'Six full equipped poses per path hypothesis; no approval. Shield fitting separate.'})
