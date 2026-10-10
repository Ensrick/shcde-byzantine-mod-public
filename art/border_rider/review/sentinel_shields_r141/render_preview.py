"""Seven real Sentinel paints on the current equipped Border Rider, native Cycles."""
import bpy,sys,json,math,hashlib,time
from pathlib import Path
import numpy as np
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import material_variants as variants,render_sprites as rs,gear_kit as gk
sha=variants.sha;digest=variants.digest
def positions(values):
    a=np.empty(len(values)*3,dtype='<f4');values.foreach_get('co',a)
    return hashlib.sha256(a.tobytes()).hexdigest()
bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_text(encoding='utf-8'))
action=next(x for x in bank['actions'] if x['id']=='spear_relaxed')
source=R/action['candidate'];assert sha(source)==action['candidate_sha256']
registry=json.loads((R/variants.REGISTRY).read_text(encoding='utf-8'))
assert [x['number'] for x in registry['patterns']]==list(range(1,8))
bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene
sc.frame_set(int(action['source_phases'][0]));bpy.context.view_layer.update()
board=bpy.data.objects[variants.DISPLAY_BOARD];assert not board.hide_render
native_meshes=[o for o in sc.objects if o.type=='MESH']
def protected():
    return {o.name:digest({'positions':positions(o.data.vertices),
        'topology':variants.topology(o.data),
        'uvs':[(u.name,variants.uv_values(u),u.active_render) for u in o.data.uv_layers],
        'weights':[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices],
        'keys':[(k.name,positions(k.data)) for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [],
        'world':list(map(list,o.matrix_world)),'hidden':o.hide_render,'visible_camera':o.visible_camera}) for o in native_meshes}
before=protected();slots={o.name:tuple(o.data.materials) for o in native_meshes}
rigs={o.name:[(b.name,list(map(list,b.matrix_basis))) for b in o.pose.bones] for o in sc.objects if o.type=='ARMATURE'}
original_team=tuple(board.data.materials[2].node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value)
render_layers=[u for u in board.data.uv_layers if u.active_render]
assert len(render_layers)==1,'Expected exactly one original render UV'
original_render_uv=render_layers[0].name
faces=[p for p in board.data.polygons if p.material_index==2]
assert len(faces)==178 and sum(p.area for p in faces)>0
centre=sum(((board.matrix_world@p.center)*p.area for p in faces),Vector())/sum(p.area for p in faces)
normal=(board.matrix_world.to_3x3()@sum((p.normal*p.area for p in faces),Vector())).normalized()
cfg=bank['config'];rs.setup_render(cfg,64);rs.setup_lights(cfg,cfg['lighting']['preset'])
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
assert any(d.type=='OPTIX' for d in prefs.devices)
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.render.threads=2
cam=gk.ensure_camera('R141_Sentinel_Shield_Review');frames=O/'frames';frames.mkdir(exist_ok=True)
records=[];reports=[];started=time.time()
for row in registry['patterns']:
    original,copied,mat,report=variants.apply(R,board,row,original_team)
    a=math.radians(-125);e=math.radians(30)
    gk.aim_camera(cam,Vector((0,0,1.65)),Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),-math.sin(e))),5.3)
    dest=frames/(row['key']+'_rider_red.png');gk.render_png(cam,dest,(800,800))
    records.append({'pattern':row['key'],'view':'rider_red','file':dest.relative_to(O).as_posix(),'sha256':sha(dest)})
    # Inspect the existing mounted shield front without moving it or displaying
    # competing geometry in this material detail. Other parts still cast shadows.
    visibility={o.name:o.visible_camera for o in native_meshes}
    shield_names={'BR_R89_Display_R133_VikingShieldHandle',variants.DISPLAY_BOARD,'BR_R89_Display_R133_VikingShielRIm'}
    for o in native_meshes:
        if o.name not in shield_names:o.visible_camera=False
    gk.aim_camera(cam,centre,-normal,.72)
    for tint,rgba in [('red',original_team),('blue',(.045*.67,.16*.67,.63*.67,1))]:
        mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value=rgba
        dest=frames/(row['key']+'_shield_'+tint+'.png');gk.render_png(cam,dest,(520,520))
        records.append({'pattern':row['key'],'view':'shield_'+tint,'file':dest.relative_to(O).as_posix(),'sha256':sha(dest)})
    for o in native_meshes:o.visible_camera=visibility[o.name]
    variants.restore(board,original,copied,mat)
    assert protected()==before,'Original geometry, pose, surface UV or visibility changed'
    assert all(tuple(o.data.materials)==slots[o.name] for o in native_meshes)
    assert rigs=={o.name:[(b.name,list(map(list,b.matrix_basis))) for b in o.pose.bones] for o in sc.objects if o.type=='ARMATURE'}
    assert sha(source)==action['candidate_sha256']
    reports.append(report)
    print('## R141',row['number'],row['key'],'current rider/red+blue shield complete',round(time.time()-started,1),'s',flush=True)
assert all(sha(R/'art/sentinel'/x['candidate'])==x['candidate_sha256'] for x in registry['patterns'])
manifest={'schema':'border-rider-current-seven-shield-review/1','source':action['candidate'],'source_sha256':action['candidate_sha256'],
    'action':action['id'],'frame':action['source_phases'][0],'registry':variants.REGISTRY,'registry_sha256':sha(R/variants.REGISTRY),
    'recipes':{p.name:sha(p) for p in [Path(__file__),Path(variants.__file__)]},
    'patterns':reports,'frames':records,'protected_meshes':len(before),'protected_rigs':len(rigs),'protected_state_sha256':digest(before),
    'original_team_rgba':original_team,'lighting':cfg['lighting']['preset'],'render_samples':64,
    'rider_camera':{'azimuth':-125,'elevation':30,'ortho_scale':5.3,'target':[0,0,1.65]},
    'detail_camera':{'centre':list(centre),'outward_normal':list(normal),'ortho_scale':.72},
    'original_render_uv':original_render_uv,'original_source_scene_and_all_donors_unchanged':True,
    'all_original_geometry_uvs_pose_gear_and_materials_restored':True,
    'scope':'Static native paint variants only; current mounted geometry, hands, shield fit, horse and action unchanged.',
    'author_review':'pending','installed':False,'animation_transition':'Tracked separately in spear_movement_transition_r142/BRIEF.md; not changed here.'}
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print('## R141 COMPLETE',len(records),'native previews; no sprites/runtime/game changes',flush=True)
