"""Read-only native bind, hinge and evaluated-skin witnesses; no fitting or guard."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
OUT=Path(__file__).resolve().parent
ACTION=OUT.parent;REPO=ACTION.parents[3]
SOURCE=ACTION.parent/"dig_r20/out/key/p14.blend"
V4=OUT/"initial_pose_v4.blend"
REPORT=OUT/"left_hinge_skin_independent.json"
pins={SOURCE:"98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4",V4:"0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def vec(v):return [float(x) for x in v]
def mat(M):return [vec(r) for r in M]
def signed(a,b,axis):
    a=a.normalized();b=b.normalized();axis=axis.normalized()
    return math.degrees(math.atan2(axis.dot(a.cross(b)),a.dot(b)))
def radial(v,axis):return v-axis*v.dot(axis)
def basis_axial(q,axis):
    q=q.normalized();axis=axis.normalized()
    v=Vector((q.x,q.y,q.z));d=v.dot(axis)
    angle=math.degrees(2*math.atan2(d,q.w))
    return (angle+180)%360-180
assert not REPORT.exists()
for p,digest in pins.items():assert sha(p)==digest

def capture(label,marker_ids=None):
    rig=bpy.data.objects["Shared_Humanoid_CC0_Rig"];W=rig.matrix_world
    pb=rig.pose.bones;db=rig.data.bones
    names=("upperarm_l","lowerarm_l","hand_l")
    S,E,H=[(W@pb[n].matrix).translation.copy() for n in names]
    rest=[(W@db[n].matrix_local).translation.copy() for n in names]
    u=(E-S).normalized();v=(H-E).normalized()
    ru=(rest[1]-rest[0]).normalized();rv=(rest[2]-rest[1]).normalized()
    Rupper=(W@pb[names[0]].matrix).to_3x3().normalized()
    Rlower=(W@pb[names[1]].matrix).to_3x3().normalized()
    Ru_rest=(W@db[names[0]].matrix_local).to_3x3().normalized()
    Rl_rest=(W@db[names[1]].matrix_local).to_3x3().normalized()
    native_transverse=radial(Vector((0,0,1)),ru).normalized()
    native_hinge=(Rupper@Ru_rest.inverted()@native_transverse).normalized()
    child_axis_local=(Rl_rest.inverted()@rv).normalized()
    axial=basis_axial(pb[names[1]].matrix_basis.to_quaternion(),child_axis_local)
    zero_rotation=Rlower@Matrix.Rotation(math.radians(-axial),3,child_axis_local)
    geometric_inside=radial(-u,v).normalized()
    rest_inside=radial(-ru,rv).normalized()
    geometric_cross=u.cross(v).normalized()
    skin=bpy.data.objects["Male_Peasant_Arms"]
    groups={g.name:g.index for g in skin.vertex_groups}
    ids={n:groups[n] for n in names[:2]}
    eo=skin.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
    try:
        bind_world=[skin.matrix_world@p.co for p in skin.data.vertices]
        actual=[eo.matrix_world@p.co for p in me.vertices]
        band=[]
        candidates=[]
        for vertex,point in zip(skin.data.vertices,bind_world):
            wt={g.group:g.weight for g in vertex.groups}
            wu=wt.get(ids[names[0]],0);wl=wt.get(ids[names[1]],0)
            delta=point-rest[1];station=delta.dot(rv);r=radial(delta,rv)
            if wu+wl>.8 and delta.length<.08:
                if r.length>1e-6:
                    score=r.normalized().dot(rest_inside)
                    band.append((vertex.index,wu,wl,station,r.length,score))
                    if wl>.85 and .005<station<.050:
                        candidates.append((score,vertex.index))
        if marker_ids is None:
            assert candidates,"Nonempty distal rest-elbow marker ring required"
            candidates.sort()
            marker_ids=[i for _,i in candidates[:3]]+[i for _,i in candidates[-3:]]
        witnesses=[]
        for i in marker_ids:
            point=bind_world[i];delta=point-rest[1]
            local_radial=Rl_rest.inverted()@radial(delta,rv)
            transported=radial(Rlower@local_radial,v).normalized()
            zero_transport=radial(zero_rotation@local_radial,v).normalized()
            actual_radial=radial(actual[i]-E,v)
            if actual_radial.length>1e-8:actual_radial.normalize()
            weights={g.group:g.weight for g in skin.data.vertices[i].groups}
            witnesses.append({"original_vertex_id":i,"rest_world_m":vec(point),"evaluated_world_m":vec(actual[i]),
                "upperarm_weight":weights.get(ids[names[0]],0),"lowerarm_weight":weights.get(ids[names[1]],0),
                "rest_forearm_radial_local":vec(local_radial),
                "rest_inside_proxy_dot":radial(delta,rv).normalized().dot(rest_inside),
                "posed_geometric_inside_dot_evaluated_marker":actual_radial.dot(geometric_inside),
                "posed_geometric_inside_dot_lower_attached_marker":transported.dot(geometric_inside),
                "native_zero_twist_to_lower_attached_marker_angle_deg":signed(zero_transport,transported,v),
                "lower_attached_marker_to_actual_skin_radial_deg":signed(transported,actual_radial,v),
                "zero_twist_radial_world":vec(zero_transport),"lower_attached_radial_world":vec(transported),
                "actual_radial_world":vec(actual_radial)})
        band_witnesses=[]
        for i,wu,wl,station,radius,score in band:
            r=radial(actual[i]-E,v)
            band_witnesses.append({"id":i,"upper_weight":wu,"lower_weight":wl,"rest_station":station,
                "rest_radius":radius,"rest_inside_proxy_dot":score,
                "actual_inside_proxy_dot":r.normalized().dot(geometric_inside) if r.length>1e-8 else None})
    finally:eo.to_mesh_clear()
    result={"label":label,"S_world_m":vec(S),"E_world_m":vec(E),"W_world_m":vec(H),
        "geometric_unsigned_flex_deg":math.degrees(u.angle(v)),
        "geometric_signed_about_negative_native_hinge_deg":signed(u,v,-native_hinge),
        "upper_cross_lower_dot_native_hinge":geometric_cross.dot(native_hinge),
        "native_lowerarm_basis_axial_about_rest_child_axis_deg":axial,
        "rest_upper_to_forearm_angle_deg":math.degrees(ru.angle(rv)),
        "rest_forearm_axis_in_native_lowerarm_frame":vec(child_axis_local),
        "rest_upper_axis":vec(ru),"rest_forearm_axis":vec(rv),"native_hinge_axis_world":vec(native_hinge),
        "native_lowerarm_world":mat(W@pb["lowerarm_l"].matrix),
        "posed_geometric_inside_world":vec(geometric_inside),"rest_geometric_inside_proxy_world":vec(rest_inside),
        "elbow_band_count":len(band),"rest_elbow_distal_marker_candidates":len(candidates),
        "selected_marker_ids":marker_ids,"skin_marker_witnesses":witnesses,"band_witnesses":band_witnesses,
        "skin_armature_modifier":[{"name":m.name,"type":m.type,"preserve_volume":m.use_deform_preserve_volume} for m in skin.modifiers if m.type=="ARMATURE"]}
    return result,marker_ids

bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.view_layer.update()
source,ids=capture("untouched_p14")
bpy.ops.wm.open_mainfile(filepath=str(V4));bpy.context.view_layer.update()
candidate,_=capture("immutable_v4",ids)
comparison={"same_native_geometric_bend_hemisphere":source["geometric_signed_about_negative_native_hinge_deg"]*candidate["geometric_signed_about_negative_native_hinge_deg"]>0,
    "lowerarm_native_axial_delta_deg":candidate["native_lowerarm_basis_axial_about_rest_child_axis_deg"]-source["native_lowerarm_basis_axial_about_rest_child_axis_deg"],
    "source_geometric_flex_deg":source["geometric_unsigned_flex_deg"],"v4_geometric_flex_deg":candidate["geometric_unsigned_flex_deg"],
    "source_geometric_signed_deg":source["geometric_signed_about_negative_native_hinge_deg"],"v4_geometric_signed_deg":candidate["geometric_signed_about_negative_native_hinge_deg"]}
result={"schema":"hoplite_r34_independent_native_elbow_skin_geometry/1","scope":"Read-only native bone/rest mesh and evaluated skin comparison; no guard, fit, pose edits, sweep, waiver or scene save.",
    "source":source,"v4":candidate,"comparison":comparison,
    "inputs":[{"path":p.relative_to(REPO).as_posix(),"sha256":sha(p)} for p in pins],
    "interpretation":["Geometric flex compares shoulder-to-elbow and elbow-to-wrist directions; transported rest forearm is not a zero-flex reference because native rest upper/forearm angle is nonzero.",
    "Same sign of native transverse hinge versus upper/lower cross excludes a reversed native hinge hemisphere in these two saved poses.",
    "Each native lowerarm-attached cross-section witness rotates by the measured axial angle relative to its untwisted frame. Mixed upper/lower weights can shear the visible elbow skin.",
    "Rest-inside and outside are geometry proxies selected from fixed vertex identities. They are not clinically labeled olecranon or elbow-crease landmarks; visible crook diagnosis still requires pixels."]}
for p,digest in pins.items():assert sha(p)==digest
REPORT.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print("INDEPENDENT_HINGE_SKIN",json.dumps({"report":str(REPORT),"comparison":comparison,
    "source_axial":source["native_lowerarm_basis_axial_about_rest_child_axis_deg"],
    "v4_axial":candidate["native_lowerarm_basis_axial_about_rest_child_axis_deg"],
    "rest_bind_angle":source["rest_upper_to_forearm_angle_deg"],"markers":ids}),flush=True)

