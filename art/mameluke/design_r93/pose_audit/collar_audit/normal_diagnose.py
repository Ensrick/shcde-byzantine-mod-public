"""Read-only actual upper-neck/nape normal versus geometric-fan diagnosis."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent),str(H.parents[1])]
import fit,append_authored_neck,neck_collar_fit,neck_normals
P=json.loads((H.parent/'original_neck_payload.json').read_text())
fit.open_source();fit.restore_original_neck_and_skull();a=append_authored_neck.apply(bpy.data.objects[fit.HEAD],1.49);fit.upright_native_neck(.015);head=bpy.data.objects[fit.HEAD];neck_collar_fit.apply(head,bpy.data.objects[fit.TORSO],fit.head_frame());me=head.data;world,normals=neck_normals.snapshot(head)
source=Path(P['source_asset']);gl=json.loads(source.read_text());ac=gl['accessors'][gl['meshes'][2]['primitives'][0]['attributes']['POSITION']];vi=gl['bufferViews'][ac['bufferView']];blob=(source.parent/gl['buffers'][vi['buffer']]['uri']).read_bytes();xyz=np.frombuffer(blob,dtype='<f4',count=ac['count']*3,offset=vi.get('byteOffset',0)+ac.get('byteOffset',0)).reshape(-1,3);xyz=xyz[:,[0,2,1]]*np.array([1,-1,1]);sid=P['existing_to_source']+a['source_original_vertex_ids']
sums={};key={};corners={}
for i,p in enumerate(world):key[i]=tuple(np.round(p,5));sums.setdefault(key[i],np.zeros(3));corners[i]=[]
for p in me.polygons:
 vv=list(p.vertices);pts=world[vv];normal=np.zeros(3)
 for j in range(1,len(pts)-1):normal+=np.cross(pts[j]-pts[0],pts[j+1]-pts[0])
 for k in set(key[i] for i in vv):sums[k]+=normal
for l in me.loops:corners[l.vertex_index].append(l.index)
rows=[]
for i,v in enumerate(me.vertices):
 pos=xyz[sid[i]];weights={head.vertex_groups[q.group].name:q.weight for q in v.groups}
 if not (1.60<pos[2]<1.70 and pos[1]>-.018 and abs(pos[0])<.085 and corners[i]):continue
 n=sums[key[i]]/np.linalg.norm(sums[key[i]]);angles=[float(np.degrees(np.arccos(np.clip(normals[c]@n,-1,1)))) for c in corners[i]]
 rows.append(dict(id=i,source=sid[i],source_original=pos.tolist(),world=world[i].tolist(),neck_weight=weights.get('neck_01',0),head_weight=weights.get('Head',0),max_angle=max(angles),median_angle=float(np.median(angles)),corners=corners[i]))
out=dict(rows=sorted(rows,key=lambda q:q['max_angle'],reverse=True),material_slot_link=head.material_slots[0].link,object_actual_material=head.material_slots[0].material.name,data_material=head.data.materials[0].name,source_image_state=[dict(name=im.name,path=im.filepath,has_data=im.has_data,packed=bool(im.packed_file),size=list(im.size)) for im in bpy.data.images if 'Superhero' in im.name]);(H/'normal_diagnose_receipt.json').write_text(json.dumps(out,separators=(',',':')));print('## actual nape normal',out['rows'][:16],out['material_slot_link'],out['object_actual_material'],flush=True)
