"""Read-only side endpoint fit with elbow guides selected inside original bounds."""
from pathlib import Path
exec((Path(__file__).resolve().parent/'check_lever_targets.py').read_text().split('start=time.monotonic()')[0])
known=json.loads((HERE/'lever_targets.json').read_text())['targets'];L=Vector(known[0]['wrist']['l']);base=known[0]['body']
def interior(s,S,M):
    Wr=M.translation;C,rad,u=solver._circle(s,S,Wr);ref=d.base_E[s]-C;v=(ref-u*ref.dot(u)).normalized();w=u.cross(v).normalized();axis=(M @ solver.grip_rel_inv[s]).to_3x3().col[2]
    best=None
    for phi in range(-180,180,2):
        E=C+rad*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)));r=wrist_decomp(s,S,E,Wr,M.to_3x3(),solver.axes[s],axis)
        if not r:continue
        margin=min(min(r[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-r[n]) for n in ('supination','extension','deviation_radial'))
        if margin<2:continue
        clr=solver.clearance(s,S,E,Wr)
        if any(clr[n]<solver.minimum_clearance[n] for n in clr):continue
        if best is None or margin>best[0]:best=(margin,E)
    return best
rows=[];start=time.monotonic()
for pitch,yaw,turn,Rpro,dx,dy,dz in itertools.product((35,40,45),(45,50,55),(10,15),(20,30,15),(.10,.15),(.08,),(.10,.14)):
    if time.monotonic()-start>40:break
    b={**base,'turn':turn,'shoulder_r':Rpro};o={'pitch':pitch,'yaw':yaw,'roll':0};T=d.tool_transform({**o,'tip':Vector((0,0,0))});pivot=L+Vector((dx,dy,dz));T.translation=pivot-T.to_3x3() @ d.G['l'].translation
    tip=T @ Vector((0,0,1.3))
    if not .24<tip.z<.36:continue
    d.body(b,legs=True);S={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};H={s:T @ d.G[s] for s in 'lr'};F={s:flex(s,S[s],H[s].translation) for s in 'lr'}
    if any(F[s] is None for s in 'lr'):continue
    solver.clearance=d.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05}
    ins={s:interior(s,S[s],H[s]) for s in 'lr'}
    if any(ins[s] is None for s in 'lr'):continue
    try:
        arms={}
        for s in 'lr':
            E,a=solver.solve(s,H[s],ins[s][1],previous=ins[s][1]);solver.apply(s,H[s],E)
            arms[s]={n:a[n] for n in ('elbow','shoulder','supination','extension','deviation_radial','clearance_m')}
            arms[s]['bound_margin_deg']=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ('supination','extension','deviation_radial'))
        r={'stage':'side_deposit_interior_guide','orientation':o,'body':b,'tip':list(tip),'flex':F,'wrist':{s:list(H[s].translation) for s in 'lr'},'lower_wrist_carry_m':list(pivot-L),'arms':arms}
        rows.append(r);print('SIDE_MARGIN_PASS',json.dumps(r),flush=True)
        if len(rows)>=2:break
    except Exception:pass
(HERE/'side_margin_targets.json').write_text(json.dumps({'scope':'Isolated fits with explicit interior elbow guides, exact source full grips and original bounds; previous argument used endpoint guide itself, therefore no connected-branch claim. No scene save or mesh/appearance approval.','seconds':time.monotonic()-start,'targets':rows},indent=2))
print('MARGIN_DONE',len(rows),time.monotonic()-start,flush=True)
