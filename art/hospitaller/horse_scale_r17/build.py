"""Uniform mount enlargement about the actual floor and saddle projection."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'));sys.path.insert(1,str(here.parent/'cosmetics_r12'));sys.path.insert(2,str(here.parent/'mounted_barding_r8'))
import fit
import selection
import tack
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2]);out.mkdir(parents=True,exist_ok=False)
cfg=json.loads((here/'settings.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==cfg['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
selection.select(scene,'hospitaller','white_on_team','heater','gold',True);fit.update()
rig=bpy.data.objects['Templar'];horse=bpy.data.objects[cfg['horse']];saddle=bpy.data.objects[cfg['saddle']]
hp,hf=fit.evaluated(horse);sp,sf=fit.evaluated(saddle)
hip=fit.position(rig,rig.pose.bones['mixamorig:Hips'])
seat=fit.tree(sp,sf).ray_cast(hip+Vector((0,0,1)),Vector((0,0,-1)),2)[0]
assert seat is not None
floor=min(p.z for p in hp);pivot=Vector((seat.x,seat.y,floor));factor=cfg['horse_uniform_scale']
bank=json.loads(scene['r12_bank']);body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
bp,bf,body_ids=fit.body_regions(body)
leg_source={}
for side,sign in (('Right',-1),('Left',1)):
    foot=rig.pose.bones['mixamorig:'+side+'Foot'];ankle=fit.position(rig,foot)
    points=[bp[i] for i in body_ids['legs'] if bp[i].x*sign>0];assert len(points)>100
    boot_floor=min(p.z for p in points);low=[p for p in points if p.z<boot_floor+.030]
    center=sum(low,Vector())/len(low)
    leg_source[side]=dict(ankle=ankle,boot_offset=center-ankle,floor_offset=boot_floor-ankle.z,
        foot_q=fit.world(rig,foot).to_quaternion(),knee=fit.position(rig,rig.pose.bones['mixamorig:'+side+'Leg']),sign=sign)
assert 1<factor<1.3
scale=Matrix.Translation(pivot)@Matrix.Scale(factor,4)@Matrix.Translation(-pivot)
delta=scale@seat-seat;transport=Matrix.Translation(delta)
mount={bpy.data.objects[n] for n in cfg['mount_objects']};root=bpy.data.objects[cfg['rider_root']]
worlds={o.name:o.matrix_world.copy() for o in scene.objects}
roots=[o for o in mount if o.parent not in mount]
for obj in roots:
    obj.matrix_world=scale@worlds[obj.name]
root.matrix_world=transport@worlds[root.name];fit.update()
unparented_rider=[]
for name in set(bank['shields'].values()):
    obj=bpy.data.objects[name];parent=obj
    while parent and parent!=root:
        parent=parent.parent
    if parent is None:
        obj.matrix_world=transport@worlds[name];unparented_rider.append(name)
fit.update()
iron=bpy.data.objects['Crusader R9 | quarter-turned stirrup irons'];ip,iff=fit.evaluated(iron)
parts={p['id']:p for p in tack.parts(iron)};legs={}
for side,part_id in (('Right',3226),('Left',3412)):
    data=leg_source[side];part=parts[part_id];assert part['vertices']==186
    points=[ip[i] for i in part['indices']];iron_floor=min(p.z for p in points)
    low=[p for p in points if p.z<iron_floor+.016*factor];assert len(low)>40
    center=sum(low,Vector())/len(low)
    target=Vector((center.x-data['boot_offset'].x,center.y-data['boot_offset'].y,
                   iron_floor+cfg['boot_iron_floor_clearance_m']-data['floor_offset']))
    guide=scale@data['knee'];guide.x+=data['sign']*cfg['knee_outward_guide_m']
    legs[side]=fit.limb(rig,side,'leg',target,guide,foot_q=data['foot_q'])
assert body.data.shape_keys is None
basis=body.shape_key_add(name='Basis')
cloth_key=body.shape_key_add(name='R17 | preserve approved seated cloth')
cloth=body_ids['outer_skirt']|body_ids['mail_skirt']
# Compensate skinning, then lift side hems clear of the wider seat without flaring.
cp,cf,ci=fit.body_regions(body);targets=[p.copy() for p in cp]
for i in cloth:
    target=bp[i]+delta
    t=max(0,min(1,(abs(bp[i].x)-.28)/.13));side=t*t*(3-2*t)
    fade=max(0,min(1,(1.50-bp[i].z)/(1.50-.974)))
    target.z+=.16*side*fade
    targets[i]=target
contact_fit={}
for region in ('mail_skirt','outer_skirt'):
    contact_fit[region+'/legs']=fit.clear_surface(targets,cf[region],cp,cf['legs'],Vector((0,-1,0)),step=.001,iterations=100)
    assert contact_fit[region+'/legs']['after']==0,contact_fit
contact_fit['outer_skirt/mail_skirt']=fit.clear_surface(targets,cf['outer_skirt'],targets,cf['mail_skirt'],Vector((0,-1,0)),step=.001,iterations=100)
assert contact_fit['outer_skirt/mail_skirt']['after']==0,contact_fit
assert not fit.crossings(targets,cf['outer_skirt'],cp,cf['legs'])
cloth_depth_move=max(abs(targets[i].y-(bp[i].y+delta.y)) for i in cloth)
assert cloth_depth_move<=.10,cloth_depth_move
for i in cloth:
    cloth_key.data[i].co=fit.skin_matrix(body,rig,body.data.vertices[i]).inverted()@targets[i]
cloth_key.value=1
body.data.update();fit.update()
cp,cf,ci=fit.body_regions(body)
cloth_error=max((cp[i]-targets[i]).length for i in cloth)
assert cloth_error<2e-5,cloth_error
scene['r17_scale']=json.dumps(dict(factor=factor,pivot=list(pivot),rider_translation=list(delta),
    mount_objects=cfg['mount_objects'],mount_roots=[o.name for o in roots],unparented_rider=unparented_rider))
candidate=out/'crusader_larger_horse_r17.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
report=dict(state='PROPOSED',source_sha256=sha(source),candidate_sha256=sha(candidate),settings_sha256=sha(here/'settings.json'),
    uniform_horse_scale=factor,scale_pivot=list(pivot),source_saddle_seat=list(seat),source_hip=list(hip),
    rider_translation=list(delta),mount_objects=len(mount),mount_roots=[o.name for o in roots],
    rider_size_upper_pose_materials='unchanged; fresh-open validation pending',unparented_rider=unparented_rider,leg_fit=legs,
    static_cloth_shape_key=cloth_key.name,cloth_vertices=len(cloth),cloth_target_error_m=cloth_error,
    side_hem_lift_limit_m=.16,cloth_maximum_lift_m=max(targets[i].z-(bp[i].z+delta.z) for i in cloth),
    cloth_contact_fit=contact_fit,cloth_maximum_local_depth_move_m=cloth_depth_move,
    inherited_hoof_floor_m=floor,scope='Uniform mount scale, seated root lift, fixed-length leg fit and reversible static cloth skinning compensation; mesh Basis and materials unchanged; not a motion bake or install.')
(out/'build_receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
