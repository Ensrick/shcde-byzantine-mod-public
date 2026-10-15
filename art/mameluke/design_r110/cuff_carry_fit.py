"""Bounded native wrist fit: original fist/mesh/limits and weapon socket stay fixed."""
import math,json
import bpy
from mathutils import Matrix
def fit(core,style,loadout,base,scope):
    a=core.a;old=core.old;r=bpy.data.objects[a.ACTOR];name='CAT_R1_ARM_R_End';pb=r.pose.bones[name]
    metal='Mameluke_R88_Cataphract_R83_Full_Original_boots' if style=='scale' else 'Mameluke_R102_Lamellar_Cataphract_Varangian_Bracers_Greaves_Boo'
    source=pb.rotation_euler.copy();q0=source.to_quaternion();trials=[];candidates=[(0,source.copy(),'source')]
    # Quaternion slerp between legal poses can introduce the native locked Y
    # channel. Trial only explicit allowed Euler X/Z requests; keep Y exact.
    for deg in [.5,1,1.5,2,2.5,3]:
        for axes in [(0,),(2,),(0,2)]:
            e=source.copy()
            for axis in axes:
                delta=math.radians(deg)/math.sqrt(len(axes));e[axis]-=math.copysign(min(delta,abs(e[axis])),e[axis])
            actual=math.degrees(q0.rotation_difference(e.to_quaternion()).angle)
            if actual>1e-5:candidates.append((actual,e,'native_'+str(axes)))
    candidates.sort(key=lambda x:x[0])
    for deg,e,route in candidates:
        assert deg<=3.0001 and e.y==source.y
        pb.rotation_euler=e;bpy.context.view_layer.update();core.limits(r)
        hits=old.cuff_contacts(scope);row={'native_wrist_adjustment_deg':deg,'route':route,'Euler_deg':[math.degrees(v) for v in pb.rotation_euler],'cuff':hits};trials.append(row)
        if hits[metal]['exposed_hand_crossings']:continue
        weapon=old.weapon_contacts(loadout);row['weapon']=weapon
        if weapon['unintended_crossings'] or weapon['weapon_floor_m']<=-.002:continue
        assert q0.rotation_difference(pb.rotation_euler.to_quaternion()).angle<=math.radians(3.0001)
        base[name]=pb.matrix_basis.copy()
        return {'selected_adjustment_deg':deg,'original_Euler_deg':[math.degrees(v) for v in source],'selected_Euler_deg':[math.degrees(v) for v in pb.rotation_euler],'trials':trials,'scope':'At most3-degree native End control rotation toward the current already-approved straight-wrist baseline; no anatomy/mesh/finger/limit/socket change. Full gait checks remain required.'}
    pb.rotation_euler=source;bpy.context.view_layer.update();core.write(style+'_'+loadout+'_cuff_fit_failure.json',trials)
    raise AssertionError(('No safe wrist fit inside3-degree action-specific bound',style,loadout,trials))
