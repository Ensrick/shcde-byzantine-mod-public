"""Bounded whole-arm recovery fitting, preserving the clavicle's native rotation mode."""
from core import *
from mathutils import Quaternion
def fit(p):
    activate(p);r=bpy.data.objects[a.ACTOR];b=r.pose.bones['clavicle_r'];source=r.animation_data.action
    path=b.path_from_id('rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_euler')
    components=4 if b.rotation_mode=='QUATERNION' else 3
    assert sum(fc.data_path==path for fc in source.fcurves)==components,(b.rotation_mode,path)
    def signature(ac,exclude=False):
        return a.g.digest([(fc.data_path,fc.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in fc.keyframe_points]) for fc in ac.fcurves if not exclude or fc.data_path!=path])
    original_signature=signature(source);protected_signature=signature(source,True)
    phases=np.arange(1,p['end']+.01,.5);bases=[];axes=[];hands=[];source_basis=[]
    for f in phases:
        a.frame(float(f));bases.append(b.matrix_basis.copy());world=r.matrix_world@b.matrix;hand=(r.matrix_world@r.pose.bones['hand_r'].matrix).translation;pivot=world.translation;shoulder=(r.matrix_world@r.pose.bones['upperarm_r'].matrix).translation;spine=(r.matrix_world@r.pose.bones['spine_03'].matrix).translation
        outward=shoulder-spine;outward.z=0;outward.normalize();turn=(hand-pivot).cross(outward);assert turn.length>.01;turn.normalize();axes.append(world.to_quaternion().inverted()@turn);hands.append(hand.copy());source_basis.append(np.array([q.matrix_basis for q in r.pose.bones]))
    candidate=source.copy();candidate.name='R111_scale_lance_medium_native_recovery_fit';candidate.use_fake_user=True;p['actions'][a.ACTOR]=candidate.name
    def weight(f):
        if f<=71 or f>=101:return 0.
        if f<81:t=(f-71)/10;return t*t*(3-2*t)
        if f<=96:return 1.
        t=(101-f)/5;return t*t*(3-2*t)
    trials=[];selected=None
    for degrees in [1.,2.,3.,4.,5.,6.]:
        for fc in list(candidate.fcurves):
            if fc.data_path==path:candidate.fcurves.remove(fc)
        activate(p);previous=None;maximum_hand=0
        for i,f in enumerate(phases):
            a.frame(float(f));loc,rot,scale=bases[i].decompose();q=rot@Quaternion(axes[i],math.radians(degrees)*weight(f));b.matrix_basis=Matrix.LocRotScale(loc,q,scale)
            if b.rotation_mode=='QUATERNION':
                if previous is not None:b.rotation_quaternion.make_compatible(previous)
                previous=b.rotation_quaternion.copy()
            b.keyframe_insert('rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_euler',frame=float(f))
            bpy.context.view_layer.update();limits(r);maximum_hand=max(maximum_hand,((r.matrix_world@r.pose.bones['hand_r'].matrix).translation-hands[i]).length)
        for fc in candidate.fcurves:
            if fc.data_path==path:
                for point in fc.keyframe_points:point.interpolation='LINEAR'
        assert signature(candidate,True)==protected_signature
        failed=[];observations=[]
        for f in range(71,102,5):
            a.frame(f);c=old.weapon_contacts('lance');observations.append({'frame':f,'weapon':c})
            if c['unintended_crossings']:failed.append({'frame':f,'crossings':c['unintended_crossings']})
        trial={'maximum_rotation_deg':degrees,'maximum_hand_displacement_m':maximum_hand,'observations':observations,'failed':failed};trials.append(trial);write('scale_native_recovery_trials.json',trials)
        print('## native whole-arm recovery fit',degrees,'failed',failed,flush=True)
        if not failed:selected=trial;break
    assert selected,'No bounded6-degree recovery fit; retain evidence.'
    assert signature(source)==original_signature
    result={'source_action':source.name,'new_action':candidate.name,'source_signature':original_signature,'unchanged_other_curves_signature':protected_signature,'native_rotation_mode':b.rotation_mode,'native_rotation_path':path,'chosen':selected,'source_basis':np.array(source_basis),'scope':'Smooth complete-chain clavicle abduction in recovery only: zero through71, rise71–81, held81–96, release96–101. Native source arm control/profile, fist, timing and endpoints fixed.'}
    write('scale_native_recovery_layer.json',{k:v for k,v in result.items() if k!='source_basis'})
    return result
