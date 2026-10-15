"""Preserve initial pixels/scenes; replace only the four affected display frames."""
from pathlib import Path
import sys,copy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outfit import *
fit=load('r112_boundary_fit',H.parent/'design_r93/fit.py')
rec=json.loads((H/'scale_render_receipt.json').read_text());sources=json.loads((H/'capture_boundary_receipt.json').read_text());selected=copy.deepcopy(rec);out=O/'boundary_fix';out.mkdir(exist_ok=True)
native=[];replaced=[]
for old in rec['native']:
    p=copy.deepcopy(old['setup'])
    if p['mode']!='riding':native.append(old);continue
    assert sha(old['scene'])==old['sha256'];bpy.ops.wm.open_mainfile(filepath=old['scene']);record=sources['riding_forward'];assert sha(record['cache'])==record['sha256']
    with np.load(record['cache']) as d:data={k:d[k] for k in d.files}
    x={k:bpy.data.objects[p[k]] for k in ['rig','bow','string','arrow','lance']};x['gear']=[bpy.data.objects[n] for n in p['gear']];x['neck_offset']=p['neck_offset'];p['cache']=record
    checks=[]
    for i in range(len(record['indices'])):
        check=apply(x,data,i,'lance');check['source_index']=record['indices'][i];check['gear_world_error_m']=max(err(np.array([v.co[:] for v in ob.data.vertices]),data['gear_'+str(j)][i]) for j,ob in enumerate(x['gear']));assert max(v for k,v in check.items() if k!='source_index')<2e-5;checks.append(check)
    p['checks']=checks;p['boundary_fix_receipt_sha256']=sha(H/'boundary_correction.json');apply(x,data,0,'lance');bpy.context.scene['Mameluke_R112_Setup']=json.dumps(p)
    path=out/Path(old['scene']).name;assert not path.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    native.append({'scene':str(path),'sha256':sha(path),'setup':p,'original_native':{'scene':old['scene'],'sha256':old['sha256']}})
    cam=fit.setup_render(4);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for dev in prefs.devices:dev.use=dev.type=='OPTIX'
    s.cycles.device='GPU'
    for row in selected['images']:
        if row['mode']!='riding' or row['source_index']!=72:continue
        assert row['kind']=='loop' and row['view'] in ['quarter','game'];original={'path':row['path'],'sha256':row['sha256']};assert sha(original['path'])==original['sha256']
        apply(x,data,record['indices'].index(72),row['weapon']);camera=row['camera'];fit.old.gk.aim_camera(cam,camera['target'],camera['direction'],camera['ortho'])
        path=out/'frames'/row['id']/Path(row['path']).name;path.parent.mkdir(parents=True,exist_ok=True);assert not path.exists();fit.old.gk.render_png(cam,path,(448,448));row.update(path=str(path),sha256=sha(path),original_boundary_frame=original);replaced.append(row)
    assert sha(old['scene'])==old['sha256']
assert len(replaced)==4
selected['native']=native;selected['boundary_correction_sha256']=sha(H/'boundary_correction.json');selected['replaced_frames']=4;selected['unchanged_verified_images']=356
for row in selected['images']:assert sha(row['path'])==row['sha256']
(H/'scale_selected_render_receipt.json').write_text(json.dumps(selected,indent=2)+'\n');(H/'scale_selected_native_receipt.json').write_text(json.dumps(native,indent=2)+'\n')
print('## selected scale boundary correction',len(replaced),'pixels; remaining356 PNGs preserved',flush=True)
