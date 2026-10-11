"""Bounded supported pole fitting through the complete existing bow action."""
import sys,json,math,time,os
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm
def tangent(n,angle):
    up=np.array([0.,0.,1.]);vertical=up-n*(up@n);vertical/=np.linalg.norm(vertical);side=np.cross(n,vertical);a=math.radians(angle)
    return vertical*math.cos(a)+side*math.sin(a)
def sample(item):
    p,_=geo.world(bpy.data.objects[item['object']]);tri=p[item['indices']];c=tri.mean(0);n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=np.linalg.norm(n)
    return c,n
def main():
    short=json.loads((O/'short_loop_audition.json').read_bytes());search=json.loads((O/'surface_search.json').read_bytes());choices=[]
    label=os.environ.get('R149_FIT_LABEL','a');requested=os.environ.get('R149_CONTACT')
    for item in short['clear_contacts']:
        if requested and ','.join(str(i) for i in item['indices'])!=requested:continue
        for v in item['valid']:choices.append((item['score']+v['tilt_world_deg']*.002,{**item,'offset_m':v['offset_m']}))
    if requested:assert choices,'Requested measured contact is absent'
    if not choices:
        for item in search['records']:
            if item['valid']:choices.append((item['score']+min(v['tilt_world_deg'] for v in item['valid'])*.002,{**item,'offset_m':.023}))
    assert choices,'No supported critical rear pose available'
    item=min(choices,key=lambda p:p[0])[1];(O/('selected_contact_'+label+'.json')).write_text(json.dumps(item,indent=2)+'\n',encoding='utf-8',newline='\n');raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());records=[]
    for ident in ('standing_aim_0','standing_aim_4'):
        if os.environ.get('R149_ACTION') and ident!=os.environ['R149_ACTION']:continue
        row=next(r for r in bank['actions'] if r['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));layers=[];previous=np.array([0.,0.,1.]);began=time.time()
        for f in range(691,812,5):
            read.frame(f);surface,n=sample(item);mount=surface+n*item['offset_m'];parts=[]
            for ob in bpy.context.scene.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                    p,t=geo.world(ob)
                    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            valid=[]
            fan=(-10,-5,0,5,10) if os.environ.get('R149_NORMAL_FAN')=='1' else (0,)
            for angle in range(-85,86,5):
                base=tangent(n,angle)
                for lean in fan:
                    d=math.radians(lean);axis=base*math.cos(d)+n*math.sin(d);bottom=mount-axis*1.6;pts=cm.lance_points(local,axis,bottom)
                    if pts[:,2].max()>3.27 or pts[:,2].min()<.14:continue
                    if probe.collision(pts,tris,parts):continue
                    valid.append({'angle':angle,'normal_lean_deg':lean,'axis':axis.tolist(),'bottom':bottom.tolist(),'top_z':float(pts[:,2].max())})
            layers.append({'frame':f,'surface':surface.tolist(),'normal':n.tolist(),'mount':mount.tolist(),'valid':valid})
            (O/(ident+'_fit_partial_'+label+'.json')).write_text(json.dumps({'id':ident,'contact':item,'layers':layers,'source':row['candidate'],'source_sha256':row['candidate_sha256']},indent=2)+'\n',encoding='utf-8',newline='\n')
            print('## R149 MOTION',ident,f,'valid',len(valid),'seconds',round(time.time()-began,1),flush=True)
            if not valid:break
        record={'id':ident,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'contact':item,'layers':layers,'coarse_pass':len(layers)==25 and all(r['valid'] for r in layers)};records.append(record)
        if record['coarse_pass']:
            # Minimum-change periodic path. Only a prop's tangent direction moves.
            cycles=[]
            for start in range(len(layers[0]['valid'])):
                costs=[];parents=[];start_angle=layers[0]['valid'][start]['angle'];start_lean=layers[0]['valid'][start].get('normal_lean_deg',0)
                for i,l in enumerate(layers):
                    axes=np.array([v['axis'] for v in l['valid']]);base=np.array([(1-v['axis'][2])*.15 for v in l['valid']])
                    if i==0:
                        first=np.full(len(axes),np.inf);first[start]=base[start];costs.append(first);parents.append(None);continue
                    before=np.array([v['axis'] for v in layers[i-1]['valid']]);delta=np.arccos(np.clip(axes@before.T,-1,1));penalty=delta**2*20+costs[-1][None,:];penalty[delta>math.radians(25)]=np.inf;p=np.argmin(penalty,axis=1);costs.append(base+penalty[np.arange(len(axes)),p]);parents.append(p)
                ends=[j for j,v in enumerate(layers[-1]['valid']) if v['angle']==start_angle and v.get('normal_lean_deg',0)==start_lean and np.isfinite(costs[-1][j])]
                for end in ends:
                    path=[];j=end
                    for i in reversed(range(25)):path.append(layers[i]['valid'][j]);j=int(parents[i][j]) if i else 0
                    cycles.append((float(costs[-1][end]),list(reversed(path))))
            if cycles:
                record['path']=min(cycles,key=lambda r:r[0])[1];record['loop_axis_gap_deg']=math.degrees(math.acos(np.clip(np.dot(record['path'][0]['axis'],record['path'][-1]['axis']),-1,1)))
            else:record['coarse_pass']=False;record['failure']='No bounded periodic supported path through all sampled phases'
        (O/('motion_fitting_'+label+'.json')).write_text(json.dumps({'schema':'r149-supported-motion-audition/1','records':records,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
