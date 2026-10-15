"""Localize the retained left cuff/black-glove contact, without suppressing it."""
from pathlib import Path
import sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outfit import *
from mathutils import Vector
src=H/'contact_audit.py';code=src.read_text();marker='rows=[];failed=[];assets=[]';assert code.count(marker)==1
helper={'__file__':str(src),'__name__':'r112_cuff_geometry_helpers'};exec(compile(code.split(marker)[0],str(src),'exec'),helper)
points=load('r112_contact_points',H.parent/'design_r70/grip_contacts.py').points
fit=load('r112_cuff_fit',H.parent/'design_r93/fit.py');rows=[]
for style in ['scale','lamellar']:
    path=H/(style+'_selected_native_receipt.json')
    if not path.exists():path=H/(style+'_native_receipt.json')
    z=next(v for v in json.loads(path.read_text()) if v['setup']['mode']=='stationary');assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene']);p=z['setup']
    x={k:bpy.data.objects[p[k]] for k in ['rig','bow','string','arrow','lance']};x['gear']=[bpy.data.objects[n] for n in p['gear']];x['neck_offset']=p['neck_offset'];record=p['cache']
    with np.load(record['cache']) as d:data={k:d[k] for k in d.files}
    hand=bpy.data.objects[p['mapping']['Cataphract_Varangian_Gloved_Hands_R2']];cuff=bpy.data.objects[next(n for n in p['mapping'].values() if n.endswith('Articulated_Cuff'))]
    for phase in [0,55,99]:
        apply(x,data,record['indices'].index(phase),'saber');v,t=helper['surface'](cuff);q,u=helper['hand_surface'](hand,'l',x['rig']);tree=helper['BVHTree'].FromPolygons(v.tolist(),t.tolist(),all_triangles=True);pairs=tree.overlap(helper['BVHTree'].FromPolygons(q.tolist(),u.tolist(),all_triangles=True));contact=points(v,t,q,u,pairs);assert len(contact)>0
        r=x['rig'];w=(r.matrix_world@r.pose.bones['hand_l'].matrix).translation;knuckles=sum(((r.matrix_world@r.pose.bones[n+'_01_l'].matrix).translation for n in ['index','middle','ring']),Vector())/3;axis=(knuckles-w).normalized();along=(contact-np.array(w))@np.array(axis)
        rows.append({'style':style,'source_index':phase,'original_full_left_hand_region_crossings':helper['crossing_pairs'](v,t,q,u,pairs),'actual_contact_points':len(contact),'wrist_to_knuckle_length_m':(knuckles-w).length,'contact_distal_projection_from_wrist_m':[float(along.min()),float(along.max())],'digit_weighted_coverage':'Not established: the original mitten glove did not supply a nonempty digit-weighted surface. The failed coverage assertion is retained; no digit-clearance certification is inferred.','scope':'Anatomical localization only: negative projection is proximal to the native wrist joint; positive points extend toward knuckles. Full wrist/glove contacts remain recorded; no threshold or old contact count is removed.'})
        print('## actual left cuff location',rows[-1],flush=True)
    apply(x,data,record['indices'].index(55),'saber');cam=fit.setup_render(8);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for dev in prefs.devices:dev.use=dev.type=='OPTIX'
    s.cycles.device='GPU';target=(x['rig'].matrix_world@x['rig'].pose.bones['hand_l'].matrix).translation+Vector((0,0,-.025));fit.old.gk.aim_camera(cam,list(target),[-1,.3,-.18],.42)
    file=O/(style+'_left_cuff_localization.png');assert not file.exists();fit.old.gk.render_png(cam,file,(640,640))
    for row in rows:
        if row['style']==style:row['proof']={'path':str(file),'sha256':sha(file)}
(H/'left_cuff_localization.json').write_text(json.dumps({'source_helper_sha256':sha(src),'observations':rows,'scope':'Existing full-hand-region observations retained; measured actual wrist/digit localization, no model, mask, limit or contact-gate edits.'},indent=2)+'\n')
