"""R112: capture a saved, baked Border Rider action for the cape (no physics).

The bow actions are built in code and captured by mantle_motion_r89.capture().
The cheer (R53), low thrust (R51/R47) and deaths (R56) exist only as saved
scenes with baked actions. This samples such a scene at 30 fps and writes the
same capture scene and receipt that refit_saved_mantle_r89.py loads:
frozen keyed display copies of every render-visible mesh (BR_R89_Display_*,
the R44 live armour aliased to BR_R89_Display_Warrior_Part_Upper), the R60
cape/clasp/closure carried by the chest, the native clock and the planned
equipment colliders. The cape is placed exactly as prepare_capture places it:
chest(t) @ reference^-1 @ settled R60 coordinates, with the reference recorded
from the shot setup by probe_cape_reference_r112.py.

Run on the baked scene with the headless wrapper:
  run_blender.ps1 -Blend <baked.blend> -Script capture_baked_r112.py -ScriptArgs <shot>,<folder>[,<repeats>]
<repeats> plays a short action several times in one cycle (default 1).
"""
import sys,json
from pathlib import Path
from types import SimpleNamespace
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
base=recipe.base;garment=recipe.garment
REF=HERE.parents[1]/'review/cape_baked_r112/cape_reference.json'
ARMOUR_LIVE='Warrior_Part_Upper_R44_Live'
EQUIPMENT=('Kenchoo_Body_CC0_Gaits_PROOF','BR_Quiver','BR_Spear')

def main():
    args=sys.argv[sys.argv.index('--')+1:];shot,folder=args[0],args[1];repeats=int(args[2]) if len(args)>2 else 1
    OUT=HERE.parents[1]/'review'/folder;WORK=OUT/'_work/segmented';WORK.mkdir(parents=True,exist_ok=True)
    recipe.OUT=OUT;recipe.WORK=WORK
    source=Path(bpy.data.filepath);source_sha=recipe.sha(source)
    ref=json.loads(REF.read_text());scene=bpy.context.scene
    rig=bpy.data.objects[ref['rig']];assert rig.name==base.br.RIG
    start,end,fps=scene.frame_start,scene.frame_end,scene.render.fps/scene.render.fps_base
    duration=(end-start)/fps
    # One-shot (R114 deaths, BR_ONE_SHOT_HOLD): every frame once, including the last; one cycle.
    one_shot=bool(int(__import__('os').environ.get('BR_ONE_SHOT_HOLD','0') or 0))
    N=round(duration*30)+1 if one_shot else round(duration*repeats*30);recipe.COUNT=N
    if one_shot:recipe.CYCLES=1
    def source_frame(i):
        if one_shot:return min(start+i/30*fps,end)
        t=(i/30)%duration if i<N else 0.
        return start+t*fps
    def go(frame):scene.frame_set(int(frame),subframe=frame-int(frame))
    go(start)
    objects=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and len(o.data.vertices)>0 and not o.name.startswith('BR_R89_')]
    names={o.name for o in objects}
    for need in (ARMOUR_LIVE,base.warrior.ARMS,*EQUIPMENT):assert need in names,need
    shields=[o for o in objects if 'VikingShiel' in o.name];assert len(shields)==3,[o.name for o in shields]
    states={o.name:[] for o in objects};visibility={o.name:[] for o in objects};chests=[];checks=[]
    lengths={b.name:b.length for b in rig.pose.bones}
    for i in range(N+1):
        frame=source_frame(i);go(frame)
        chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
        if i==N:
            closure=float(np.abs(np.array(chest)-np.array(chests[0])).max());break
        for o in objects:
            co,tr=base.hc.ac.world_mesh(o)
            if states[o.name]:assert co.shape==states[o.name][0].shape,(o.name,co.shape)
            states[o.name].append(co.astype(np.float32));visibility[o.name].append(not o.hide_render)
        chests.append(chest.copy())
        checks.append(dict(time_s=i/30,source_frame=frame,failures=[]))
        if i%30==0:print('## R112 baked capture',shot,i,'of',N,flush=True)
    assert all(abs(b.length-lengths[b.name])<1e-6 for b in rig.pose.bones)
    signature=recipe.motion.c.old.prior.r14.r6.material_signature
    materials={m.name:signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    fake=SimpleNamespace(sc=SimpleNamespace(rig=SimpleNamespace(matrix_world=Matrix.Identity(4))))
    pose=SimpleNamespace(m={'spine_03':Matrix(ref['reference_chest'])})
    cape,clasp,closure_obj,reference,provenance=recipe.append_mantle({'stage':fake,'rest':{'pose':pose}})
    clock=recipe.clock_setup();copies={}
    for obj in objects:
        copy=garment.world_copy(obj)
        copy.name='BR_R89_Display_'+('Warrior_Part_Upper' if obj.name==ARMOUR_LIVE else obj.name);copies[obj.name]=copy
        recipe.keys(copy,states[obj.name],clock)
        for j in range(recipe.CYCLES*N+1):
            copy.hide_render=not visibility[obj.name][j%N];copy.keyframe_insert(data_path='hide_render',frame=recipe.WARM+1+j)
        copy.hide_render=not visibility[obj.name][0];copy.keyframe_insert(data_path='hide_render',frame=1)
        obj.hide_render=True
    for obj in (cape,clasp,closure_obj):
        initial=recipe.coords(obj)
        samples=[np.array([tuple(chest@reference.inverted()@Vector(v)) for v in initial],dtype=np.float32) for chest in chests]
        obj.data.vertices.foreach_set('co',samples[0].ravel());obj.data.update();recipe.keys(obj,samples,clock)
    assert all(signature(bpy.data.materials[name])==value for name,value in materials.items())
    equipment=[bpy.data.objects[n] for n in EQUIPMENT]+shields
    planned=[dict(name=copies[o.name].name,kind='exact animated equipment/horse surface',enabled=False) for o in equipment]
    scene.render.fps=30;scene.render.fps_base=1;scene.frame_start=1;scene.frame_end=recipe.WARM+recipe.CYCLES*N+1;scene.frame_set(1)
    candidate=WORK/(shot+'_capture.blend');bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    result=dict(mode=shot,candidate=str(candidate),candidate_sha256=recipe.sha(candidate),cloth_source=provenance,
        fps=30,checks=checks,colliders=planned,native_capture_samples=N,cycle_samples=N,
        baked_source=dict(path=str(source),sha256=source_sha,rig_action=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None,
            frame_start=start,frame_end=end,fps=fps,duration_s=duration,repeats=repeats),
        loop_closure_chest_max_abs=None if one_shot else closure,one_shot=one_shot,cape_reference=str(REF),armour_alias={ARMOUR_LIVE:'BR_R89_Display_Warrior_Part_Upper'},
        original_rider_motion_unchanged=True,protected_materials_preserved=True,capture_only=True,
        native_cache_baked=False,installed=False,
        note='Baked action sampled at 30 fps; no pose edited. Equipment colliders planned, not enabled.')
    (OUT/(shot+'_capture_receipt.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R112 baked capture saved',shot,N,'samples, closure',round(closure,6),flush=True)

if __name__=='__main__':main()
