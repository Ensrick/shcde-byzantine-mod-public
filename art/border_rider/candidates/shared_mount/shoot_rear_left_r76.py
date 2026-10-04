"""R76: rear shot through left; seven aims unchanged, original fist protected."""
import math
from mathutils import Quaternion
import shoot_directions_r68 as prior
source=prior.source
c=prior.c
base=prior.base
weight=prior.weight
AIMS=[(name,180 if name=='rear' else degrees) for name,degrees in prior.AIMS]
assert all(degrees==dict(prior.AIMS)[name] for name,degrees in AIMS if name!='rear')
def apply(s,frame,degrees):
    rear=abs(degrees)==180
    f,r=prior.apply(s,frame,180 if rear else degrees)
    r['left_elbow_pole_adjustment_deg']=0
    if rear and r['wrist_bend_deg']['l']>34:
        p=f['pose'];target=p.m['hand_l'].copy()
        axis=(target.translation-p.head('upperarm_l')).normalized()
        pole=p.head('lowerarm_l')-p.head('upperarm_l')
        choices=[]
        for angle in range(-20,21):
            q=c.fit.fit_arm(p,target,Quaternion(axis,math.radians(angle))@pole,s['left_cal'])
            c.roll_outward(s,q)
            fore=(q.head('hand_l')-q.head('lowerarm_l')).normalized()
            bend=math.degrees(c.fit.physical_hand(q).col[1].angle(fore))
            if bend<=33:choices.append((abs(angle),angle,q,bend))
        assert choices,'No small connected elbow solution for rear draw'
        _,angle,p,bend=min(choices,key=lambda x:x[0])
        f={**f,'pose':p}
        c.fit.apply_frame(s,f);s['flex'].apply(f)
        prior.bpy.context.view_layer.update()
        r['elbow_contacts']=source.contacts(s,p)
        r['wrist_bend_deg']['l']=bend
        r['left_elbow_pole_adjustment_deg']=angle
        r['left_hand_preservation_error_m']=max(abs(p.m['hand_l'][i][j]-target[i][j]) for i in range(4) for j in range(4))
        assert r['left_hand_preservation_error_m']<3e-6
        r['arm_target_error_m']['l']=(p.head('hand_l')-target.translation).length
        r['limb_length_error_m']=max(abs((p.head(b)-p.head(a)).length-p.length[a]) for a,b in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l'),('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r')])
        ids,pts=c.old.prior.source.source_hand_local(s['stage'])
        r['original_fist_error_m']=float(prior.np.abs(pts-prior.np.array(s['reference']['hand_local_coordinates'])).max())
        assert ids==s['reference']['ids'] and r['original_fist_error_m']<5e-6 and r['limb_length_error_m']<3e-6
    return f,r
