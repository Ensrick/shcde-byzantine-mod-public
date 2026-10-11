"""Close surface mount, reduced upper projection, actual equipped audition."""
import sys,json,math,time,itertools
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo,carry_motion as cm,body_frame
IDS=('standing_aim_0','standing_aim_4','moving_aim_4')

def surface_definition(sc):
    target=np.array([.23,-.08,2.025]);choices=[];diagnostics=[]
    for ob in sc.objects:
        if ob.type!='MESH' or ob.hide_render or not ob.visible_camera:continue
        if not ('Cloth' in ob.name or 'Mantle' in ob.name or 'Warrior_Part_Upper' in ob.name):continue
        p,t=geo.world(ob);diagnostics.append({'object':ob.name,'points':len(p),'lo':p.min(0).tolist(),'hi':p.max(0).tolist()})
        for ids in t:
            tri=p[ids];c=tri.mean(0);n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);l=np.linalg.norm(n)
            if l<1e-9:continue
            n/=l
            if .12<c[0]<.33 and 1.94<c[2]<2.13 and n[1]>.65 and abs(n[2])<.50:
                # Prefer outward garment at similar location; tangent shaft can
                # rest against the back instead of a long chest-offset tab.
                score=np.linalg.norm(c-target)+abs(n[2])*.09
                choices.append((score,ob.name,[int(i) for i in ids],c,n))
    assert choices,'Actual visible back/shoulder surface absent'
    score,name,ids,c,n=min(choices,key=lambda a:a[0])
    return {'object':name,'indices':ids,'reference_point':c.tolist(),'reference_normal':n.tolist(),'offset_m':.023,'selected_face_count':len(choices),'visible_meshes':diagnostics}

def sample_surface(definition):
    p,_=geo.world(bpy.data.objects[definition['object']]);tri=p[definition['indices']];c=tri.mean(0);n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=np.linalg.norm(n)
    return c+n*definition['offset_m'],c,n

def collision(points,tris,parts):
    lo=points.min(0);hi=points.max(0);tree=BVHTree.FromPolygons(points,tris,all_triangles=True)
    for name,qlo,qhi,qtree in parts:
        if np.any(hi<qlo) or np.any(lo>qhi):continue
        pairs=tree.overlap(qtree)
        if pairs:return name,len(pairs)
    return None

def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];records=[];began=time.time();definition=None
    angles=[]
    for tilt in (0,10,15,20,25,30,35,40,45,50):
        for azimuth in range(-180,180,15):
            a=math.radians(tilt);b=math.radians(azimuth);axis=np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)])
            if tilt==0 and azimuth!=-180:continue
            angles.append((tilt,azimuth,axis))
    for ident in IDS:
        row=next(r for r in bank['actions'] if r['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691)
        if definition is None:definition=surface_definition(sc);(O/'surface.json').write_text(json.dumps(definition,indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 SURFACE',definition['object'],definition['reference_point'],definition['reference_normal'],flush=True)
        for f in ((691,751) if ident=='standing_aim_0' else (691,735,751,766)):
            read.frame(f);mount,surface,normal=sample_surface(definition);clasp,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,clasp);parts=[]
            for ob in sc.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                    p,t=geo.world(ob)
                    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            options=[];failures={}
            for below,(tilt,az,local_axis) in itertools.product((1.45,1.60,1.75),angles):
                axis=rot@local_axis;bottom=mount-axis*below;pts=cm.lance_points(local,axis,bottom)
                if pts[:,2].max()>3.27 or pts[:,2].min()<.14:continue
                bad=collision(pts,tris,parts)
                if bad:failures[bad[0]]=failures.get(bad[0],0)+1;continue
                options.append({'below':below,'tilt':tilt,'azimuth':az,'local_axis':local_axis.tolist(),'world_axis':axis.tolist(),'bottom':bottom.tolist(),'top_z':float(pts[:,2].max()),'bottom_z':float(pts[:,2].min()),'tangency':float(axis@normal)})
            record={'id':ident,'frame':f,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'mount':mount.tolist(),'surface':surface.tolist(),'normal':normal.tolist(),'rotation':rot.tolist(),'translation':off.tolist(),'valid':options,'failures':failures};records.append(record);(O/'surface_audition.json').write_text(json.dumps({'surface':definition,'records':records,'seconds':time.time()-began},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 PROBE',ident,f,'clear',len(options),'failures',failures,flush=True)
if __name__=='__main__':main()
