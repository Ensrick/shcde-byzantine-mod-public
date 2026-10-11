"""Check real 64-pose export times, belt pivot, hanging angle and loop join."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
r=json.loads((OUT/'build_v3_receipt.json').read_text());results={}
for label,path in [('baseline',ROOT/r['source']),('candidate',ROOT/r['candidate']['path'])]:
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    axe=bpy.data.objects[r['axe']];armor=bpy.data.objects[r['armor']];rig=bpy.data.objects[r['rig']]
    rel=Matrix(r['rel']);pivot=Vector((0,0,r['loop_z']));rows=[];endpoints=[]
    for p in range(64):
        f=1+384*p/63;s.frame_set(math.floor(f),subframe=f%1)
        e=armor.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();a,b,c=[e.matrix_world@m.vertices[i].co for i in r['anchor_triangle']];e.to_mesh_clear()
        x=(b-a).normalized();n=(b-a).cross(c-a).normalized();y=n.cross(x)
        belt=Matrix.Translation((a+b+c)/3)@Matrix((x,y,n)).transposed().to_4x4()
        expected=belt@rel@pivot;actual=axe.matrix_world@pivot
        direction=(axe.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
        tilt=math.degrees(math.acos(max(-1,min(1,direction.z))))
        pelvis=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation
        outward=Vector((actual.x-pelvis.x,actual.y-pelvis.y,0)).normalized()
        outward_bottom=Vector((-direction.x,-direction.y,0)).normalized().dot(outward)
        rows.append({'pose':p,'frame':f,'pivot_error_m':(actual-expected).length,'haft_tilt_deg':tilt,'shaft_bottom_outward_dot':outward_bottom})
        if p in (0,63):endpoints.append(axe.matrix_world.copy())
    loop=max(abs(endpoints[0][i][j]-endpoints[1][i][j]) for i in range(4) for j in range(4))
    results[label]={'rows':rows,'maximum_pivot_error_m':max(x['pivot_error_m'] for x in rows),'maximum_tilt_error_deg':max(abs(x['haft_tilt_deg']-12) for x in rows),
                    'minimum_outward_dot':min(x['shaft_bottom_outward_dot'] for x in rows),'loop_matrix_error':loop}
assert results['baseline']['maximum_pivot_error_m']>.05
assert results['candidate']['maximum_pivot_error_m']<1e-5
assert results['candidate']['maximum_tilt_error_deg']<.01 and results['candidate']['minimum_outward_dot']>.999
assert results['candidate']['loop_matrix_error']<2e-5
results['scope']='Actual R80 64-phase fractional source sampling; independent evaluated belt pivot and gravity/outward-axis predicates; exact source/candidate loop endpoints. No game playback claim.'
(OUT/'native_guard.json').write_text(json.dumps(results,indent=2)+'\n')
print('R81_NATIVE_PHASE_RED_GREEN',results['baseline']['maximum_pivot_error_m'],results['candidate']['maximum_pivot_error_m'],results['candidate']['loop_matrix_error'],flush=True)
