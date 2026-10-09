"""Small review batch: two original-proportion crosses and gold Chi-Rho."""
import bpy,hashlib,json,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];O=Path('C:/CodexArtReviews/vanguard-r127');V=O/'review';V.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import adapter,gear_kit as gk,render_sprites as rs,anim_cookbook as ac,common as checks
import numpy as np
g=json.loads((H.parent/'appearance_r125/scene_inventory.json').read_text())['source'];p=Path(g['scene']);assert checks.sha(p)==g['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene
action=bpy.data.actions[g['action']];rig=next(o for o in scene.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action==action)
ac.play(rig,action);scene.frame_set(1);bpy.context.view_layer.update()
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset'])
scene.render.threads=2;scene.render.use_motion_blur=False;scene.cycles.device='GPU'
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='CUDA';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='CUDA'
assert any(d.use for d in prefs.devices),'CUDA unavailable'
bpy.data.objects['Ground'].hide_render=True;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
meshes=[o for o in scene.objects if o.type=='MESH'];rigs=[o for o in scene.objects if o.type=='ARMATURE']
protected={o.name:checks.mesh_hash(o) for o in meshes};bones={o.name:checks.rig_hash(o) for o in rigs}
indices={o.data:[f.material_index for f in o.data.polygons] for o in meshes};materials={m.name:checks.material_hash(m) for m in bpy.data.materials}
rows=json.loads((H/'artwork_manifest.json').read_text());change=adapter.install(rows[0]);shield=bpy.data.objects[adapter.TARGET]
# Test the original directional bitmap against the actual face silhouette.
# Component scale is uniform; resizing/recentering must avoid shape clipping.
chi=next(r for r in rows if r['key']=='chi_rho_gold')
img=bpy.data.images.load(str(adapter.original.artwork_path(chi)),check_existing=False)
pixels=np.empty(len(img.pixels),dtype=np.float32);img.pixels.foreach_get(pixels);pixels=pixels.reshape(img.size[1],img.size[0],4)
edges=[(shield.data.vertices[a].co,shield.data.vertices[b].co) for f in shield.data.polygons if f.material_index==1 for a,b in zip(f.vertices,list(f.vertices[1:])+[f.vertices[0]])]
def fit(size,center,margin):
    outside=0;samples=0;minimum=1
    for iy in range(0,img.size[1],4):
        ix=np.flatnonzero(pixels[iy,:,1]>.055)
        if not len(ix):continue
        z=((iy+.5)/img.size[1]-.5)*size+center
        bounds=[a.x+(b.x-a.x)*(z-a.z)/(b.z-a.z) for a,b in edges if abs(b.z-a.z)>1e-9 and 0<=(z-a.z)/(b.z-a.z)<=1]
        samples+=2
        if not bounds:outside+=2;continue
        x1=(.5-(ix[-1]+.5)/img.size[0])*size;x2=(.5-(ix[0]+.5)/img.size[0])*size
        clearance=min(x1-min(bounds),max(bounds)-x2);minimum=min(minimum,clearance)
        outside+=int(x1<min(bounds)+margin)+int(x2>max(bounds)-margin)
    return {'size':size,'center_z':center,'margin':margin,'boundary_samples':samples,'outside':outside,'minimum_clearance':minimum}
fit_old=fit(.7,-.18,0);fit_new=fit(adapter.CHI_SIZE,adapter.CHI_CENTER_Z,.008)
assert fit_new['boundary_samples']>0 and fit_new['outside']==0,fit_new
def counts():
    data=shield.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    values={i:sum(f.material_index==i for f in data.polygons) for i in range(len(data.materials))}
    shield.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear();return values
tests=[]
for row in rows:
    adapter.set_pattern(row);count=counts();assert (count[0]>0)==row['keep_boss']
    assert count[1]==512 and count[2]==224 and count[3]==1056 and count[4]==154 and count[5]==844,count
    tests.append({'pattern':row['key'],'boss_expected':row['keep_boss'],'boss_faces':count[0],'other_shield_material_face_counts':count})
assert all([f.material_index for f in data.polygons]==old for data,old in indices.items())
assert all(checks.mesh_hash(o)==protected[o.name] for o in meshes if o.data.name not in change['shield_meshes'])
assert all(checks.rig_hash(o)==bones[o.name] for o in rigs)
assert all(checks.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
visible=[o for o in meshes if not o.hide_render];hidden={o:o.hide_render for o in meshes}
cam=gk.ensure_camera('Vanguard_R127_FixedReview');frames=[]
def render(key,kind,res):
    path=V/(key+'_'+kind+'.png');gk.render_png(cam,path,res);frames.append({'key':key,'view':kind,'path':str(path),'sha256':checks.sha(path)})
for key in ['cross_bs_gold','four_discs_gold']:
    row=next(r for r in rows if r['key']==key);adapter.set_pattern(row);adapter.set_team((.80,.109,.219))
    for ob,state in hidden.items():ob.hide_render=state
    gk.aim_camera(cam,Vector((0,0,1.05)),(.28,1,-.32),2.72);render(key,'body',(600,700))
    for ob in meshes:ob.hide_render=ob!=shield
    center=shield.matrix_world@Vector((0,0,-.23));normal=shield.matrix_world.to_3x3().inverted().transposed()@Vector((0,1,0))
    gk.aim_camera(cam,center,-normal,1.40);render(key,'shield',(400,840))
for ob,state in hidden.items():ob.hide_render=state
saved=adapter.apply_mask(visible);assert all([f.material_index for f in data.polygons]==old for data,old in indices.items());adapter.restore_mask(saved)
assert checks.sha(p)==g['sha256']
out={'state':'PROPOSED small 3D review, not exported/installed','source':g,'change':change,'chi_rho_face_fit':{'original_uniform_placement':fit_old,'candidate':fit_new,'finding':'Original size already fits; presumed clipping disproved by actual face-boundary check. Preserve size/position, correct outward-facing orientation only.'},'cross_projections':{r['key']:adapter.projection(r) for r in rows if r['key'] in ['cross_bs_gold','four_discs_gold']},'boss_tests':tests,'body_geometry_rigs_original_materials_original_indices_preserved':True,'mask_index_roundtrip':'pass','images':frames,'limits':'Saved rest pose with source skinning/geometry unchanged. Geometry-nodes boss filtering checked for all9 retained patterns; no complete animation bank or live palette acceptance.'}
(O/'review_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print('R127 CROSS REVIEW COMPLETE',flush=True)
