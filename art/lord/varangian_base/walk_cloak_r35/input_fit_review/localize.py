"""One read-only native source capture and bounded input-space direction probes."""
import json, sys, hashlib
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path.insert(0,str(REPO/'art/tools'))
import gear_kit as gk
SOURCE_SHA='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
INPUT=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/native_v1/initial.npz')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==SOURCE_SHA
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
s=np.load(INPUT);original=s['positions'];faces=s['faces'];pins=s['pins']
assert original.shape==(1073,3) and np.array_equal(pins,np.arange(37))
bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
old=bpy.data.objects['Lord_R25_Native_Cape_Replay']
old.hide_set(False);old.hide_render=False
solid=old.modifiers[0];assert solid.type=='SOLIDIFY';solid.show_viewport=False
actual,triangles=gk.world_mesh(old)
assert np.array_equal(actual,original),'Input must equal exact R34 preserved R25 replay at240'
old.hide_set(True);old.hide_render=True;solid.show_viewport=True
exclude={'Ground','CC0_Eyes','CC0_Eyebrows','Lord_Helmet_Lips_Jan_27','Lord_Mace'}
attachment={'Lord_Helmet_Cylinder.001','Lord_R17_Neck_and_Upper_Chest_Guard','Chest clasp disk'}
names=[o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get() and o.name not in exclude]
surfaces={};trees={};saved={'positions':original,'triangles':triangles,'faces':faces,'pins':pins}
for i,n in enumerate(names):
    q,t=gk.world_mesh(bpy.data.objects[n])
    if not len(q):continue
    surfaces[n]=(q,t);trees[n]=BVHTree.FromPolygons(q,t,all_triangles=True)
    saved['world_'+str(i)]=q;saved['triangles_'+str(i)]=t
np.savez_compressed(out/'source_surfaces.npz',**saved)
free_mask=~np.any(triangles<37,axis=1)
def query(v):
    tree=BVHTree.FromPolygons(v,triangles,all_triangles=True)
    return {n:tree.overlap(b) for n,b in trees.items()}
def counts(p):return {n:sum(free_mask[a] for a,b in pairs) for n,pairs in p.items() if n not in attachment and any(free_mask[a] for a,b in pairs)}
baseline=query(original);records=[]
radial=original.copy();radial[:,0]-=.02;radial[:,1]-=.09;radial[:,2]=0
radial/=np.maximum(np.linalg.norm(radial,axis=1)[:,None],1e-12)
for n,pairs in baseline.items():
    q,t=surfaces[n]
    for a,b in pairs:
        ids=triangles[a];co=original[ids];body=q[t[b]]
        normal=np.cross(body[1]-body[0],body[2]-body[0]);normal/=max(np.linalg.norm(normal),1e-12)
        near=trees[n].find_nearest(Vector(co.mean(0)))
        records.append({'object':n,'cloth_triangle':int(a),'cloth_ids':ids.tolist(),
          'grid_rows':(ids//37).tolist(),'grid_columns':(ids%37).tolist(),
          'classification':'pin_adjacent' if not free_mask[a] else 'free',
          'attachment_exclusion':n in attachment,'cloth_coordinates':co.tolist(),
          'body_evaluated_triangle':int(b),'body_evaluated_ids':t[b].tolist(),
          'body_coordinates':body.tolist(),'body_normal':normal.tolist(),
          'normal_dot_rearward_y':float(normal[1]),
          'normal_dot_failed_radial':float(normal@radial[ids].mean(0)),
          'nearest_location':list(near[0]) if near[0] is not None else None,
          'nearest_normal':list(near[1]) if near[1] is not None else None,
          'nearest_evaluated_triangle':near[2],'nearest_distance_m':near[3]})
directions={'failed_xy_radial':radial,'rearward_y':np.tile([0.,1.,0.],(len(original),1))}
mixed=np.tile([0.,.8660254037844386,0.],(len(original),1));mixed[:,0]=np.where(original[:,0]<0,-.5,.5)
directions['outward_x_rearward_y']=mixed
probe={}
for mode,direction in directions.items():
    depth=np.zeros(len(original));v=original.copy();history=[];limit=False
    for iteration in range(36):
        p=query(v);c=counts(p);history.append({'iteration':iteration,'contacts':c,'maximum_m':float(depth.max())})
        if not c:break
        changed={int(i) for n,pairs in p.items() if n not in attachment for a,b in pairs if free_mask[a] for i in triangles[a]}
        proposed=depth.copy()
        for i in changed:proposed[i]+=.003
        if proposed.max()>.105+1e-12:limit=True;break
        depth=proposed;v=original+depth[:,None]*direction
    raw_counts=counts(query(v))
    # Same bounded six-pass neighbor allowance as the root failed recipe,
    # but use the measured direction; only disposable arrays are fitted.
    grid=depth.reshape(29,37)
    for repeat in range(6):
        nxt=grid.copy()
        for row in range(1,29):
            for col in range(37):
                vals=[grid[row-1,col]]
                if row<28:vals.append(grid[row+1,col])
                if col:vals.append(grid[row,col-1])
                if col<36:vals.append(grid[row,col+1])
                nxt[row,col]=max(grid[row,col],max(vals)*.7)
        grid=nxt
    depth=grid.ravel();v=original+depth[:,None]*direction
    for iteration in range(20):
        p=query(v);c=counts(p)
        if not c:break
        changed={int(i) for n,pairs in p.items() if n not in attachment for a,b in pairs if free_mask[a] for i in triangles[a]}
        proposed=depth.copy()
        for i in changed:proposed[i]+=.002
        if proposed.max()>.105+1e-12:limit=True;break
        depth=proposed;v=original+depth[:,None]*direction
    assert np.array_equal(v[pins],original[pins]) and np.linalg.norm(v-original,axis=1).max()<=.105+1e-12
    after=query(v)
    probe[mode]={'raw_before_smoothing_free_contacts':raw_counts,'after_free_contacts':counts(after),
      'maximum_displacement_m':float(np.linalg.norm(v-original,axis=1).max()),'limit_reached':limit,
      'changed_ids':np.flatnonzero(depth).tolist(),'history':history,
      'pin_adjacent_contacts':{n:sum(not free_mask[a] for a,b in pairs) for n,pairs in after.items() if any(not free_mask[a] for a,b in pairs)},
      'attachment_contacts':{n:len(after[n]) for n in attachment if n in after}}
    saved[mode]=v
    print('## bounded direction',mode,json.dumps({k:q for k,q in probe[mode].items() if k not in ['changed_ids','history']}),flush=True)
np.savez_compressed(out/'direction_probes.npz',positions=original,triangles=triangles,pins=pins,**{n:saved[n] for n in directions})
summaries={}
for n in surfaces:
    rs=[r for r in records if r['object']==n and r['classification']=='free']
    if not rs:continue
    ids=sorted({i for r in rs for i in r['cloth_ids']});v=original[ids]
    summaries[n]={'free_triangle_pairs':len(rs),'cloth_ids':ids,'rows':sorted(set(i//37 for i in ids)),
      'columns':sorted(set(i%37 for i in ids)),'cloth_bounds':[v.min(0).tolist(),v.max(0).tolist()],
      'cloth_vertices_failed_radial_points_forward':int((radial[ids,1]<0).sum()),
      'source_surface_bounds':[surfaces[n][0].min(0).tolist(),surfaces[n][0].max(0).tolist()]}
report={'status':'READ-ONLY SOURCE LOCALIZATION AND BOUNDED ARRAY PROBES; NO MODEL SAVE/PHYSICS/RENDER',
 'source_sha256':SOURCE_SHA,'input_sha256':sha(INPUT),'frame':240,'pins':pins.tolist(),
 'surfaces':{n:{'index':names.index(n),'vertices':len(q),'triangles':len(t)} for n,(q,t) in surfaces.items()},
 'baseline_free_contacts':counts(baseline),'contact_localization':summaries,'records':records,'probes':probe,
 'limits':'Nearest normals describe authored surface orientation, not certified solid inside/outside. BVH overlap reports surface contact, not volume containment. These are starting-input-only numerical direction studies, not accepted model fit or full-action physics. All37 pins exact; no native save or body edit.',
 'files':{n:sha(out/n) for n in ['source_surfaces.npz','direction_probes.npz']}}
(out/'diagnostic.json').write_text(json.dumps(report,indent=2));print('## source localization complete',out,flush=True)
