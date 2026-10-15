"""Saved-source exposed-hand versus actual current metal-cuff observations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outfit import *
from mathutils.bvhtree import BVHTree
sys.path.insert(0,'C:/Users/danjo/source/repos/shcde-byzantine-mod/art/cataphract/review/shield_collision_r71')
from contact_geometry import crossing_pairs
def surface(ob):
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    try:
        v=np.array([list(e.matrix_world@x.co) for x in m.vertices]);m.calc_loop_triangles();t=np.array([list(x.vertices) for x in m.loop_triangles],np.int32)
        return v,t
    finally:e.to_mesh_clear()
def hand_surface(hand,side,rig):
    group={'hand_'+side}|{b.name for b in rig.pose.bones['hand_'+side].children_recursive};names={g.index:g.name for g in hand.vertex_groups}
    kept={v.index for v in hand.data.vertices if sum(w.weight for w in v.groups if names[w.group] in group)>.65}
    original_faces={p.index for p in hand.data.polygons if all(i in kept for i in p.vertices)};assert len(original_faces)>100
    att=hand.data.attributes.new('R112_SOURCE_HAND_FACE','INT','FACE');att.data.foreach_set('value',np.arange(len(hand.data.polygons),dtype=np.int32));hand.data.update();bpy.context.view_layer.update()
    e=hand.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    try:
        v=np.array([list(e.matrix_world@x.co) for x in m.vertices]);ids=np.empty(len(m.polygons),np.int32);m.attributes['R112_SOURCE_HAND_FACE'].data.foreach_get('value',ids);m.calc_loop_triangles()
        t=np.array([list(p.vertices) for p in m.loop_triangles if int(ids[p.polygon_index]) in original_faces],np.int32);assert len(t)>100
        return v,t
    finally:e.to_mesh_clear();hand.data.attributes.remove(att);hand.data.update();bpy.context.view_layer.update()
rows=[];failed=[];assets=[]
for style in ['scale','lamellar']:
    path=H/(style+'_selected_native_receipt.json')
    if not path.exists():path=H/(style+'_native_receipt.json')
    natives=json.loads(path.read_text())
    for z in natives:
        assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene']);p=z['setup']
        x={k:bpy.data.objects[p[k]] for k in ['rig','bow','string','arrow','lance']};x['gear']=[bpy.data.objects[n] for n in p['gear']];x['neck_offset']=p['neck_offset']
        preserved=[];weight_errors={}
        for original,derived in p['mapping'].items():
            a=bpy.data.objects[original];b=bpy.data.objects[derived];assert a.type==b.type
            if a.type=='MESH':
                assert np.array_equal(np.array([v.co[:] for v in a.data.vertices]),np.array([v.co[:] for v in b.data.vertices])),derived
                assert [list(v.vertices) for v in a.data.polygons]==[list(v.vertices) for v in b.data.polygons],derived
                assert list(a.data.uv_layers.keys())==list(b.data.uv_layers.keys()),derived
                for uv in a.data.uv_layers:assert np.array_equal(np.array([v.uv[:] for v in uv.data]),np.array([v.uv[:] for v in b.data.uv_layers[uv.name].data])),derived
                ga={g.index:g.name for g in a.vertex_groups};gb={g.index:g.name for g in b.vertex_groups};maximum=0
                for va,vb in zip(a.data.vertices,b.data.vertices):
                    expected={ga[g.group]:g.weight for g in va.groups};actual={gb[g.group]:g.weight for g in vb.groups}
                    for old,new in [('CAT_R1_ARM_R_Twist','lowerarm_r'),('MAM_R19_ARM_L_Twist','lowerarm_l')]:
                        w=expected.pop(old,0)
                        if w:expected[new]=expected.get(new,0)+w
                    maximum=max(maximum,max([abs(expected.get(n,0)-actual.get(n,0)) for n in set(expected)|set(actual)]+[0]))
                assert maximum<2e-6,(derived,'Unexpected copied skin change',maximum);weight_errors[derived]=maximum
            assert [s.material.name if s.material else None for s in a.material_slots]==[s.material.name if s.material else None for s in b.material_slots],derived
            preserved.append(derived)
        rest_errors={b.name:err(b.matrix_local,bpy.data.objects[ACTOR].data.bones[b.name].matrix_local) for b in x['rig'].data.bones};assert len(rest_errors)==65 and max(rest_errors.values())<2e-6
        assets.append({'scene':z['scene'],'sha256':z['sha256'],'raw_current_art_geometry_topology_UVs_material_slots_preserved':preserved,'exact_declared_skin_adapter_errors':weight_errors,'source_common_rest_errors':rest_errors,'packed_images':sum(bool(i.packed_file) for i in bpy.data.images),'unpacked_image_paths':[bpy.path.abspath(i.filepath) for i in bpy.data.images if i.source=='FILE' and not i.packed_file]})
        hand=bpy.data.objects[p['mapping']['Cataphract_Varangian_Gloved_Hands_R2']];cuff=[bpy.data.objects[name] for name in p['mapping'].values() if name.endswith('Articulated_Cuff')];assert len(cuff)==1
        record=p['cache'];assert sha(record['cache'])==record['sha256']
        with np.load(record['cache']) as d:data={k:d[k] for k in d.files}
        for i,f in enumerate(record['indices']):
            apply(x,data,i,'saber');v,t=surface(cuff[0]);bt=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
            for side in ['r','l']:
                q,u=hand_surface(hand,side,x['rig']);pairs=bt.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));count=crossing_pairs(v,t,q,u,pairs)
                row={'style':style,'mode':p['mode'],'source_index':f,'side':side,'metal':cuff[0].name,'metal_triangles':len(t),'original_exposed_hand_triangles':len(u),'crossings':count};rows.append(row)
                if count:failed.append(row)
        print('## actual saved hand/cuff',style,p['mode'],'observations',len(rows),'nonzero',len(failed),flush=True)
        assert sha(z['scene'])==z['sha256']
(H/'contact_audit.json').write_text(json.dumps({'observations':rows,'nonzero':failed,'scope':'Actual saved original exposed left/right hand faces against the complete visible metal cuff mesh at46 source/critical samples per style/mode. Covered forearm/cloth overlaps and all other equipment are outside this local count. Not continuous whole-body clearance.'},indent=2)+'\n')
(H/'native_art_integrity.json').write_text(json.dumps({'cases':assets,'scope':'Saved native active65 rest versus preserved original71 common bones, and all copied current rider raw geometry/topology/UVs/effective material slots against their preserved originals. Copied intermediate forearm Twist-weight merges are intentional and separate. Original files remain protected by their whole-file SHA256.'},indent=2)+'\n')
