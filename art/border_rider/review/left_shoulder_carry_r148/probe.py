"""Read-only bounded left-shoulder geometry trial on actual captured sources."""
import sys,json,math,itertools,time
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146';W=O/'_work'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import carry_motion as cm

def unit(v):return v/np.linalg.norm(v)
def trajectory(poses,option):
    rotations=np.array([p['rotation'] for p in poses]);off=np.array([p['translation'] for p in poses])
    anchor=np.array(option['anchor']);support=np.einsum('nij,j->ni',rotations,anchor)+off
    yaw=np.unwrap([math.atan2(m[1,0],m[0,0]) for m in rotations])
    axes=[]
    for rot,y in zip(rotations,yaw):
        # Small shoulder-local lean at rest. The carry pitches across the back
        # progressively with the existing torso turn; no character pose edits.
        local=np.array([option['lean_x']+option['turn_lean']*math.sin(y),option['lean_y'],1.])
        axes.append(unit(rot@unit(local)))
    axes=np.array(axes);return support,axes,support-axes*option['below']

def main():
    cal=json.loads((P/'calibration.json').read_bytes());chest=json.loads((P/'body_frame.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];sources=[]
    for row in cal['sources']:
        data=np.load(P/'_work'/row['cache']);parts=[]
        for i in range(len(row['poses'])):
            parts.append({n:(data[n+'_points_'+str(i)].min(0),data[n+'_points_'+str(i)].max(0),BVHTree.FromPolygons(data[n+'_points_'+str(i)],data[n+'_triangles'],all_triangles=True)) for n in row['parts']})
        poses=next(r['poses'] for r in chest['sources'] if r['id']==row['id']);sources.append((row['id'],poses,parts))
    sources.sort(key=lambda x:0 if x[0] in ('standing_aim_0','standing_aim_4','moving_aim_4') else 1)
    results=[];start=time.time()
    # Small, explicit fitting audition. No long outward connector or shortened lance.
    for x,y,below,lx,ly,turn in itertools.product((.32,.37),(.055,.13),(.78,.95),(-.12,.08),(-.12,.10),(.18,.36)):
        option={'anchor':[x,y,2.11],'below':below,'lean_x':lx,'lean_y':ly,'turn_lean':turn}
        failure=None;checked=0
        for ident,poses,phases in sources:
            support,axes,bottom=trajectory(poses,option)
            for i,parts in enumerate(phases):
                pts=cm.lance_points(local,axes[i],bottom[i]);tree=BVHTree.FromPolygons(pts,tris,all_triangles=True)
                for n,(lo,hi,bvh) in parts.items():
                    if np.any(pts.max(0)<lo) or np.any(pts.min(0)>hi):continue
                    count=len(tree.overlap(bvh))
                    if count:failure={'id':ident,'frame':poses[i]['frame'],'part':n,'pairs':count};break
                checked+=1
                if failure:break
            if failure:break
        results.append({'option':option,'checked':checked,'failure':failure})
    valid=[r for r in results if r['failure'] is None]
    out={'schema':'r148-left-shoulder-coarse-probe/1','anatomy':{'horse_forward':[0,-1,0],'rider_left':[1,0,0],'rider_back':[0,1,0]},'note':'Triangle intersection audition; numeric clearance is not author approval. Full saved action and containment checks follow.','poses_per_action':25,'sources':16,'options':results,'valid':len(valid),'seconds':time.time()-start}
    (O/'coarse_probe.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n')
    if valid:
        chosen=min(valid,key=lambda r:(r['option']['anchor'][0]+r['option']['anchor'][1],-r['option']['below'],r['option']['turn_lean']))['option']
    else:
        chosen=sorted(results,key=lambda r:-r['checked'])[0]['option']
    (O/'chosen.json').write_text(json.dumps(chosen,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('## R148',len(results),'bounded options;',len(valid),'coarse clear; chosen',chosen,'seconds',round(time.time()-start,1),flush=True)
if __name__=='__main__':main()
