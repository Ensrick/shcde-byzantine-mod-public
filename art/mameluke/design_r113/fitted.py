"""Separate fitted carrier; protected source poses/artwork remain unchanged."""
from adopt import *
import adopt as original
O=original.O/'fitted';O.mkdir(exist_ok=True)
def load(style,mode):
    x,data,br=original.load(style,mode);record=json.loads((H/('riding_fit.json' if mode=='riding' else 'bounded_fit.json')).read_text());assert record['selected']
    offset=np.array(record['selected']['offset_world_m']);x['carry_offset']=offset
    # Native rings share one displacement each: no ribbon cross-section warp.
    points=br['sling'];assert points.shape[1]%6==0
    centers=points.reshape(len(points),-1,6,3).mean(2);g=br['guide'];axis=g[:,1]-g[:,0];axis/=np.linalg.norm(axis,axis=1)[:,None];v=centers-g[:,None,0];distance=np.linalg.norm(v-np.sum(v*axis[:,None,:],axis=2)[:,:,None]*axis[:,None,:],axis=2)
    weights=np.clip(1-distance/.18,0,1);weights=weights*weights*(3-2*weights)
    x['sling_displacement']=np.repeat(weights,6,axis=1)[:,:,None]*offset[None,None,:]
    return x,data,br
def apply(x,data,br,i,weapon):
    check=original.apply(x,data,br,i,weapon);x['new_lance'].matrix_world.translation+=Vector(x['carry_offset'])
    x['support'][1].data.vertices.foreach_set('co',(br['cuffs'][i]+x['carry_offset']).astype(np.float32).ravel());x['support'][1].data.update()
    x['support'][0].data.vertices.foreach_set('co',(br['sling'][i]+x['sling_displacement'][i]).astype(np.float32).ravel());x['support'][0].data.update();bpy.context.view_layer.update();return check
