"""Native Cycles premultiplied fields -> bounded CLY1 raw-DEFLATE packet.

Only model-authored alpha/team and actual camera-depth data are accepted. This
does not invent masks from rendered colours or repair absent depth by guessing.
"""
import struct,zlib
import numpy as np
def encode(rgba,depth,team,origin=(0,0)):
    rgba=np.asarray(rgba,dtype=np.float32);depth=np.asarray(depth,dtype=np.float32);team=np.asarray(team,dtype=np.float32)
    assert rgba.ndim==3 and rgba.shape[2]==4 and depth.shape==team.shape==rgba.shape[:2]
    assert np.isfinite(rgba).all() and np.isfinite(team).all() and (rgba>=0).all() and rgba[:,:,:3].max()<=64
    assert rgba[:,:,3].max()<=1.001 and team.min()>=0 and np.max(team-rgba[:,:,3])<=.002
    active=rgba[:,:,3]>0
    yy,xx=np.nonzero(active);assert len(xx),'Empty source component'
    x,y,right,bottom=int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)
    a=rgba[y:bottom,x:right];d=depth[y:bottom,x:right];t=team[y:bottom,x:right];covered=a[:,:,3]>0
    assert np.isfinite(d[covered]).all() and d[covered].min()>0 and d[covered].max()<65.534,'Actual finite camera depth required on every covered native pixel'
    h,w=a.shape[:2];x+=origin[0];y+=origin[1]
    assert w<=2048 and h<=2048 and w*h<=1048576 and 0<=x and 0<=y and x+w<=4096 and y+h<=4096
    dtype=np.dtype([('fields','<f2',(5,)),('depth','<u2')]);pixels=np.zeros((h,w),dtype=dtype)
    pixels['fields'][:,:,:4]=a;pixels['fields'][:,:,4]=np.minimum(t,a[:,:,3]);pixels['depth']=65535
    pixels['depth'][covered]=np.rint(d[covered]*1000).clip(0,65534).astype(np.uint16)
    compressor=zlib.compressobj(6,zlib.DEFLATED,-15)
    raw=pixels.tobytes();data=struct.pack('<4s6H',b'CLY1',w,h,x,y,2,0)+compressor.compress(raw)+compressor.flush()
    return data,{'x':x,'y':y,'width':w,'height':h,'bytes':len(data),'source':'Native scene-linear premultiplied RGB/alpha, authored3D team coverage, camera depth mm','scale':2}
