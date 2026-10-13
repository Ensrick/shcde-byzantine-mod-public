"""R38 proposed tailor cut: exact flat metric, independent loose starting placement.

Offline arrays only. No Blender, solver, actor, source or game mutation.
"""
from pathlib import Path
import hashlib, importlib.util, json, math
import numpy as np

OWN = Path(__file__).resolve().parent
OUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5')
SRC = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1/input.npz')
BIND = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/uniform_v1/pin_binding.npz')
SOURCE_SHA = '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
STEP = .032
NECK_RADIUS = .160
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def orient(a, b, c):
    return (b[..., 0]-a[..., 0])*(c[..., 1]-a[..., 1])-(b[..., 1]-a[..., 1])*(c[..., 0]-a[..., 0])

def inside(p, polygon):
    x, y = p[:, 0], p[:, 1]
    yes = np.zeros(len(p), dtype=bool)
    for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
        hit = ((a[1] > y) != (b[1] > y)) & (x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1]+1e-99)+a[0])
        yes ^= hit
    return yes

def delaunay(p):
    """Small deterministic Bowyer-Watson; no third-party triangulator dependency."""
    v = np.vstack([p, [[-10., -10.], [10., -10.], [0., 10.]]])
    n = len(p)
    t = np.array([[n, n+1, n+2]], dtype=np.int32)
    for k in np.random.default_rng(3816).permutation(n):
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        d = 2 * orient(a, b, c)
        ax, ay = a[:, 0], a[:, 1]
        bx, by = b[:, 0], b[:, 1]
        cx, cy = c[:, 0], c[:, 1]
        aa, bb, cc = (a*a).sum(1), (b*b).sum(1), (c*c).sum(1)
        ux = (aa*(by-cy)+bb*(cy-ay)+cc*(ay-by))/d
        uy = (aa*(cx-bx)+bb*(ax-cx)+cc*(bx-ax))/d
        center = np.column_stack([ux, uy])
        bad = ((center-v[k])**2).sum(1) <= ((center-a)**2).sum(1)+1e-12
        assert bad.any(), ('No cavity', k)
        e = np.concatenate([t[bad][:, [0, 1]], t[bad][:, [1, 2]], t[bad][:, [2, 0]]])
        es = np.sort(e, axis=1)
        ue, counts = np.unique(es, axis=0, return_counts=True)
        edge = ue[counts == 1]
        new = np.column_stack([edge, np.full(len(edge), k)]).astype(np.int32)
        flip = orient(v[new[:, 0]], v[new[:, 1]], v[new[:, 2]]) < 0
        new[flip] = new[flip][:, [1, 0, 2]]
        t = np.vstack([t[~bad], new])
    return t[(t < n).all(1)]

def subdivide(points, step):
    result = []
    for a, b in zip(points[:-1], points[1:]):
        for f in np.arange(max(1, math.ceil(np.linalg.norm(b-a)/step))):
            result.append(a+(b-a)*f/max(1, math.ceil(np.linalg.norm(b-a)/step)))
    result.append(points[-1])
    return np.asarray(result)

def fold_curve(v):
    """Cylindrical sheet fold. Back is nearly isometric before exact anchor patches."""
    y = .160+(v-.160)*math.cos(.240)
    z = 1.3842+(v-.160)*math.sin(.240)
    for i, value in enumerate(v):
        if value <= .160:
            continue
        s = value-.160
        count = max(2, math.ceil(s/.002))
        ss = np.linspace(0., s, count+1)
        phi = -.240+1.690*(np.minimum(ss/.240, 1.)**2)*(3-2*np.minimum(ss/.240, 1.))
        y[i] = .160+np.trapezoid(np.cos(phi), ss)
        z[i] = 1.3842-np.trapezoid(np.sin(phi), ss)
    return y, z

def summary(value):
    return {'min':float(value.min()), 'p05':float(np.percentile(value,5)),
            'median':float(np.median(value)), 'p95':float(np.percentile(value,95)),
            'p99':float(np.percentile(value,99)), 'max':float(value.max())}

def shell(v, t, boundary):
    normal = np.zeros_like(v)
    q = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]])
    for i in range(3): np.add.at(normal, t[:, i], q)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    sv = np.vstack([v+normal*.001, v-normal*.001])
    count = len(v)
    walls = []
    for a, b in boundary:
        walls.extend([[a,b,b+count],[a,b+count,a+count]])
    st = np.vstack([t, t[:, [0, 2, 1]]+count, np.asarray(walls,dtype=np.int32)])
    return sv, st

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with np.load(SRC,allow_pickle=False) as a:
        source = {k:a[k].copy() for k in a.files}
    with np.load(BIND,allow_pickle=False) as a:
        binding = {k:a[k].copy() for k in a.files}
    source_ids = source['pins']
    source_pins = source['positions'][source_ids]
    assert source_ids.tolist() == [0,1,17,18,19,20,35,36]
    assert np.array_equal(source['positions'],binding['positions'])
    # Only the cut neckline uses the eight source fastening controls. Invert
    # the initial rigid tilt; no old surface, rest metric or interior is flattened.
    pin_rest = np.column_stack([source_pins[:,0]-.015,
        .160+((source_pins[:,1]-.080)-.160)/math.cos(.240)])
    theta = np.arctan2(pin_rest[:,0],pin_rest[:,1])
    end = float(abs(theta[0]))
    assert abs(theta[-1]-end)<.02
    # One simple open-neck boundary: back panel, short front wings, front opening,
    # then the neckline back to the other side of the opening. It has no hole.
    outer = np.asarray([[-.053,-.335],[-.300,-.300],[-.460,.100],[-.485,.350],
                        [-.425,1.350],[.425,1.350],[.485,.350],[.460,.100],
                        [.300,-.300],[.053,-.335]])
    outer[:,0] *= .85
    outer = subdivide(outer,STEP)
    regular = np.linspace(theta.max(),theta.min(),math.ceil(2*end*NECK_RADIUS/(STEP*.8))+1)
    regular = regular[np.abs(regular[:,None]-theta[None,:]).min(1)>.10]
    angle = np.unique(np.round(np.r_[regular,theta],12))
    angle = np.sort(angle)[::-1]
    ti=np.argsort(theta)
    radius=np.interp(angle,theta[ti],np.linalg.norm(pin_rest,axis=1)[ti])
    neck = radius[:,None]*np.column_stack([np.sin(angle),np.cos(angle)])
    right = subdivide(np.vstack([outer[-1],neck[0]]),STEP)[1:]
    left = subdivide(np.vstack([neck[-1],outer[0]]),STEP)[1:-1]
    polygon = np.vstack([outer,right,neck[1:],left])
    signed = np.sum(polygon[:,0]*np.roll(polygon[:,1],-1)-polygon[:,1]*np.roll(polygon[:,0],-1))/2
    if signed<0: polygon=polygon[::-1]
    signed=abs(signed)
    # Uniform triangular interior; retain boundary nodes separately.
    grid=[]
    dy=STEP*np.sqrt(3)/2
    for row,y in enumerate(np.arange(-.335,1.350,dy)):
        grid.extend((x,y) for x in np.arange(-.485+(row%2)*STEP/2,.486,STEP))
    grid=np.asarray(grid)
    grid=grid[inside(grid,polygon)]
    dist=np.full(len(grid),np.inf)
    for a,b in zip(polygon,np.roll(polygon,-1,axis=0)):
        ab=b-a
        f=np.clip(((grid-a)*ab).sum(1)/np.dot(ab,ab),0,1)
        dist=np.minimum(dist,np.linalg.norm(grid-a-f[:,None]*ab,axis=1))
    grid=grid[dist>STEP*.40]
    xy=np.vstack([polygon,grid])
    t=delaunay(xy)
    t=t[inside(xy[t].mean(1),polygon)]
    edges=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1),axis=0)
    # Exact boundary graph contract also detects any gap or bridged slit.
    alle=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1)
    ue,ec=np.unique(alle,axis=0,return_counts=True)
    actual=ue[ec==1]
    wanted=np.sort(np.column_stack([np.arange(len(polygon)),np.roll(np.arange(len(polygon)),-1)]),axis=1)
    if {tuple(e) for e in actual}!={tuple(e) for e in wanted}:
        missing=sorted({tuple(e) for e in wanted}-{tuple(e) for e in actual})
        extra=sorted({tuple(e) for e in actual}-{tuple(e) for e in wanted})
        failed={'missing':[{'ids':list(map(int,e)),'xy':xy[list(e)].tolist()} for e in missing],
                'extra':[{'ids':list(map(int,e)),'xy':xy[list(e)].tolist()} for e in extra]}
        (OUT/'boundary_failure.json').write_text(json.dumps(failed,indent=2))
        raise AssertionError('Triangulator failed explicit boundary segments '+json.dumps(failed))
    assert ec.max()==2
    assert len(xy)-len(ue)+len(t)==1
    twice=orient(xy[t[:,0]],xy[t[:,1]],xy[t[:,2]])
    assert (twice>1e-12).all()
    assert abs(twice.sum()/2-signed)<1e-10
    pins=np.asarray([np.argmin(np.linalg.norm(xy-q,axis=1)) for q in pin_rest],dtype=np.int32)
    assert len(set(pins))==8 and np.linalg.norm(xy[pins]-pin_rest,axis=1).max()<1e-12
    rest=np.column_stack([xy,np.zeros(len(xy))])
    fy,fz=fold_curve(xy[:,1])
    position=np.column_stack([xy[:,0]+.015,fy+.080,fz])
    # Small exact sewn-point Z residuals, separate from the rest metric.
    shift=source_pins-position[pins]
    for q,delta in zip(xy[pins],shift):
        d=np.linalg.norm(xy-q,axis=1)
        weight=np.maximum(0,1-d/.026)**2
        position+=weight[:,None]*delta
    position[pins]=source_pins
    assert np.array_equal(position[pins],source_pins)
    target_math=np.einsum('fij,pj->fpi',binding['transforms'],np.column_stack([binding['bound'],np.ones(8)]))[:,:,:3]
    assert np.linalg.norm(target_math-binding['targets'],axis=2).max()<1e-6
    rv=rest[edges[:,1]]-rest[edges[:,0]]
    iv=position[edges[:,1]]-position[edges[:,0]]
    edge_strain=np.linalg.norm(iv,axis=1)/np.linalg.norm(rv,axis=1)-1
    ra=twice/2
    ia=np.linalg.norm(np.cross(position[t[:,1]]-position[t[:,0]],position[t[:,2]]-position[t[:,0]]),axis=1)/2
    area_strain=ia/ra-1
    uvvertex=(xy-xy.min(0))/(xy.max(0)-xy.min(0))
    data=dict(positions=position,faces=t,triangles=t,rest_flat=rest,pins=pins,uv=uvvertex[t].reshape(-1,2),
              uv_vertices=uvvertex,edges=edges,boundary=actual,source_pin_ids=source_ids,
              bound=binding['bound'],targets=binding['targets'],transforms=binding['transforms'])
    np.savez_compressed(OUT/'input.npz',**data)
    np.savez_compressed(OUT/'pin_binding.npz',positions=position,pins=pins,source_pin_ids=source_ids,
                        bound=binding['bound'],targets=binding['targets'],transforms=binding['transforms'])
    old_gate=OWN.parent.parent/'walk_cloak_r37/uniform_input_v1/contact_gate_uniform.py'
    spec=importlib.util.spec_from_file_location('frozen_contact_functions',old_gate)
    cg=importlib.util.module_from_spec(spec);spec.loader.exec_module(cg)
    inventory=json.loads((SRC.parent/'inventory.json').read_text())
    assert inventory['source_sha256']==SOURCE_SHA and len(inventory['surfaces'])==34
    sv,st=shell(position,t,actual)
    hits={}
    broadphase=0
    for i,surface in enumerate(inventory['surfaces']):
        pairs,checked=cg.bounded_crossings(sv[st],source['world_'+str(i)][source['triangles_'+str(i)]])
        broadphase+=checked
        if pairs:hits[surface['name']]={'count':len(pairs),'first_pairs':sorted(pairs)[:20]}
    receipt={'status':'PASS' if not hits else 'REJECT', 'contact_pairs':sum(h['count'] for h in hits.values()),
             'surfaces':34,'frame':240,'shell_thickness_m':.002,'hits':hits,'broadphase_tests':broadphase,
             'checker_path':str(old_gate),'checker_sha256':sha(old_gate),'predicate_sha256':cg.CONTACT_SHA,
             'scope':'Every proposed shell triangle against original R34 equipped34surfaces, frame240 only.',
             'limits':'Inclusive two-sided crossings, no coplanar/volume/continuous certificate. Original arm surfaces; this cannot certify corrected arm v2.'}
    (OUT/'static_gate_original34.json').write_text(json.dumps(receipt,indent=2)+'\n')
    # Pure geometry proof: nonadjacent boundary segments must not cross.
    intersections=[]
    for i in range(len(polygon)):
        a,b=polygon[i],polygon[(i+1)%len(polygon)]
        for j in range(i+2,len(polygon)):
            if (j+1)%len(polygon)==i:continue
            c,d=polygon[j],polygon[(j+1)%len(polygon)]
            if orient(a,b,c)*orient(a,b,d)<-1e-14 and orient(c,d,a)*orient(c,d,b)<-1e-14:
                intersections.append([i,j])
    assert not intersections
    angles=[]
    for corner in range(3):
        a=rest[t[:,(corner+1)%3]]-rest[t[:,corner]]
        b=rest[t[:,(corner+2)%3]]-rest[t[:,corner]]
        angles.append(np.degrees(np.arccos(np.clip((a*b).sum(1)/np.linalg.norm(a,axis=1)/np.linalg.norm(b,axis=1),-1,1))))
    manifest={'status':'PROPOSED ARRAYS; NO NATIVE SOLVE OR VISUAL APPROVAL',
        'source_actor_sha256':SOURCE_SHA,'source_input':str(SRC),'source_input_sha256':sha(SRC),
        'source_binding':str(BIND),'source_binding_sha256':sha(BIND),'recipe_sha256':sha(__file__),
        'output':str(OUT/'input.npz'),'output_sha256':sha(OUT/'input.npz'),
        'vertices':len(xy),'triangles':len(t),'edges':len(edges),'boundary_edges':len(actual),
        'rest_area_m2':float(ra.sum()),'rest_dimensions_m':np.ptp(rest,axis=0).tolist(),
        'initial_area_m2':float(ia.sum()),'initial_dimensions_m':np.ptp(position,axis=0).tolist(),
        'flat_rest_triangle_flips':0,'flat_rest_degenerate_triangles':0,'boundary_self_crossings':0,
        'triangulated_area_matches_explicit_simple_boundary':True,'euler_characteristic':1,
        'minimum_rest_angle_degrees':float(np.min(angles)),
        'edge_length_m':summary(np.linalg.norm(rv,axis=1)),
        'signed_initial_edge_prestrain':summary(edge_strain),'absolute_initial_edge_prestrain':summary(abs(edge_strain)),
        'signed_initial_triangle_area_prestrain':summary(area_strain),
        'prestrain_convention':'initial3D_length / flat_rest_length -1; triangle area uses same convention',
        'pin_remap':np.column_stack([source_ids,pins]).tolist(),
        'pin_positions_exact_source_array':True,'bound_targets_transforms_exact_source_arrays':True,
        'binding_math_maximum_error_m':float(np.linalg.norm(target_math-binding['targets'],axis=2).max()),
        'phase0_anchor_vs_frozen_target_maximum_error_m':float(np.linalg.norm(position[pins]-binding['targets'][0],axis=1).max()),
        'uv':'Per triangle corner [0,1] analytic cut-sheet UV; same winding as triangles. New UVs require material-scale visual review.',
        'parameterization':{'grid_spacing_m':STEP,'neck_radius_m':NECK_RADIUS,'neck_front_gap_rad':float(2*(math.pi-end)),
          'outer_control_points_m':[[-.053,-.335],[-.300,-.300],[-.460,.100],[-.485,.350],[-.425,1.350],[.425,1.350],[.485,.350],[.460,.100],[.300,-.300],[.053,-.335]],
          'rest_axes':'X cross-grain; Y neck/front-to-longback; Z=0. Initial world +Y rear, +Z up.',
          'outer_control_points_x_scale':.85,
          'neckline_cut_controls_m':pin_rest.tolist(),'neckline_angular_radius_interpolation':'Linear between8source-derivedcutcontrols; nooriginalsurfaceflattening',
          'neckline_world_inverse_mapping':'restX=sourceX-.015; restY=.160+((sourceY-.080)-.160)/cos(.240)',
          'placement':'Front rigidtilt0.240rad isometric; smooth cylindricalbackfold beyondrestY=.16 terminalangle1.45rad. Exact8sourceanchors have onlysmallZresiduals26mmcompactfit.'},
        'recommended_native_mass_per_vertex_kg':2.6825/len(xy),'recommended_native_air_damping':1554/len(xy),
        'original34_static_gate':receipt['status'],'original34_crossing_pairs':receipt['contact_pairs'],
        'limits':['This is a new tailored cape design, not an author-approved silhouette.',
          'Loose initial3D is not a drape; actual nativewarmup/carry required on correctedarmorv2.',
          'Static gate uses original34equipped surfaces only, not updatedarms. No solver run or saved scene.',
          'Original cape material/PBR/teamcolor must be reused by import, then visually reviewed.',
          'No body, originalcape, game, desktop, source scene or other candidate modifications.']}
    (OUT/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (OWN/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest),flush=True)

if __name__=='__main__': main()
