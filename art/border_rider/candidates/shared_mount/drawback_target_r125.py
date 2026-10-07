"""R125 spatial target only: 30 cm more rearward on the current spear axis.

No fitted arm or new animation is claimed. Read exact evaluated shaft geometry
from R124's equipped capture and add diagnostic markers to a disposable scene.
"""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
OUT=R/'art/border_rider/review/drawback_target_r125'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def world(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:return np.array([tuple(ev.matrix_world@v.co) for v in me.vertices])
    finally:ev.to_mesh_clear()

def material(name,color):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=.4;p.inputs['Emission Color'].default_value=(*color,1)
    p.inputs['Emission Strength'].default_value=.25
    return mat

def dot(name,p,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=.035,location=p)
    o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    for face in o.data.polygons:face.use_smooth=True
    return o

def line(name,points,mat,width=.005):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=width;c.bevel_resolution=2
    s=c.splines.new('POLY');s.points.add(len(points)-1)
    for v,p in zip(s.points,points):v.co=(*p,1)
    o=bpy.data.objects.new(name,c);bpy.context.scene.collection.objects.link(o);o.data.materials.append(mat)
    return o

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rec=json.loads((R/'art/border_rider/review/rear_draw_r124/rear_draw_r124_receipt.json').read_text())
    src=R/rec['candidate'];assert sha(src)==rec['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(src))
    # The exact recoil key lies halfway between 30-fps samples7 and8.
    frame=rec['start']+7.5;bpy.context.scene.frame_set(int(frame),subframe=.5)
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render]
    protected={o.name:sha_bytes(world(o).astype('<f4').tobytes()) for o in objects}
    spear=bpy.data.objects['BR_R89_Display_BR_Spear'];co=world(spear)
    native=bpy.data.objects['BR_Spear'];local=np.array([tuple(v.co) for v in native.data.vertices])
    assert len(local)==len(co),'Captured shaft vertex mapping missing'
    z=local[:,2];z0,z1=float(z.min()),float(z.max())
    a=co[np.abs(z-z0)<1e-5].mean(0);b=co[np.abs(z-z1)<1e-5].mean(0)
    axis=Vector(b-a).normalized();scale=np.linalg.norm(b-a)/(z1-z0)
    native_rec=json.loads((R/'art/border_rider/review/rear_draw_r124/build_receipt.json').read_text())
    socket=Matrix(native_rec['socket_hand_local']);mount=Matrix(native_rec['spear_hand_local'])
    grip_z=(socket.translation-mount.translation).dot(socket.to_3x3().col[2].normalized())
    current=Vector(a)+axis*((grip_z-z0)*scale)
    target=current-axis*.30
    assert abs((target-current).cross(axis).length)<1e-6
    assert abs((target-current).length-.30)<1e-6
    amber=material('R125 proposed target amber',(1,.38,.025))
    grey=material('R125 current grip grey',(.65,.7,.76))
    dot('R125_Current_Palm_Marker',current,grey)
    dot('R125_Proposed_Palm_Target_Not_Fitted',target,amber)
    # Offset dimension line leaves the real, unchanged spear visible.
    offset=Vector((-.055,0,.09))
    line('R125_30cm_Dimension',[current+offset,target+offset],amber)
    for p in (current,target):line('R125_Extension_Line',[p,p+offset],amber,.003)
    cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
    rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=gk.ensure_camera('R125_Target_Review')
    views={}
    for view,d in (('side',(1,0,-.06)),('quarter',(1,1,-.10))):
        gk.aim_camera(cam,Vector((-.15,-.24,1.68)),Vector(d),2.8)
        dest=OUT/f'hand_target_{view}.png';gk.render_png(cam,dest,(1000,1000))
        views[dest.name]=sha(dest)
    for o in objects:assert sha_bytes(world(o).astype('<f4').tobytes())==protected[o.name],o.name
    assert sha(src)==rec['candidate_sha256']
    scratch=OUT/'_work';scratch.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(scratch/'Hand_Target_Only_R125.blend'),compress=True)
    result=dict(state='SPATIAL TARGET ONLY',source=src.relative_to(R).as_posix(),source_sha256=rec['candidate_sha256'],
        source_frame=frame,current_hand_world=list(current),proposed_hand_world=list(target),shaft_axis=list(axis),
        proposed_extra_draw_m=.30,target_off_axis_m=(target-current).cross(axis).length,
        protected_visible_meshes=len(protected),protected_pose_geometry_unchanged=True,source_unchanged=True,
        model_or_animation_modified=False,arm_fitted=False,anatomical_reach_verified=False,
        marker_meanings={'amber':'proposed palm position','grey':'current palm position'},media=views,
        render='Cycles16 OPTIX with atlas lights; native pixels',recipe_sha256=sha(__file__),
        author_review='pending target distance review',installed=False)
    (OUT/'target_receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('## R125 hand target',json.dumps({k:result[k] for k in ('current_hand_world','proposed_hand_world','shaft_axis','target_off_axis_m','protected_visible_meshes')}),flush=True)

def sha_bytes(b):return hashlib.sha256(b).hexdigest()
if __name__=='__main__':main()
