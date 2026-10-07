"""Read-only local clavicle/pivot alternative fits for R24."""
from pathlib import Path
exec((Path(__file__).resolve().parent/'check_lever_targets.py').read_text().split('start=time.monotonic()')[0])
rows=[]
def compact(r,o):
    return {'stage':r['stage'],'orientation':o,'body':r['body'],'tip':r['tip'],'flex':r['flex'],'wrist':r['wrist'],'arm_residual_m':r['arm_residual_m'],'arms':{s:{n:r['arms'][s][n] for n in ('supination','extension','deviation_radial','elbow','shoulder','clearance_m')} for s in 'lr'}}
for Rpro in (-15,-25,15,25):
    b={**base,'shoulder_l':30,'shoulder_drop_l':50,'shoulder_r':Rpro};o={'pitch':70,'yaw':30,'roll':0}
    T=d.tool_transform({**o,'tip':Vector((.20,-.72,-.04))});r=fit(b,T,'buried_clavicle_neighbour')
    if r:
        c=compact(r,o);rows.append(c);print('CLAV_PASS',json.dumps(c),flush=True)
known=json.loads((HERE/'lever_targets.json').read_text())['targets']
L=Vector(known[0]['wrist']['l'])
for yaw,turn,Rpro,pitch,dx,dy,dz in itertools.product((60,75),(15,25), (20,35,-20), (40,45),(.10,.15),(.06,),(.06,)):
    b={**known[0]['body'],'turn':turn,'shoulder_r':Rpro};o={'pitch':pitch,'yaw':yaw,'roll':0}
    T=d.tool_transform({**o,'tip':Vector((0,0,0))});pivot=L+Vector((dx,dy,dz));T.translation=pivot-T.to_3x3() @ d.G['l'].translation
    r=fit(b,T,'wider_side_deposit')
    if r:
        c=compact(r,o);rows.append(c);print('WIDER_PASS',json.dumps(c),flush=True);break
(HERE/'lever_target_neighbours.json').write_text(json.dumps({'scope':'Isolated endpoint neighbours only, no pose save, continuity or surface/appearance approval. Fixed source complete grips; original solver bounds.','targets':rows},indent=2))
