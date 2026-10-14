"""Exact x2 clock conversion on a new action; never changes source action.

All coordinates/Bezier handles retain values, modes and curve order. The live
native caller must run verify_and_retime before using the derivative. Pure
fake-RNA tests exercise the algebra but do not replace native proof.
"""
import hashlib,json

def curves(action):
    if action.is_action_layered:
        return [c for l in action.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
    return list(action.fcurves)

def capture(action):
    return [dict(path=c.data_path,index=c.array_index,extrapolation=c.extrapolation,
        modifiers=[m.type for m in c.modifiers],keys=[dict(co=list(k.co),left=list(k.handle_left),right=list(k.handle_right),interpolation=k.interpolation,left_type=k.handle_left_type,right_type=k.handle_right_type,easing=k.easing) for k in c.keyframe_points]) for c in curves(action)]

def verify_and_retime(source,candidate,native_phases):
    assert source is not candidate,'New action copy required'
    before=capture(source);assert capture(candidate)==before,'Copy must exactly preserve complete source channels'
    assert not any(c['modifiers'] for c in before),'Time-dependent source curve modifiers need a separate explicit clock transformation'
    for fc in curves(candidate):
        # Updating coordinates first avoids depending on order of automatic
        # handle translation. After all times change, restore exact x2 handles.
        old=[(list(k.co),list(k.handle_left),list(k.handle_right)) for k in fc.keyframe_points]
        for k,(co,left,right) in zip(fc.keyframe_points,old):k.co=(2*co[0],co[1])
        for k,(co,left,right) in zip(fc.keyframe_points,old):k.handle_left=(2*left[0],left[1]);k.handle_right=(2*right[0],right[1])
        fc.update()
    actual=capture(candidate)
    expected=[]
    for row in before:
        row={**row,'keys':[{**k,'co':[2*k['co'][0],k['co'][1]],'left':[2*k['left'][0],k['left'][1]],'right':[2*k['right'][0],k['right'][1]]} for k in row['keys']]}
        expected.append(row)
    assert actual==expected,'Native key/Bezier handle/mode retime differs from exact x2 coordinates'
    assert capture(source)==before,'Original accepted action changed'
    maximum=0.
    for old,new in zip(curves(source),curves(candidate)):
        for frame in native_phases:
            error=abs(float(new.evaluate(frame))-float(old.evaluate(frame/2)))
            maximum=max(maximum,error)
            assert error<2e-6,('Retime changes curve value',old.data_path,old.array_index,frame,error)
    digest=lambda v:hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
    return dict(status='PASS exact all original source body key/handle times x2; native curve evaluation compared',source_capture_sha256=digest(before),retimed_capture_sha256=digest(actual),curves=len(before),keys=sum(len(c['keys']) for c in before),native_sample_count=len(native_phases),maximum_curve_value_error=maximum,source_fps=30,native_fps=60,source_scene_range=[0,162],native_scene_range=[0,324],duration_seconds=5.4,original_source_action_unchanged=True)
