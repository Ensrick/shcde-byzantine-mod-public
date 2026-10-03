"""Inspect actual evaluated retargeted arm surfaces, never certify appearance numerically."""
import importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r20_adapt',HERE/'adapt.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sp=importlib.util.spec_from_file_location('r20_geometry_check',HERE/'geometry.py');geom=importlib.util.module_from_spec(sp);sp.loader.exec_module(geom);v=geom.v
def main():
    sen=a.setup();rows=a.frames(sen)
    p=sen.pose0;wr=p.head('hand_l');el=p.head('lowerarm_l')
    mcp=sum((p.head(n+'_01_l') for n in ('index','middle','ring','pinky')),Vector())/4
    rest=p.m['hand_l'].to_quaternion();sen.grip['l']['straight']=rest.inverted()@(mcp-wr).rotation_difference((wr-el).normalized())@rest
    selected=v.c.regions(sen);permitted=v.seam_permissions(sen)
    result=[]
    for f in rows:
        sen.show(f);checks,volumes=v.check(sen,selected,permitted)
        pairs=sum(sum(r['surface_pairs'].values()) for r in checks.values())
        interior=sum(sum(r['contained_points'].values()) for r in checks.values())
        qtop=sen.quiver_frame(f['pose'])@Vector((0,0,a.r18.r17.P['mouth_z_local_m']))
        socket=f['pose'].m['hand_r']@sen.sock_r
        joints=v.joint_report(sen,f['pose'])
        result.append({'phase':f['phase'],'actual_arm_surfaces':checks,'joints':joints,'surface_pairs':pairs,'contained':interior,
          'right_palm_to_quiver_mouth_m':(socket.translation-qtop).length,
          'arrow_elevation_deg':math.degrees(math.asin(f['arrow'].to_3x3().col[2].normalized().z)) if f['arrow'] else None})
        print('## R20 actual geometry',f['phase'],'pairs',pairs,'inside',interior,flush=True)
    a.write('audit.json',{'frames_sha256':a.shot.sha(HERE/'frames.json'),'phases':result,'sewn_permissions':permitted,
        'geometry_helpers_sha256':{x.name:a.shot.sha(x) for x in (HERE/'geometry.py',Path(v.__file__))},
        'loop_world_max_error':max(abs(rows[0]['pose'].m[n][i][j]-rows[-1]['pose'].m[n][i][j]) for n in rows[0]['pose'].m for i in range(4) for j in range(4)),
        'adjacent_bone_rotation_deg':[{'from':aa['phase'],'to':bb['phase'],'bones':{n:math.degrees(min(q.angle,2*math.pi-q.angle)) for n in ('clavicle_l','upperarm_l','lowerarm_l','hand_l','clavicle_r','upperarm_r','lowerarm_r','hand_r') for q in [aa['pose'].m[n].to_quaternion().rotation_difference(bb['pose'].m[n].to_quaternion())]}} for aa,bb in zip(rows,rows[1:])],
        'coverage':'All 32 source phases, actual evaluated arm/clothing triangle crossings and derived closed-body containment. Sampled only; source motion/retarget appearance reviewed separately.',
        'source_bound_protected':True,'author_review':'pending'})
if __name__=='__main__':main()
