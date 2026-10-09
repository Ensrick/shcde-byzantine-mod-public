from pathlib import Path
H=Path(__file__).resolve().parent
p=H/'check_equipped.py';exec(compile(p.read_text().split('rows=[];faults=[]')[0],str(p),'exec'))
sys.path.insert(0,str(H));import grip_contacts
grip=Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local']);out=[]
glove=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
for f in [1,14,15,15.5,16,17,18,19,20]:
    s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();bv,bt=bulk_surface.surface(glove);bt=np.array(bt);tree=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True)
    for ob in parts:
        av,at=bulk_surface.surface(ob);at=np.array(at);other=BVHTree.FromPolygons(av.tolist(),at.tolist(),all_triangles=True);pts=grip_contacts.points(av,at,bv,bt,other.overlap(tree))
        if not len(pts):continue
        center=np.array(ob.matrix_world@grip) if ob==parts[2] else av[np.unique(at)].mean(0)
        out.append({'frame':f,'part':ob.name,'points':len(pts),'maximum_grip_distance_m':float(np.linalg.norm(pts-center,axis=1).max())})
(H/'localized_grasp_diagnostic.json').write_text(json.dumps(out,indent=2));print('## actual localized grip intersections',json.dumps(out),flush=True)
