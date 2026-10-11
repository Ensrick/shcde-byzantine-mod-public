"""Constrained rigid shaft: horse-right bottom, close rear shoulder contact."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,inspect_fitting as read,geometry_reader as geo,body_frame,carry_motion

def main():
    ref=np.load(P/'_work/body_reference.npz')['points'];local=np.load(P/'_work/canonical_lance.npz');bank=json.loads((O/'anatomy.json').read_bytes());allrows=[];began=time.time()
    # Butt is raised 0.6m from ground and remains at the right hind flank.
    lower=np.array([-.40,.48,.60]);reference_upper=np.array([-.20,.13,1.98])
    options=[]
    for tilt in range(6,43,2):
        for az in range(-105,11,5):
            a=math.radians(tilt);b=math.radians(az);options.append({'tilt':tilt,'az':az,'axis':np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)])})
    for row in bank['records']:
        bpy.ops.wm.open_mainfile(filepath=str(R/row['source']));tref=np.load(O/('_work/'+row['id']+'_tack.npz'))['points'];layers=[]
        for f in range(691,812,5):
            rot,off,tr,to,mount,yaw=probe.measured(row,ref,tref,f);bottom=tr@lower+to;cloth=bpy.data.objects['BR_R89_Loop_Fitted_Cloth'];cp,ct=geo.world(cloth);cloth_tree=BVHTree.FromPolygons(cp,ct,all_triangles=True);parts=[]
            for ob in bpy.context.scene.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                    p,t=geo.world(ob)
                    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            w=float(probe.smooth((-yaw-5)/35));target=(1-w)*reference_upper+w*(rot@reference_upper+off);wanted=target-bottom;wanted/=np.linalg.norm(wanted);valid=[]
            for q in options:
                axis=q['axis'];p=carry_motion.lance_points(local['points'],axis,bottom)
                # Hold near the unchanged rest direction on leftward shooting turns.
                if yaw>5 and math.degrees(math.acos(np.clip(axis@((reference_upper-lower)/np.linalg.norm(reference_upper-lower)),-1,1)))>12:continue
                if probe.collisions(p,local['triangles'],parts):continue
                # Upper contact can slide on the rear shoulder garment; no long stand-off.
                seat=bottom+axis*((1.98-bottom[2])/axis[2]);near,n,index,distance=cloth_tree.find_nearest(Vector(seat))
                if near is None or distance>.085:continue
                lp=rot.T@(np.array(near)-off)
                if lp[1]<.00 or not 1.78<lp[2]<2.15:continue
                angle=math.degrees(math.acos(np.clip(axis@wanted,-1,1)))
                valid.append({'tilt':q['tilt'],'az':q['az'],'axis':axis.tolist(),'seat':seat.tolist(),'surface':list(near),'surface_distance':distance,'cost':angle*angle+100*distance})
            layers.append({'frame':f,'bottom':bottom.tolist(),'yaw':yaw,'right_turn_weight':w,'wanted':wanted.tolist(),'valid':valid});print('## R151 SEARCH',row['id'],f,'choices',len(valid),'seconds',round(time.time()-began,1),flush=True)
        record={**row,'lower_reference':lower.tolist(),'upper_reference':reference_upper.tolist(),'layers':layers};allrows.append(record);(O/'flank_search.json').write_text(json.dumps({'records':allrows},indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
