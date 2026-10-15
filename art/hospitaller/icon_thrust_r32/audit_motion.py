"""Original equipped audit plus actual extension/flare and animated-wrist guard."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'foot_byzantine_attacks_r28'))
from port_overhead import protected_signature
sys.path.insert(0,str(HERE))
from guard import WristGuard

source=HERE.parent/'foot_attacks_r27/audit_motion.py'
code=source.read_text()
edits={
    'from build_r17 import Guard':'# Guard is supplied by the scoped animated-wrist wrapper.',
    "if 'Hand' in name or name == P + 'LeftForeArm':":
        "if ('Hand' in name and name != P+'RightHand') or name == P + 'LeftForeArm':",
    '    body, helmet, board =':
        "    reference=json.loads(Path(build['donor_reference']).read_text())\n"
        "    assert sha(Path(build['donor_reference']))==build['donor_reference_sha256']\n"
        "    source_rows=reference['rows']\n"
        "    def expected_foot(phase,side):\n"
        "        if build.get('timewarp'):\n"
        "            phase=float(np.interp(phase,[r['frame'] for r in build['timewarp']],[r['source'] for r in build['timewarp']]))\n"
        "        x=min(len(source_rows)-1,max(0.,(phase-build['start'])/(build['end']-build['start'])*(len(source_rows)-1)))\n"
        "        a,b=source_rows[math.floor(x)],source_rows[math.ceil(x)]\n"
        "        bone='foot_'+('r' if side=='Right' else 'l')\n"
        "        point=Matrix(a['bones'][bone]).translation.lerp(Matrix(b['bones'][bone]).translation,x%1)\n"
        "        return planted[side]+(point-Matrix(source_rows[0]['bones'][bone]).translation)*build['leg_ratio']\n"
        "    body, helmet, board =",
    ' - planted[side]).length)':' - expected_foot(phase,side)).length)',
    "        row['actual_feet'] = {}":
        "        row['arm_chain']={n:list(fit.position(rig,rig.pose.bones[P+'Right'+n])) for n in ('Arm','ForeArm','Hand')}\n"
        "        blade_points=fit.evaluated(bpy.data.objects[SWORD[0]])[0]\n"
        "        guard_points=fit.evaluated(bpy.data.objects[SWORD[1]])[0]\n"
        "        row['blade_axis']=list((sum(blade_points,Vector())/len(blade_points)-sum(guard_points,Vector())/len(guard_points)).normalized())\n"
        "        row['upperarm_torso']={side:len(fit.crossings(*region(body,[side+'Arm'],.55)[:2],*torso[:2])) for side in ('Right','Left')}\n"
        "        row['actual_feet'] = {}",
    "if row['shield_body'] or row['shield_helmet'] or any(row['forearm_torso'].values()) or any(":
        "if any(row['upperarm_torso'].values()) or row['shield_body'] or row['shield_helmet'] or any(row['forearm_torso'].values()) or any(",
    '    original = compact_assets()':'    original = protected_signature(rig)',
    "build['source_asset_hashes'].items()":"build['protected_signature'].items()",
    'maximum_planted_ankle_error=maximum_ankle':'maximum_donor_ankle_target_error=maximum_ankle',
    '    dump(args.out, result)':
        "    peak=next(r for r in rows if r['frame']==153)\n"
        "    a,b,c=[Vector(peak['arm_chain'][n]) for n in ('Arm','ForeArm','Hand')]\n"
        "    ratio=(c-a).length/((b-a).length+(c-b).length)\n"
        "    extension=peak['anatomy']['signed_flex']<40 and ratio>.94 and b.z<c.z and a.x-b.x<.3\n"
        "    drive_outward=max(r['arm_chain']['Arm'][0]-r['arm_chain']['ForeArm'][0] for r in rows if 141<=r['frame']<=177)\n"
        "    forward_dot=Vector(peak['blade_axis']).dot(Vector((0,-1,0)))\n"
        "    drive_aim=min(-r['blade_axis'][1] for r in rows if 141<=r['frame']<=153)\n"
        "    extension=extension and drive_outward<.36 and forward_dot>.9 and drive_aim>.8\n"
        "    result['extension']=dict(status='PASS scoped reach/elbow/blade target' if extension else 'FAIL reach/elbow/blade target',frame=153,flex_degrees=peak['anatomy']['signed_flex'],reach_ratio=ratio,elbow_below_hand=c.z-b.z,outward_from_shoulder=a.x-b.x,maximum_drive_outward=drive_outward,actual_blade_axis=peak['blade_axis'],blade_forward_dot=forward_dot,minimum_drive_blade_forward_dot=drive_aim)\n"
        "    result['wrist_animated']=True\n"
        "    result['limitations'].append('Raw wrist rotation animated within original bounds; fingers and physical grasp mounts protected. Extension targets are action-specific, not universal anatomy.')\n"
        "    complete_clear=complete_clear and extension\n"
        "    result['status']='PASS equipped motion' if complete_clear else 'FAIL equipped motion'\n"
        "    dump(args.out, result)",
}
for before,after in edits.items():
    assert code.count(before)==1,(before,code.count(before))
    code=code.replace(before,after)
namespace=dict(__file__=str(source),__name__='r32_actual_equipped_audit',
               Guard=WristGuard,protected_signature=protected_signature)
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
