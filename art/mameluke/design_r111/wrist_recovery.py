"""Bounded native wrist fitting for a sleeve/shaft self-contact, not a body translation."""
from core import *
def fit(p):
    activate(p);r=bpy.data.objects[a.ACTOR];name=CTRL[-1];b=r.pose.bones[name];assert b.rotation_mode=='XYZ'
    source=r.animation_data.action;path=b.path_from_id('rotation_euler')
    assert sum(fc.data_path==path for fc in source.fcurves)==3
    def signature(ac,exclude=False):
        return a.g.digest([(fc.data_path,fc.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in fc.keyframe_points]) for fc in ac.fcurves if not exclude or fc.data_path!=path])
    original_signature=signature(source);protected=signature(source,True)
    native=read('design_r111/native_control_projection.json')['lance_medium'];assert sha(native['cache'])==native['cache_sha256']
    with np.load(native['cache']) as q:euler=q['euler'][:,-1].copy()
    def weight(f):
        if f<=71 or f>=101:return 0.
        if f<81:t=(f-71)/10;return t*t*(3-2*t)
        if f<=96:return 1.
        t=(101-f)/5;return t*t*(3-2*t)
    # Trial against the actual unchanged three failed phases first; no new keys
    # or source edits. Independent axis tests distinguish bend from axial roll.
    trials=[];selected=None
    choices=[(0.,0.)]+[(x,z) for radius in [1.,2.,3.,4.,5.,6.,8.] for x,z in [(-radius,0.),(0.,-radius),(-radius,-radius)]]
    for dx,dz in choices:
        rows=[];failed=[]
        for f in [86,91,96]:
            a.frame(f);original=euler[(f-1)*2];b.rotation_euler=(original[0]+math.radians(dx),original[1],original[2]+math.radians(dz));bpy.context.view_layer.update();limits(r)
            w=old.weapon_contacts('lance');row={'frame':f,'weapon':w};rows.append(row)
            if w['unintended_crossings']:failed.append(row);break
            c=old.cuff_contacts({metal(p):cuff_scope(p)[metal(p)]});row['cuff']=c
            if c[metal(p)]['exposed_hand_crossings']:failed.append(row);break
        trial={'native_End_X_delta_deg':dx,'native_End_Z_delta_deg':dz,'observations':rows,'failed':bool(failed)};trials.append(trial);write('scale_native_wrist_recovery_trials.json',trials)
        print('## measured native recovery wrist fit',dx,dz,'failed',bool(failed),flush=True)
        if not failed:selected=trial;break
    assert selected,'No bounded8-degree native wrist fit; retain trials.'
    source_basis=[];phases=np.arange(1,101.01,.5)
    for i,f in enumerate(phases):
        a.frame(float(f));b.rotation_euler=euler[i];bpy.context.view_layer.update();source_basis.append(np.array([q.matrix_basis for q in r.pose.bones]))
    candidate=source.copy();candidate.name='R111_scale_lance_medium_wrist_recovery_fit';candidate.use_fake_user=True;p['actions'][a.ACTOR]=candidate.name
    for fc in list(candidate.fcurves):
        if fc.data_path==path:candidate.fcurves.remove(fc)
    activate(p)
    for i,f in enumerate(phases):
        a.frame(float(f));v=euler[i].copy();v[0]+=math.radians(selected['native_End_X_delta_deg'])*weight(f);v[2]+=math.radians(selected['native_End_Z_delta_deg'])*weight(f);b.rotation_euler=v;bpy.context.view_layer.update();limits(r);b.keyframe_insert('rotation_euler',frame=float(f))
    for fc in candidate.fcurves:
        if fc.data_path==path:
            for point in fc.keyframe_points:point.interpolation='LINEAR'
    assert signature(candidate,True)==protected and signature(source)==original_signature
    final=[]
    for f in range(71,102,2):
        a.frame(f);limits(r);w=old.weapon_contacts('lance');assert not w['unintended_crossings'],(f,w);final.append({'frame':f,'weapon':w})
    result={'source_action':source.name,'new_action':candidate.name,'source_signature':original_signature,'unchanged_other_curves_signature':protected,'changed_bones':[name],'native_rotation_mode':b.rotation_mode,'native_rotation_path':path,'chosen':selected,'full_recovery_checks':final,'source_basis':np.array(source_basis),'scope':'Single native wrist-bend fitting layer in recovery only; original full-body source and all other curves retained. Zero through71, smooth rise71–81, held81–96, smooth release96–101. Original native constraint profile, fingers, palm mount, clocks and endpoints unchanged.'}
    write('scale_native_wrist_recovery_layer.json',{k:v for k,v in result.items() if k!='source_basis'})
    return result
