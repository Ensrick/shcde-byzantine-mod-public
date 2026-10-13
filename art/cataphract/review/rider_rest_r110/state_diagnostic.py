from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
ref=n.read(W/'source_protected.json');rec=n.read(H/'scene_receipt.json');rows={}
for label,path,digest in [('source',rec['source'],rec['source_sha256']),('candidate',rec['scene'],rec['scene_sha256'])]:
    assert n.sha(R/path)==digest;bpy.ops.wm.open_mainfile(filepath=str(R/path));bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
    differences={}
    for name,expected in ref['states'].items():
        got=n.c.state(bpy.data.objects[name]);diff={}
        for k,value in expected.items():
            if value!=got[k]:
                entry={'source_record':value,'native_value':got[k]}
                if k in ['basis','parent_inverse']:entry['maximum_absolute_matrix_difference']=float(np.max(np.abs(np.array(value)-np.array(got[k]))))
                diff[k]=entry
        if diff:differences[name]=diff
    rows[label]=differences
(H/'state_diagnostic.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print('## R110 state diagnostic source changes',len(rows['source']),'candidate',len(rows['candidate']),flush=True)
for name,diff in rows['candidate'].items():print('## R110 state difference',name,json.dumps({k:v.get('maximum_absolute_matrix_difference',v) for k,v in diff.items()}),flush=True)
