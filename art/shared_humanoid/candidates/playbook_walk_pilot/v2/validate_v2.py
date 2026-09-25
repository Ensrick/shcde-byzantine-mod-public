"""Phase-aware QA for the separate V2 toe-contact trial."""

from pathlib import Path
from statistics import median
import json
import math

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
BLEND = HERE / "Playbook_Walk_Contact_V2_CANDIDATE.blend"
OUT = HERE / "validation_v2.json"
RIGHT_TOE = 1008
LEFT_HEEL = 13
LEFT_TOE = 69
GROUND = bpy.data.objects["Ground"].location.z


def evaluated(feet, markers):
    obj = feet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = obj.to_mesh()
    try:
        selected = {key:obj.matrix_world @ mesh.vertices[index].co
                    for key,index in markers.items()}
        soles = {}
        for side,sign in (("l",1),("r",-1)):
            soles[side] = min((obj.matrix_world @ v.co).z for v in mesh.vertices
                              if feet.data.vertices[v.index].co.x*sign > 0.015)
        return selected,soles
    finally:
        obj.to_mesh_clear()


def poses(rig,action):
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    rows=[]
    for f in range(33):
        bpy.context.scene.frame_set(f)
        rows.append({pb.name:(rig.matrix_world @ pb.head).copy() for pb in rig.pose.bones})
    return rows


def main():
    assert Path(bpy.data.filepath).resolve() == BLEND.resolve()
    scene=bpy.context.scene
    rig=bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    control=bpy.data.objects["PILOT_Animation_Control_Rig"]
    feet=bpy.data.objects["Male_Peasant_Feet"]
    control_action=bpy.data.actions["PILOT_Walk_Contact_SeamV2_Control"]
    baked=bpy.data.actions["PILOT_Walk_Contact_SeamV2_Baked"]
    cp=poses(control,control_action)
    bp=poses(rig,baked)
    bake_error=max((cp[f][name]-bp[f][name]).length for f in range(33) for name in cp[f])
    markers={"right_toe":RIGHT_TOE,"left_heel":LEFT_HEEL,"left_toe":LEFT_TOE}
    rows=[]
    for f in range(32):
        scene.frame_set(f)
        points,soles=evaluated(feet,markers)
        rows.append({"frame":f,"markers":{k:list(v) for k,v in points.items()},"soles":soles})
    scene.frame_set(32)
    points,soles=evaluated(feet,markers)
    rows.append({"frame":32,"markers":{k:list(v) for k,v in points.items()},"soles":soles})
    half=[]
    half_rows=[]
    for f in range(32):
        scene.frame_set(f,subframe=0.5)
        _,soles=evaluated(feet,markers)
        half.extend(soles.values())
        half_rows.append({"frame":f+0.5,"soles":soles})
    # Follow the *same toe vertex* through the cyclic right-foot contact.
    stance_speed = median([-((Vector(rows[f+1]["markers"]["right_toe"])
                              -Vector(rows[f]["markers"]["right_toe"])).y)
                           for f in range(21,30)])
    virtual=Vector((0,stance_speed,0))
    right_intervals=[]
    for f in [*range(21,32),0,1,2]:
        a=Vector(rows[f]["markers"]["right_toe"])
        b=Vector(rows[f+1]["markers"]["right_toe"])
        drift=(b-a+virtual).xy.length
        active=max(a.z,b.z) <= GROUND+0.005
        right_intervals.append({"from":f,"to":f+1,"active":active,"drift_xy_m":drift,
                                "z0":a.z,"z1":b.z})
    left_toe_intervals=[]
    for f in range(4,16):
        a=Vector(rows[f]["markers"]["left_toe"])
        b=Vector(rows[f+1]["markers"]["left_toe"])
        drift=(b-a+virtual).xy.length
        active=max(a.z,b.z) <= GROUND+0.005
        left_toe_intervals.append({"from":f,"to":f+1,"active":active,"drift_xy_m":drift})
    # Left heel lands at f0, then rolls up; do not falsely keep it pinned.
    heel0=Vector(rows[0]["markers"]["left_heel"])
    heel1=Vector(rows[1]["markers"]["left_heel"])
    left_heel_0_1=(heel1-heel0+virtual).xy.length
    frame0=bp[0]
    frame1=bp[1]
    frame31=bp[31]
    frame32=bp[32]
    seam={}
    for name in ("pelvis","Head","foot_l","foot_r"):
        before=frame32[name]-frame31[name]
        after=frame1[name]-frame0[name]
        jump=(after-before).length
        seam[name]={"pose_close_m":(frame32[name]-frame0[name]).length,
                    "velocity_jump_m_per_frame":jump,
                    "jump_over_peak_step":jump/max(before.length,after.length,1e-9)}
    rig.animation_data.action=baked
    rig.animation_data.action_slot=baked.slots[0]
    spikes=[]
    signs=[]
    for f in range(32):
        scene.frame_set(f)
        q={pb.name:pb.rotation_quaternion.copy() for pb in rig.pose.bones}
        scene.frame_set(f+1)
        for pb in rig.pose.bones:
            angle=math.degrees(q[pb.name].rotation_difference(pb.rotation_quaternion).angle)
            if angle>45:spikes.append({"frame":f,"bone":pb.name,"angle_deg":angle})
            if q[pb.name].dot(pb.rotation_quaternion)<0:signs.append({"frame":f,"bone":pb.name})
    report={"bake_max_bone_head_error_m":bake_error,
            "ground_z_m":GROUND,
            "keyed_min_sole_z_m":min(v for row in rows for v in row["soles"].values()),
            "half_min_sole_z_m":min(half),
            "virtual_actor_travel_per_frame_y_m":stance_speed,
            "right_toe_contact_intervals":right_intervals,
            "max_active_right_toe_drift_m":max(i["drift_xy_m"] for i in right_intervals if i["active"]),
            "left_toe_contact_intervals":left_toe_intervals,
            "max_active_left_toe_drift_m":max(i["drift_xy_m"] for i in left_toe_intervals if i["active"]),
            "left_heel_landing_drift_0_1_m":left_heel_0_1,
            "seam":seam,"rotation_spikes_over_45deg":spikes,
            "quaternion_sign_flips":signs}
    OUT.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("BAKE_ERROR",bake_error)
    print("GROUND",report["keyed_min_sole_z_m"],report["half_min_sole_z_m"])
    print("GROUND_BAD_KEY",[(x["frame"],x["soles"]) for x in rows if min(x["soles"].values())<GROUND-0.001])
    print("GROUND_BAD_HALF",[(x["frame"],x["soles"]) for x in half_rows if min(x["soles"].values())<GROUND-0.001])
    print("RIGHT_TOE_MAX_CONTACT_DRIFT",report["max_active_right_toe_drift_m"])
    print("LEFT_TOE_MAX_CONTACT_DRIFT",report["max_active_left_toe_drift_m"])
    print("LEFT_HEEL_LANDING_DRIFT",left_heel_0_1)
    print("SEAM",json.dumps(seam))
    print("SPIKES",len(spikes),"SIGN_FLIPS",len(signs))
    assert bake_error<1e-4
    assert report["keyed_min_sole_z_m"]>=GROUND-0.001
    assert report["half_min_sole_z_m"]>=GROUND-0.001
    assert report["max_active_right_toe_drift_m"]<=0.010
    assert report["max_active_left_toe_drift_m"]<=0.010
    assert left_heel_0_1<=0.010
    assert not spikes and not signs


if __name__=="__main__":main()
