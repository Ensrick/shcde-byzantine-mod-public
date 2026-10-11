from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
def replace(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
for n in ['check','proof','render','package','encode','live_banks']:
 s=(H/(n+'_a.py')).read_text()
 for a,b in [('build_receipt_a','build_receipt_b'),('manifest_a','manifest_b'),('source_preservation_a','source_preservation_b'),('proof_a','proof_b'),('proof_receipt_a','proof_receipt_b'),('PHASE_VISUAL_A','PHASE_VISUAL_B'),('frames_a','frames_b'),('render_receipt_a','render_receipt_b'),('media_receipt_a','media_receipt_b'),('video_inputs_a','video_inputs_b'),('video_receipt_a','video_receipt_b')]:s=s.replace(a,b)
 s=s.replace('_{view}_a.mp4','_{view}_b.mp4')
 if n=='check':
  s=replace(s,"for k in m.shape_keys.key_blocks:h.update(str((k.name,k.value)).encode());h.update(np.array([tuple(v.co) for v in k.data],np.float32).tobytes())", "for k in m.shape_keys.key_blocks:\n   if o.name=='Walk R2 cloak | Shoulder wrap' and k.name==build.get('fitting_key'):continue\n   h.update(str((k.name,k.value)).encode());h.update(np.array([tuple(v.co) for v in k.data],np.float32).tobytes())")
  s=replace(s,"rows=[];lastq=None;seam0=None;maxima={}","fit_patch=read(O/build['fitting_report']);wrap=bpy.data.objects[fit_patch['mesh']];new_key=wrap.data.shape_keys.key_blocks[fit_patch['new_shape_key']];basis_key=wrap.data.shape_keys.key_blocks[0];demand(new_key.value==1,'Fitting shape disabled')\n for_i=[]\n for i,p in enumerate(new_key.data):\n  delta=p.co-basis_key.data[i].co;expected=Vector(fit_patch['local_delta'].get(str(i),(0,0,0)));demand((delta-expected).length<1e-6,'Fitting patch changed or escaped its bounds')\n demand(len(fit_patch['weights'])>15 and fit_patch['maximum_world_displacement_m']<=.024,'Invalid bounded fitting region')\n rows=[];lastq=None;seam0=None;maxima={}".replace('\n for_i=[]','').replace('\n for i,p','\nfor i,p').replace('\n  delta','\n delta').replace('\n demand(len','\ndemand(len').replace('\n rows=[]','\nrows=[]'))
  s=replace(s,"'Original fitted cloak transported kinematically; no new Cloth solve or engineering mass simulation.'", "'Inherited kinematic fitted cloak with one bounded right-shoulder clearance shape key; original collar/back seam/source payload retained. No new Cloth solve.'")
  s=replace(s,"from mathutils import Matrix,Vector","from mathutils import Matrix,Vector") if False else s
 (H/(n+'_b.py')).write_text(s)
s=(H/'regression.py').read_text().replace("O/'candidate_a.blend'","O/'candidate_b.blend'").replace("O/'build_receipt_a.json'","O/'build_receipt_b.json'").replace("O/'regression.json'","O/'regression_b.json'");(H/'regression_b.py').write_text(s)
print('B_COMPLETE_REVIEW_HELPERS_READY')
