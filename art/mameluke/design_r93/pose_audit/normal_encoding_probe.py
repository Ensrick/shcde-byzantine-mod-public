"""Native normal-encoding preservation audit; no source or native scene saves."""
from pathlib import Path
import bpy,json,numpy as np,sys
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H)];import append_authored_neck as a
S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text());rows=[]
for setter in [True,False]:
 bpy.ops.wm.open_mainfile(filepath=S['scene']);h=bpy.data.objects['CC0_Head_Only']
 for i,p in zip(S['assembly']['lower_neck_changed'],S['assembly']['lower_neck_original']):h.data.vertices[i].co=p
 h.data.update();attrs=[];encoded={}
 for x in h.data.attributes:
  row=dict(name=x.name,domain=x.domain,data_type=x.data_type,size=len(x.data))
  if len(x.data):row['rna_properties']=[p.identifier for p in x.data[0].bl_rna.properties]
  if 'normal' in x.name.lower():
   try:row['first_value']=list(x.data[0].value);encoded[x.name]=np.array([v.value[:] for v in x.data])
   except Exception as exc:row['raw_access_unavailable']=str(exc)
  attrs.append(row)
 if setter:fn=a.apply
 else:
  text=(H/'append_authored_neck.py').read_text();needle='me.normals_split_custom_set(old_normals+additions)';assert text.count(needle)==1;text=text.replace(needle,'pass # retain native encoded custom normal data; new corners keep native defaults');ns=dict(__file__=str(H/'append_authored_neck.py'));exec(compile(text,'normal_encoding_no_setter_inmemory','exec'),ns);fn=ns['apply']
 result=fn(h,1.49);encoded_checks={}
 for name,old in encoded.items():
  now=np.array([v.value[:] for v in h.data.attributes[name].data[:len(old)]]);encoded_checks[name]=dict(exact=bool(np.array_equal(old,now)),old_count=len(old),new_count=len(h.data.attributes[name].data),max_abs=int(np.max(np.abs(old-now))))
 rows.append(dict(normal_setter=setter,attributes=attrs,encoded_checks=encoded_checks,result=result));print('## normal encoding',setter,result['original_corner_normal_max_coordinate_error'],result['strong_head_face_normal_max_coordinate_error'],encoded_checks,flush=True)
O=H/'normal_encoding_probe.json';assert not O.exists();O.write_text(json.dumps(rows,indent=2))
