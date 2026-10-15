"""Action-only40-digit opening from an actual bind-aware human reference pose."""
import numpy as np

PREFIXES=('thumb_','index_','middle_','ring_','pinky_')


def digit_names(rig):
    names=sorted(p.name for p in rig.pose.bones if p.name.startswith(PREFIXES))
    assert len(names)==40 and sum(n.endswith('_l') for n in names)==sum(n.endswith('_r') for n in names)==20
    return names


def reference_digit_pose(reference_rig,target_rig,*,provenance):
    """Read a temporary ORIGINAL Male_Peasant rig after human-source retarget.

    Never call full anim_cookbook.retarget_action on the live helper-reparented
    R26 rig: it changes rotation modes and assumes the original hierarchy.
    The isolated reference must preserve the original Male_Peasant finger bind.
    """
    names=digit_names(target_rig);assert names==digit_names(reference_rig)
    assert isinstance(provenance,dict) and provenance
    output={};rest_error=0.
    for name in names:
        a,b=reference_rig.data.bones[name],target_rig.data.bones[name]
        assert a.parent and b.parent and a.parent.name==b.parent.name
        rest_error=max(rest_error,float(np.max(np.abs(np.asarray(a.matrix_local)-np.asarray(b.matrix_local)))))
        q=reference_rig.pose.bones[name].matrix_basis.to_quaternion()
        prior=target_rig.pose.bones[name].rotation_euler
        e=q.to_euler('XYZ',prior)
        output[name]=list(e)
    assert rest_error<2e-6,('Finger reference bind differs from protected original',rest_error)
    return dict(schema='lord_r42_human_hand_reference/1',provenance=provenance,
                original_finger_bind_max_error=rest_error,names=names,open_eulers=output,
                method='40 digit bases from isolated full bind-aware Quaternius retarget; target hand/wrist/rest/skin not changed.')


def make_hand_profile(rig,reference,frames,openness):
    """Slerp source fist→source open pose; seal exactly the planned native curve.

    Derive bounds from these actual interpolated Euler keys, including the
    fist. The guard also checks each actual pose against the planned curve;
    the axis box alone is not an anatomical or motion-quality certificate.
    """
    from mathutils import Euler
    names=digit_names(rig);assert reference['names']==names
    frames=np.asarray(frames,dtype=float);openness=np.asarray(openness,dtype=float)
    assert frames.ndim==openness.ndim==1 and len(frames)==len(openness)>=2
    assert np.isfinite(frames).all() and np.isfinite(openness).all() and np.all(np.diff(frames)>0)
    assert np.all(openness>=0) and np.all(openness<=1) and openness[0]==openness[-1]==0
    fists={n:list(rig.pose.bones[n].rotation_euler) for n in names};rows={};bounds={}
    for name in names:
        fist=Euler(fists[name],'XYZ');opened=Euler(reference['open_eulers'][name],'XYZ')
        q0,q1=fist.to_quaternion(),opened.to_quaternion();q1.make_compatible(q0)
        prior=fist.copy();samples=[]
        for weight in openness:
            e=fist.copy() if weight==0 else q0.slerp(q1,float(weight)).to_euler('XYZ',prior)
            prior=e.copy();samples.append([float(np.float32(x)) for x in e])
        array=np.asarray([fists[name],*samples]);rows[name]=samples
        bounds[name]=dict(lo=array.min(axis=0).astype(np.float32).tolist(),hi=array.max(axis=0).astype(np.float32).tolist())
    return dict(schema='lord_r42_action_hand_profile/1',names=names,frames=frames.tolist(),openness=openness.tolist(),
                fists=fists,reference=reference,rows=rows,bounds=bounds,
                allowed_changes='Only these40 original digit LIMIT_ROTATION min/max and rotation locks for this action; all other native constraints/rest/skin/wrists unchanged.',
                terminal_extrapolation='CONSTANT',
                interpolation='LINEAR XYZ keys sampled from shortest compatible fist-to-human-open quaternion arc; no invented digit rotations.')


def profile_pose(profile,frame):
    assert profile['schema']=='lord_r42_action_hand_profile/1'
    frames=np.asarray(profile['frames'],float);assert frames[0]<=frame
    if frame>frames[-1]:
        assert profile['terminal_extrapolation']=='CONSTANT'
        frame=float(frames[-1])
    hi=int(np.searchsorted(frames,frame,side='right'));hi=min(hi,len(frames)-1);lo=max(0,hi-1)
    alpha=0. if frames[hi]==frames[lo] else (frame-frames[lo])/(frames[hi]-frames[lo])
    return {name:((1-alpha)*np.asarray(profile['rows'][name][lo])+alpha*np.asarray(profile['rows'][name][hi])).astype(np.float32).tolist() for name in profile['names']}


def install_hand_profile(rig,profile):
    """A new candidate only; do not call on the approved archive/source scene."""
    assert profile['names']==digit_names(rig)
    for name in profile['names']:
        bone=rig.pose.bones[name];assert bone.rotation_mode=='XYZ' and len(bone.constraints)==3
        limits=[c for c in bone.constraints if c.type=='LIMIT_ROTATION'];assert len(limits)==1
        limit=limits[0];assert limit.name=='R26 sealed source-frame bounds' and not limit.mute and limit.influence==1
        assert limit.owner_space=='LOCAL' and limit.euler_order=='XYZ' and limit.use_transform_limit
        for index,axis in enumerate('xyz'):
            assert getattr(limit,'use_limit_'+axis)
            assert abs(getattr(limit,'min_'+axis)-profile['fists'][name][index])<1e-7
            assert abs(getattr(limit,'max_'+axis)-profile['fists'][name][index])<1e-7
            setattr(limit,'min_'+axis,profile['bounds'][name]['lo'][index]);setattr(limit,'max_'+axis,profile['bounds'][name]['hi'][index])
        bone.lock_rotation=tuple(a==b for a,b in zip(profile['bounds'][name]['lo'],profile['bounds'][name]['hi']))


def apply_hand_profile(rig,profile,frame):
    for name,angles in profile_pose(profile,frame).items():rig.pose.bones[name].rotation_euler=angles


def check_hand_profile(rig,profile,frame):
    assert profile['names']==digit_names(rig)
    expected=profile_pose(profile,frame)
    for name in profile['names']:
        bone=rig.pose.bones[name];assert bone.rotation_mode=='XYZ'
        assert max(abs(a-b) for a,b in zip(bone.rotation_euler,expected[name]))<1e-7,('Source-derived finger curve differs',name,frame)
        assert tuple(bone.lock_rotation)==tuple(a==b for a,b in zip(profile['bounds'][name]['lo'],profile['bounds'][name]['hi']))
    return dict(status='PASS40 source-derived action-only digit curves',frame=frame)
