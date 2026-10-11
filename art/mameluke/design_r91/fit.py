"""R89 upper-outfit fitting, measured in the unchanged rider's frame-1 pose.

Six original layered pauldron islands translate rigidly to the previous shoulder
crown height. Upper coat and sleeve fabric taper toward unchanged waist/cuffs.
Inverse actual linear skin transforms carry world-space deltas into bind space.
This is garment fitting, not an animation, rig or anatomical-quality certificate.
"""
import numpy as np
TORSO='Mameluke_R88_Cataphract_R83_Full_Original_Torso'

def smooth(x):
    x=float(np.clip(x,0,1));return x*x*(3-2*x)

def apply(bpy,probe):
    o=bpy.data.objects[TORSO];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
    assert len(me.vertices)==len(o.data.vertices)==5994
    world=np.array([o.matrix_world@v.co for v in me.vertices]);e.to_mesh_clear()
    original=np.array([v.co[:] for v in o.data.vertices],np.float32)
    caps={side:sorted(i for c in probe['components'][start:start+3] for i in c['ids']) for side,start in [('l',137),('r',140)]}
    for side,ids in caps.items():
        assert len(ids)==280
        assert all(len(o.data.vertices[i].groups)==1 and o.vertex_groups[o.data.vertices[i].groups[0].group].name=='upperarm_'+side and abs(o.data.vertices[i].groups[0].weight-1)<1e-6 for i in ids)
    cap_delta={side:2.079-float(world[ids,2].max()) for side,ids in caps.items()}
    assert .025<cap_delta['r']<.06 and .04<cap_delta['l']<.07
    cap_side={i:side for side,ids in caps.items() for i in ids}
    mesh_to_rig=rig.matrix_world.inverted()@o.matrix_world
    transforms={n:np.array(rig.matrix_world@p.matrix@rig.data.bones[n].matrix_local.inverted()@mesh_to_rig)[:3,:3] for n,p in rig.pose.bones.items()}
    collar_ids=set(i for c in probe['components'] if c['bounds'][0][2]>1.324 and c['bounds'][1][0]<.11 and c['bounds'][0][0]>-.11 for i in c['ids'])
    assert len(collar_ids)==261
    changed=[];deltas=[];classes={'caps':0,'coat':0,'sleeves':0}
    for i,v in enumerate(o.data.vertices):
        weights={o.vertex_groups[q.group].name:q.weight for q in v.groups}
        if i in cap_side:
            delta=np.array([0.,0.,cap_delta[cap_side[i]]]);kind='caps'
        else:
            arm=sum(w for n,w in weights.items() if 'arm' in n or 'hand' in n)
            # Coat lift tapers above the fixed midriff; no lower-suit adjustment.
            coat=.033*smooth((original[i,2]-1.16)/.16)*(1-arm)
            # Upper sleeve and adjoining bracer-top edge follow the cap;
            # distal wrist/cuff vertices remain outside the positive falloff.
            sleeve=.042*smooth((world[i,2]-1.84)/.13)*arm
            delta=np.array([0.,0.,coat+sleeve]);kind='sleeves' if arm>.5 else 'coat'
            # Source collar is narrower than the head's unchanged neck-base cut.
            t=smooth((original[i,2]-1.32)/.08)*smooth((.17-abs(original[i,0]))/.06)*(1-arm)
            delta[0]=world[i,0]*.10*t
            delta[1]=-.012*t
        if np.linalg.norm(delta)<1e-8:continue
        linear=sum((w*transforms[n] for n,w in weights.items()),np.zeros((3,3)))
        assert abs(np.linalg.det(linear))>.1,(i,weights)
        local=np.linalg.solve(linear,delta)
        v.co=original[i]+local;changed.append(i);deltas.append(delta.tolist());classes[kind]+=1
    o.data.update();bpy.context.view_layer.update()
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
    after=np.array([o.matrix_world@v.co for v in me.vertices]);e.to_mesh_clear()
    error=np.max(np.abs(after[changed]-world[changed]-np.array(deltas)))
    assert error<2e-6,error
    # Preserve the original cap shapes, not a scaled or warped replacement.
    for side,ids in caps.items():
        assert np.max(np.abs((after[ids]-world[ids])-np.array([0,0,cap_delta[side]])))<2e-6
    return dict(changed=changed,classes=classes,cap_world_lift_m=cap_delta,cap_ids=caps,original_coordinates=original[changed].tolist(),max_skin_inverse_error_m=float(error),recipe='Frame-1 world Z shoulder crown 2.079 m; coat +.033 m tapered bind Z1.16..1.32, sleeve +.042 tapered world Z1.84..1.97; neckline +10% lateral and -.012 m forward tapered bind Z1.32..1.40. Fixed rig/head; original topology/weights/UVs.',author_review='pending')
