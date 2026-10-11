"""Second bounded trial: contact-responsive pole and native freely draped band."""
from pathlib import Path
source=(Path(__file__).resolve().parent/'build_physics.py').read_text(encoding='utf-8')
changes={
 "HEEL=np.array([-.37,.36,.78]);PREROLL=75":"HEEL=np.array([-.37,.36,.98]);PREROLL=60",
 "s.mass=.009":"s.mass=.001",
 "targets=[];frames=[];bottoms=[];axes=[];angle=None":"old=json.loads((OLD/'fitting_manifest_clean.json').read_bytes())['sources'][0]; baseline=np.array(old['sling_fitting'][0]['centerline']); body_path=baseline[8:-8].copy(); targets=[];frames=[];bottoms=[];axes=[];angle=None",
 "bottom=tr@HEEL+to":"bottom=tr@HEEL+to; hp,ht=geo.world(bpy.data.objects['BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF']); horse_tree=BVHTree.FromPolygons(hp,ht,all_triangles=True); hit=horse_tree.ray_cast(Vector((-1.5,bottom[1],bottom[2])),Vector((1,0,0)),2.); assert hit[0] is not None; bottom[0]=float(hit[0][0])-.028",
 "axis=np.append(angle,1.);axis/=np.linalg.norm(axis)":"axis=np.append(angle,1.);axis/=np.linalg.norm(axis)\n  # Resolve contact against the real horse surface, as a bounded rigid rod.\n  # These are unilateral positional contact impulses, not independent vertex\n  # offsets: the canonical shaft retains its full rigid geometry.\n  for iteration in range(16):\n   worst=0.\n   for distance in np.linspace(.04,1.38,24):\n    q=bottom+axis*distance; near,normal,idx,gap=horse_tree.find_nearest(Vector(q)); normal=np.array(normal); signed=(q-np.array(near))@normal\n    if signed<.020:\n     correction=normal*(.020-signed); direction=axis+correction/max(distance,.12); direction/=np.linalg.norm(direction); axis=direction; worst=max(worst,float(np.linalg.norm(correction)))\n   if worst<.0001:break\n  corrected=axis[:2]/axis[2]; velocity+=(corrected-angle)*.1; angle=corrected",
 "seed.COLLAR_HEIGHTS=(1.36,1.97)\n  _,_,_,_,info=seed.fit(bottom,axis,rot,off,bpy.data.objects,geo.world,shapes);center=np.array(info['centerline'])[::2]\n  center=np.vstack([center,info['centerline'][-1]]) if np.linalg.norm(center[-1]-info['centerline'][-1])>1e-7 else center":"body=body_path@rot.T+off; high=bottom+axis*((1.97-bottom[2])/axis[2]);low=bottom+axis*((1.36-bottom[2])/axis[2]);\n  for cuff,b in ((high,body[0]),(low,body[-1])):\n   d=b-cuff;d-=axis*(d@axis);d/=np.linalg.norm(d);cuff+=d*.027\n  top=np.linspace(high,body[0],9);bot=np.linspace(body[-1],low,9);center=np.concatenate([top[:-1],body,bot[1:]])[::2];center=np.vstack([center,low]);info={'upper_latch':high.tolist(),'lower_latch':low.tolist()}",
 "native_'+ident+'.npz":"native_B_'+ident+'.npz",
 "_Gravity_R153A.blend":"_Gravity_R153B.blend",
 "ident+'_build.json'":"ident+'_build_B.json'",
}
for a,b in changes.items():
 assert source.count(a)==1,(a,source.count(a))
 source=source.replace(a,b)
exec(compile(source,str(Path(__file__).resolve().parent/'build_physics.py'),'exec'))
