"""Actual lamellar vs scale. Same lights, camera, frame, no pixel recoloring."""
from pathlib import Path
import json,sys,bpy,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r93'),str(H.parent/'design_r89')]
import fit,palettes,bow_scope
sys.path.insert(0,str(fit.old.R/'art/shared_gear/recurve_bow'))
import recurve_bow as bow
S=json.loads((H/'scene_receipt_v2.json').read_text())
A=json.loads((H/'lamellar_source_audit.json').read_text())
SOURCE={row['key']:row for row in A['sources']}
CFG=fit.old.R/'art/hoplite/sprites/sprite_config.json'
CONFIG_SHA='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
BS=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text())
assert fit.g.sha(CFG)==CONFIG_SHA
assert fit.g.sha(bow.MODEL_BLEND)==BS['private_bow_source_sha256']
assert fit.g.sha(bow.MODEL_DATA)==BS['private_bow_data_sha256']

def opened(path,digest):
    assert fit.g.sha(path)==digest
    bpy.ops.wm.open_mainfile(filepath=path);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()

def detail_bow():
    obj=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow']
    state=bow_scope.begin(obj);bow.use_model(obj,'bow','cavalry');bow_scope.capture(state)
    bpy.context.view_layer.update();return obj,state

def points():
    whole=np.array([tuple(p) for o in bpy.context.scene.objects
        if o.type in ['MESH','CURVE'] and not o.hide_render for p in fit.face_points(o)])
    torso=fit.TORSO if fit.TORSO in bpy.data.objects else 'Mameluke_Dark_Metal_Lamellar_R8'
    names=[fit.HEAD,torso,fit.HELMET,fit.WRAP,'CC0_Eyes','CC0_Eyebrows',
        'Mameluke_CC0_Black_Beard_R11','Mameluke_Seljuk_Eagle_Shield_R28']
    upper=np.array([tuple(p) for name in names for p in fit.face_points(bpy.data.objects[name])])
    return whole,upper

def framed(camera,pts,direction,padding=.08):
    target=Vector(tuple((pts.min(0)+pts.max(0))/2))
    fit.old.gk.aim_camera(camera,target,direction,1.);bpy.context.view_layer.update()
    inv=np.array(camera.matrix_world.inverted());local=pts@inv[:3,:3].T+inv[:3,3]
    low,high=local[:,:2].min(0),local[:,:2].max(0);center=(low+high)/2
    target+=camera.matrix_world.to_3x3().col[0]*float(center[0])+camera.matrix_world.to_3x3().col[1]*float(center[1])
    ortho=float(max(high-low)/(1-2*padding))
    fit.old.gk.aim_camera(camera,target,direction,ortho);bpy.context.view_layer.update()
    assert camera.data.type=='ORTHO' and camera.data.shift_x==0 and camera.data.shift_y==0
    inv=np.array(camera.matrix_world.normalized().inverted());local=pts@inv[:3,:3].T+inv[:3,3]
    camera_frame=np.array([tuple(v) for v in camera.data.view_frame(scene=bpy.context.scene)])
    minimum=camera_frame[:,:2].min(0);maximum=camera_frame[:,:2].max(0)
    projected=np.column_stack(((local[:,:2]-minimum)/(maximum-minimum),-local[:,2]))
    # Verify the vectorized orthographic projection against Blender's helper.
    ids=np.linspace(0,len(pts)-1,9,dtype=int)
    reference=np.array([world_to_camera_view(bpy.context.scene,camera,Vector(tuple(pts[i]))) for i in ids])
    diff=np.max(np.abs(projected[ids]-reference),axis=0)
    # Blender helper arithmetic is float32; depth ~30m has 1.9e-6m ULP.
    # Screen coordinates are checked separately from metric camera depth.
    assert diff[:2].max()<2e-6 and diff[2]<2e-5,dict(diff=diff.tolist(),vectorized=projected[ids].tolist(),reference=reference.tolist())
    assert projected[:,:2].min()>padding-1e-5 and projected[:,:2].max()<1-padding+1e-5 and projected[:,2].min()>0
    return dict(direction=list(direction),target=list(target),ortho_m=ortho,
        bounds=[projected[:,:2].min(0).tolist(),projected[:,:2].max(0).tolist()],
        vectorized_vs_blender_max_delta=diff.tolist(),checked_helper_point_count=len(ids))

def start():
    root=Path(S['scene']).parent/'matched_native_v5';assert not root.exists();root.mkdir()
    # Framing union includes both original lamellar and accepted current scale.
    whole=[];upper=[]
    for path,digest in [(S['scene'],S['scene_sha256']),(SOURCE['ruddy_gold']['scene'],SOURCE['ruddy_gold']['sha256'])]:
        opened(path,digest);obj,scope=detail_bow();a,b=points();whole.append(a);upper.append(b)
        assert bow_scope.restore(obj,scope,bow)
    camera=fit.setup_render(12)
    bpy.context.scene.render.resolution_x=bpy.context.scene.render.resolution_y=720
    whole=np.concatenate(whole);upper=np.concatenate(upper)
    frames={v:framed(camera,pts,(-.7,1.,-.18)) for v,pts in [('mounted',whole),('upper',upper)]}
    for v,d in [('front',(0.,1.,-.03)),('side',(1.,0.,-.03)),('back',(0.,-1.,-.03))]:
        frames[v]=framed(camera,whole,d)
    d=(-.7,1.,-float(np.hypot(.7,1.)*np.tan(np.radians(30.))))
    frames['native_density']=framed(camera,whole,d)
    frames['native_density']['ortho_m']=max(frames['native_density']['ortho_m'],384/57.37)
    frames['native_density']['pixel_density_px_per_m']=384/frames['native_density']['ortho_m']
    frames['native_density']['elevation_deg']=30.
    (H/'framing.json').write_text(json.dumps(frames,indent=2))
    return root,frames

def render_set(root,frames,jobs,rows):
    for kind,key,views in jobs:
        row=SOURCE[key] if kind=='lamellar' else S
        opened(row['scene'],row['sha256'] if kind=='lamellar' else row['scene_sha256'])
        if kind=='scale':palettes.apply(S['registry'],key)
        obj,state=detail_bow();camera=fit.setup_render(12)
        for view in views:
            path=root/(kind+'_'+key+'_'+view+'.png');assert not path.exists()
            frame=frames[view];pixels=384 if view=='native_density' else 720
            assert fit.g.sha(CFG)==CONFIG_SHA
            result=fit.render(camera,path,tuple(frame['direction']),frame['ortho_m'],tuple(frame['target']),pixels)
            rows.append(dict(kind=kind,key=key,view=view,pixels=pixels,framing=frame,source_sha256=row.get('sha256',row.get('scene_sha256')),**result))
            (H/'render_progress.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],images=rows),indent=2))
            print('## R96 matched native',kind,key,view,flush=True)
        assert bow_scope.restore(obj,state,bow)
        assert fit.g.sha(row['scene'])==row.get('sha256',row.get('scene_sha256'))

def main():
    root,frames=start();rows=[]
    jobs=[]
    for key in ['ruddy_gold','brass_gold']:
        for kind in ['lamellar','scale']:jobs.append((kind,key,['upper','mounted']))
    render_set(root,frames,jobs,rows)
    (H/'prototype_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],images=rows,
        lighting_config_sha256=CONFIG_SHA,framing=frames,source='Actual ten R41 lamellar files, not palette approximations.',
        same_lighting_camera_resolution=True,owned_bow_cleanup_after_real_render=True,author_review='pending',installed=False),indent=2))
    print('## R96 prototype actual-reference comparisons complete',flush=True)

if __name__=='__main__':main()
