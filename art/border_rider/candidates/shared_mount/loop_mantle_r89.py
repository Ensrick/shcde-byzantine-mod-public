"""Explicit 3D loop fit from adjacent physics cycles; retain exact raw cache."""
import json,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
OUT=recipe.OUT;WORK=recipe.WORK;base=recipe.base
# Optional cycle k (1-5) to blend with k-1; None blends the last two (R89/R92).
# R94 standing cape uses 1: probe_loop_cycle_r94.py found later pairs touch the shield.
LOOP_CYCLE=None

def main():
    pre=recipe.SHOT.split('_')[0]
    source_path=OUT/(recipe.SHOT+'_receipt.json');source=json.loads(source_path.read_text())
    assert recipe.sha(bpy.data.filepath)==source['candidate_sha256']
    raw_path=Path(source['native_samples']);assert recipe.sha(raw_path)==source['native_samples_sha256']
    raw=np.load(raw_path)['world'];start,end=source['start'],source['end']
    N=recipe.COUNT=source.get('cycle_samples',recipe.COUNT)
    if LOOP_CYCLE is not None:start=91+N*LOOP_CYCLE;end=start+N
    current=raw[start-1:end];previous=raw[start-N-1:end-N]
    assert current.shape==previous.shape==(N+1,735,3)
    t=np.linspace(0,1,N+1);weight=(t*t*(3-2*t))[:,None,None]
    loop=(current*(1-weight)+previous*weight).astype(np.float32)
    assert np.array_equal(loop[0],loop[-1])
    pin_error=float(np.abs(loop[:,:49]-current[:,:49]).max());assert pin_error<5e-6
    fit_error=np.linalg.norm(loop-current,axis=2)
    npz=WORK/(pre+'_loop_fit.npz');np.savez_compressed(npz,world=loop)
    native=bpy.data.objects['BR_R89_Native_Cloth_Display'];mesh=native.data.copy()
    obj=bpy.data.objects.new('BR_R89_Loop_Fitted_Cloth',mesh);bpy.context.scene.collection.objects.link(obj)
    obj.shape_key_clear();obj.data.vertices.foreach_set('co',loop[0].ravel());obj.data.update()
    for i,row in enumerate(loop):
        key=obj.shape_key_add(name='Basis' if i==0 else f'Loop phase {i:03d}');key.data.foreach_set('co',row.ravel());key.interpolation='KEY_LINEAR'
    obj.data.shape_keys.use_relative=False
    driver=obj.data.shape_keys.driver_add('eval_time').driver
    v=driver.variables.new();v.name='sample';v.type='SINGLE_PROP';v.targets[0].id=bpy.data.objects['BR_R89_Native_Clock'];v.targets[0].data_path='["sample"]'
    driver.expression='sample*10'
    sub=obj.modifiers.new('Native cloth surface subdivision','SUBSURF');sub.levels=sub.render_levels=1
    solid=obj.modifiers.new('Woven cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
    native.hide_render=True
    targets={'armor':bpy.data.objects['BR_R89_Display_Warrior_Part_Upper'],
             'arms':bpy.data.objects['BR_R89_Display_'+base.warrior.ARMS]}
    for key,name in (('horse','Kenchoo_Body_CC0_Gaits_PROOF'),('spear','BR_Spear'),('quiver','BR_Quiver')):
        targets[key]=next(o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_') and o.get('source_object')==name)
    # R89 used the R90 teardrop; R92 keeps the original round shield.
    targets['shield']=next((o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_Cataphract_Variant_Board')),None) \
        or next(o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_') and 'VikingShieldWood' in o.name)
    contacts=[]
    for i in range(N+1):
        bpy.context.scene.frame_set(start+i)
        contacts.append(dict(index=i,triangle_pairs={k:base.bm.crossings([obj],base.bm.tree_of([o])) for k,o in targets.items()}))
    maximum={k:max(r['triangle_pairs'][k] for r in contacts) for k in targets}
    assert all(maximum[k]==0 for k in ('arms','horse','spear','quiver','shield')),maximum
    candidate=WORK/(pre+'_loop_fit.blend');bpy.context.scene.frame_set(start)
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    result={**source,'candidate':str(candidate),'candidate_sha256':recipe.sha(candidate),
        'source_physics_receipt_sha256':recipe.sha(source_path),'source_physics_candidate_sha256':source['candidate_sha256'],
        'source_native_samples':str(raw_path),'source_native_samples_sha256':recipe.sha(raw_path),
        'native_samples':str(npz),'native_samples_sha256':recipe.sha(npz),'start':start,'end':end,
        'loop_cycle':LOOP_CYCLE if LOOP_CYCLE is not None else 'last',
        'exact_native_samples':False,'native_physics_source_preserved':True,'native_cache_baked':True,
        'loop_fitted_in_3d':True,'loop_method':'smoothstep between adjacent same-phase simulated cycles; not sprite interpolation or collision inflation',
        'maximum_loop_fit_m':float(fit_error.max()),'pin_error_m':pin_error,'cloth_loop_seam_m':0,
        'contacts':contacts,'max_contacts':maximum,'frames':{},'loop_native_mesh':obj.name,
        'loop_keys':N+1,'native_frame_count':N+1,'residual_armor_clearance_pending':maximum['armor']>0,
        'author_review':'pending','installed':False}
    (OUT/(pre+'_loop_receipt.json')).write_text(json.dumps(result,indent=2))
    print('## R89 3D cloth loop',result['maximum_loop_fit_m'],maximum,'pin',pin_error,flush=True)
    recipe.render(pre+'_loop',result)

if __name__=='__main__':main()
