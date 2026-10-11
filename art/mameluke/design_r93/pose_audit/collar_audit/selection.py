"""Native actual neck/collar boundary proof; selection only, no fitted geometry."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent),str(H.parents[1])]
import fit,append_authored_neck
P=json.loads((H.parent/'original_neck_payload.json').read_text())
Q=json.loads((H/'actual_opening.json').read_text())
fit.open_source();fit.restore_original_neck_and_skull();added=append_authored_neck.apply(bpy.data.objects[fit.HEAD],1.49);fit.upright_native_neck(.015)
head=bpy.data.objects[fit.HEAD];tor=bpy.data.objects[fit.TORSO]
def evalco(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();co=np.array([e.matrix_world@v.co for v in me.vertices]);e.to_mesh_clear();return co
hw,tw=evalco(head),evalco(tor)
groups={g.index:g.name for g in head.vertex_groups};weights=[{groups[q.group]:q.weight for q in v.groups} for v in head.data.vertices]
source=Path(P['source_asset']);gl=json.loads(source.read_text());access=gl['accessors'][gl['meshes'][2]['primitives'][0]['attributes']['POSITION']];view=gl['bufferViews'][access['bufferView']];raw=(source.parent/gl['buffers'][view['buffer']]['uri']).read_bytes();original=np.frombuffer(raw,dtype='<f4',count=access['count']*3,offset=view.get('byteOffset',0)+access.get('byteOffset',0)).reshape(-1,3);original=original[:,[0,2,1]]*np.array([1,-1,1])
sid=P['existing_to_source']+added['source_original_vertex_ids'];assert len(sid)==len(head.data.vertices)
V={int(v['id']):v for v in P['vertices']};assert max(np.max(np.abs(original[i]-V[i]['original'])) for i in V)<1e-6
neck_candidates={i for i,w in enumerate(weights) if w.get('Head',0)<.7 and w.get('neck_01',0)+w.get('spine_03',0)+w.get('clavicle_l',0)+w.get('clavicle_r',0)>.3 and abs(original[sid[i],0])<.15 and original[sid[i],2]<1.65 and sum(v for n,v in w.items() if n.startswith(('upperarm','lowerarm','hand_')))<=.05}
adj={i:set() for i in range(len(hw))}
used=set()
for p in head.data.polygons:
 vv=list(p.vertices);used.update(vv)
 for a,b in zip(vv,vv[1:]+vv[:1]):adj[a].add(b);adj[b].add(a)
# Read-only topology correspondence across the source's duplicate UV-seam
# vertices; never merge or change the actual mesh or its original indices.
seams={}
for i in used:seams.setdefault(tuple(np.round(original[sid[i]],6)),[]).append(i)
for ii in seams.values():
 for i in ii:adj[i].update(set(ii)-{i})
base=Q['head_boundaries'][0];baseids=sorted(set(base['raw_ids'])&used)
assert set(baseids)<=neck_candidates
# The welded lower cut is a single source-anatomical boundary, though some
# UV-island shoulder/trapezius corners connect to the head through upper
# protected vertices rather than through the newly appended face patch.
seeds=set(range(1603,len(hw)))|set(baseids);known=seeds&neck_candidates;stack=list(known)
while stack:
 i=stack.pop()
 for j in (adj[i]&neck_candidates)-known:known.add(j);stack.append(j)
selected=sorted(known&used);assert selected
protected=sorted(used-set(selected));assert all(weights[i].get('Head',0)<.7 for i in selected)
collar=[x for x in Q['torso_boundaries'] if x['nodes']==14 and x['closed']][0]
ring=sorted({i for e in collar['boundary_edges'] for i in e['raw_a']+e['raw_b']});ringfaces=sorted({i for e in collar['boundary_edges'] for i in e['faces']})
assert set(baseids)<=set(selected)
def mat(name,color):
 m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=.85;return m
red=mat('Diagnostic actual lower neck selected red',(.7,.015,.015));gold=mat('Diagnostic actual torso collar lip gold',(.95,.65,.008))
head.data.materials.append(red);tor.data.materials.append(gold)
for p in head.data.polygons:
 if all(i in known for i in p.vertices):p.material_index=len(head.data.materials)-1
for i in ringfaces:tor.data.polygons[i].material_index=len(tor.data.materials)-1
# Curves trace the actual welded cut/opening edges. They label geometry but
# are not a proposed anatomy or repair object.
def edge_curve(name,points,color,radius):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=radius;cu.bevel_resolution=1
 for a,b in points:
  sp=cu.splines.new('POLY');sp.points.add(1);sp.points[0].co=(*a,1);sp.points[1].co=(*b,1)
 ob=bpy.data.objects.new(name,cu);bpy.context.scene.collection.objects.link(ob);cu.materials.append(mat(name+' material',color));return ob
edge_curve('Actual 14-node armor opening boundary yellow',[(e['world_a'],e['world_b']) for e in collar['boundary_edges']],(.98,.75,.01),.0014)
edge_curve('Actual 34-node source skin base boundary cyan',[(e['world_a'],e['world_b']) for e in base['boundary_edges']],(.005,.8,.85),.0014)
for ob in bpy.context.scene.objects:
 if ob.type in ['MESH','CURVE'] and ob not in [head,tor] and ob.name not in ['CC0_Eyes','CC0_Eyebrows'] and not ob.name.startswith('Actual '):ob.hide_render=True
frame=np.array(fit.head_frame());inv=np.linalg.inv(frame);to_local=lambda p:(inv[:3,:3]@np.asarray(p).T).T+inv[:3,3]
out=dict(actual_source_asset_sha256=P['source_sha256'],pose='Upright15mmneck/nativelevelHead, source restoration and81actualauthored neck vertices, no fitted skin.',selected_count=len(selected),selected_ids=selected,selected_original_ids=[i for i in selected if i<1603],selected_source_ids=[sid[i] for i in selected],protected_ids=protected,base_ids=baseids,actual_collar_raw_ids=ring,actual_collar_face_ids=ringfaces,neck_points=[dict(id=i,source=sid[i],source_original=original[sid[i]].tolist(),raw=list(head.data.vertices[i].co),world=hw[i].tolist(),head_local=to_local(hw[[i]])[0].tolist(),weights=weights[i]) for i in selected],actual_collar_points=tw[ring].tolist(),actual_collar_local=to_local(tw[ring]).tolist(),base_points=hw[baseids].tolist(),head_frame=frame.tolist(),render_legend='Red: actual lower neck semantically selected by actual native neck/spine/clavicle weights and original source central-neck coordinates, connected to original neck base. Yellow: actual14node welded torso opening lip, highlighted face/edge. Cyan: actual34node restoredsource lower skin cut. No fitting yet.')
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/pose_audit/collar_audit/selection');O.mkdir(parents=True,exist_ok=True);cam=fit.setup_render(10)
out['renders']=[]
for key,dr in [('front',(0,1,-.05)),('right',(1,0,-.05)),('back',(0,-1,-.05)),('top',(0,1,-1.2))]:
 q=O/(key+'.png');out['renders'].append(fit.render(cam,q,dr,.56,(0,-.29,2.07),600));print('## actualcollarselection',key,flush=True)
(H/'lower_neck_selection.json').write_text(json.dumps(out,separators=(',',':')))
print('## neck_count',len(selected),'existing',len([i for i in selected if i<1603]),'base',len(baseids),'collar',len(ring),'all_originalcoordschecked',flush=True)
