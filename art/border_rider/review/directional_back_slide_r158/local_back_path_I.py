"""Whole-action back contact with a small continuous saddle-side slip."""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def capture(objects,read,geo,body_frame,torso_hull,ref,tack_ref,r0,side_ref,bottom_ref,port_local):
    states=[];xs=[];ys=[];previous=None
    theta0=math.degrees(math.atan2(port_local[0],-(port_local[1]+.20)))
    for j in range(239):
        phase=691+j*.5;read.frame(phase)
        rot,off,_=body_frame.fit(ref,geo.world(objects['BR_R89_Chest_Clasp'])[0])
        tr,to,_=body_frame.fit(tack_ref,geo.world(objects['BR_R89_Display_BR_Tack'])[0])
        delta=r0.T@rot;yaw=math.degrees(math.atan2(delta[1,0],delta[0,0]))
        if previous is not None:yaw=previous+(yaw-previous+180)%360-180
        previous=yaw;ease=math.sin(min(abs(math.radians(yaw)),math.pi)/2)**2
        bearing=tr@(side_ref+np.array([-.035,.12,0.])*ease)+to
        lower_z=(tr@bottom_ref+to)[2]
        theta=-175+50*math.tanh((theta0-20+.75*yaw+175)/50)
        points,tri=torso_hull.hull(objects,geo.world,rot,off)
        tree=BVHTree.FromPolygons(points,tri,all_triangles=True)
        angle=math.radians(theta);direction=np.array([math.sin(angle),-math.cos(angle),0.])
        center=np.array([0.,-.20,port_local[2]])
        point,normal,_,_=tree.ray_cast(Vector(center+direction*.85),Vector(-direction),1.1)
        assert point is not None
        point,normal=np.array(point),np.array(normal)
        if normal@direction<0:normal=-normal
        target=rot@(point+normal/np.linalg.norm(normal)*.035)+off
        dz=target[2]-bearing[2];assert dz>.25
        xs.append((target[0]-bearing[0])/dz);ys.append((target[1]-bearing[1])/dz)
        states.append((rot,off,bearing,lower_z,theta,yaw))
        if j%40==0:print('## R158 SLIDABLE BACK CONTACT',phase,theta,flush=True)
    weights=np.exp(-np.arange(-9,10,dtype=float)**2/18);weights/=weights.sum()
    smooth=lambda v:np.convolve(np.pad(v,(9,9),mode='wrap'),weights,mode='valid')
    return states,smooth(xs),smooth(ys),0.
