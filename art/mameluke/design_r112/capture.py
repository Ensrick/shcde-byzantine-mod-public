"""Evaluate the original complete approved R58 bow callback, never save its inputs."""
from pathlib import Path
import sys,json,hashlib,types
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112')
reference=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend')
# The original source fist validator deliberately requires its unmodified input
# scene at startup. A factory-only launch is rejected (capture1, preserved).
bpy.ops.wm.open_mainfile(filepath=str(reference))
assert Path(bpy.data.filepath).resolve()==reference.resolve()
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(n,z):(H/n).write_text(json.dumps(z,indent=2)+'\n')
src=H.parent/'design_r57/scene.py';code=src.read_text()
mod=types.ModuleType('scene');mod.__file__=str(src);exec(compile(code,str(src),'exec'),mod.__dict__)
sys.modules['scene']=mod
src=H.parent/'design_r58/review.py';code=src.read_text().split('# Prove the fast path against the original full solver before adjusting gear.')[0]
needle="x=scene.build(receipt_path=H/'setup_receipt.json')";assert code.count(needle)==1
code=code.replace(needle,f"x=scene.build(receipt_path=Path({str(H/'source_setup_receipt.json')!r}))")
env={'__file__':str(src),'__name__':'r112_original_approved_bow'}
write('capture_recipe.json',{'original_recipe':str(src),'original_sha256':sha(src),'compiled_prefix_sha256':hashlib.sha256(code.encode()).hexdigest(),'scope':'Original whole-pose continuous source callback and cache replay, isolated output receipt. No source saves or new motion.'})
exec(compile(code,str(src),'exec'),env)
x=env['x'];rig=env['rig'];horse=x['m']['horse'];g=x['g'];s=x['s'];names=list(rig.pose.bones.keys());horse_names=list(horse.pose.bones.keys())
assert len(names)==65
rows={}
mesh_names=[];all_gear=None
for mode in ['stationary','riding']:
    for aim,(name,*_) in enumerate(x['bank'].AIMS[:1]):
        key=mode+'_'+name;path=O/(key+'_source.npz');assert not path.exists()
        data={n:[] for n in ['basis','posed','horse_basis','horse_world','bow_world','bow_vertices','string_vertices','arrow_world','arrow_visible','seat','patch']}
        indices=sorted(set(range(0,121,3))|{25,55,62,70,119})
        env['pose'](aim,0,mode)
        def on_rider(ob):
            p=ob.parent
            while p:
                if p==rig:return True
                p=p.parent
            return any(md.type=='ARMATURE' and md.object==rig for md in ob.modifiers)
        gear=[ob for ob in bpy.context.scene.objects if ob.type=='MESH' and not ob.hide_render and not on_rider(ob) and ob.name not in [env['lance'].name,env['shield'].name,'Mameluke_Original_Round_VikingShieldHandle_R16',s['flex'].obj.name,s['flex'].string.name,s['arrow'].name]]
        assert len(gear)>15
        for j,ob in enumerate(gear):data['gear_'+str(j)]=[]
        strings={}
        for sample,i in enumerate(indices):
            env['pose'](aim,i,mode)
            bow=s['flex'].obj;string=s['flex'].string;arrow=s['arrow']
            for k,v in [('basis',[b.matrix_basis for b in rig.pose.bones]),('posed',[b.matrix for b in rig.pose.bones]),('horse_basis',[b.matrix_basis for b in horse.pose.bones]),('horse_world',horse.matrix_world),('bow_world',bow.matrix_world),('bow_vertices',g['surface'](bow)[0]),('arrow_world',arrow.matrix_world),('arrow_visible',not arrow.hide_render),('seat',horse.matrix_world@horse.pose.bones['Torso2'].matrix),('patch',g['surface'](x['patch'])[0])]:data[k].append(np.asarray(v))
            sv,st=g['surface'](string);strings['string_vertices_'+str(sample)]=sv;strings['string_triangles_'+str(sample)]=np.asarray(st,np.int32)
            for j,ob in enumerate(gear):data['gear_'+str(j)].append(g['surface'](ob)[0])
            if i%30==0:print('## original bow capture',key,i,flush=True)
        del data['string_vertices']
        shapes={k:sorted(set(a.shape for a in values)) for k,values in data.items()};assert all(len(v)==1 for v in shapes.values()),shapes
        np.savez_compressed(path,indices=np.array(indices),names=np.array(names),horse_names=np.array(horse_names),gear_names=np.array([ob.name for ob in gear]),**strings,**{k:np.array(v,dtype=np.float32 if k not in ['arrow_visible'] else bool) for k,v in data.items()})
        rows[key]={'cache':str(path),'sha256':sha(path),'samples':len(indices),'source_fps':30,'preview_fps':10,'duration_seconds':4,'indices':indices,'aim':name,'mode':mode,'gear':[ob.name for ob in gear],'shapes':shapes}
        write('capture_progress.json',rows)
    # Freeze this mode's original visible assembly and exact deformed bow topology.
    env['pose'](0,0,mode)
    p=O/('Original_'+mode+'_Bow_Setup.blend');assert not p.exists()
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
    rows[mode+'_setup']={'scene':str(p),'sha256':sha(p),'rider':rig.name,'bow':s['flex'].obj.name,'string':s['flex'].string.name,'arrow':s['arrow'].name,'visible':[o.name for o in bpy.context.scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render]}
    write('capture_progress.json',rows)
write('capture_receipt.json',rows)
