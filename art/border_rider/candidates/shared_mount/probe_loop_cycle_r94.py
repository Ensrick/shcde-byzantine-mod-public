"""R94 probe only: which adjacent cloth-cycle pair gives a clean display loop.

loop_mantle_r89.py always blends the last cycle with the one before it. On the
standing cape that blend touches the round shield (4 pairs) although the raw
bake is clear. Open review/standing_cape_r94/_work/segmented/stationary_full_cycles6.blend;
for every cycle k=1..5 this builds the same smoothstep blend (cycle k with k-1)
on a temporary mesh carrying the display's subdivision and thickness, and counts
crossings against the same targets as the loop stage at every loop sample.
Writes review/standing_cape_r94/loop_cycle_probe.json. The scene is not saved.
"""
import sys,json
from pathlib import Path
import bpy,numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
base=recipe.base
OUT=HERE.parents[1]/'review/standing_cape_r94'
# Optional script args: shot and review folder (used for every cape action).
if '--' in sys.argv and len(sys.argv)>sys.argv.index('--')+2:
    SHOT,FOLDER=sys.argv[sys.argv.index('--')+1:sys.argv.index('--')+3];OUT=HERE.parents[1]/'review'/FOLDER
else:SHOT='stationary_shot'

def main():
    source=json.loads((OUT/(SHOT+'_receipt.json')).read_text())
    assert recipe.sha(bpy.data.filepath)==source['candidate_sha256']
    raw=np.load(source['native_samples'])['world'];end=source['end']
    native=bpy.data.objects['BR_R89_Native_Cloth_Display']
    probe=bpy.data.objects.new('R94_loop_probe',native.data.copy());bpy.context.scene.collection.objects.link(probe)
    probe.shape_key_clear()
    sub=probe.modifiers.new('sub','SUBSURF');sub.levels=sub.render_levels=1
    solid=probe.modifiers.new('solid','SOLIDIFY');solid.thickness=.002;solid.offset=0
    targets={'armor':bpy.data.objects['BR_R89_Display_Warrior_Part_Upper'],
             'arms':bpy.data.objects['BR_R89_Display_'+base.warrior.ARMS]}
    for key,name in (('horse','Kenchoo_Body_CC0_Gaits_PROOF'),('spear','BR_Spear'),('quiver','BR_Quiver')):
        targets[key]=next(o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_') and o.get('source_object')==name)
    targets['shield']=next(o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_') and 'VikingShieldWood' in o.name)
    N=recipe.COUNT=source.get('cycle_samples',120)
    t=np.linspace(0,1,N+1);weight=(t*t*(3-2*t))[:,None,None]
    rows=[]
    for k in range(1,6):
        start=91+N*k
        current=raw[start-1:start+N];previous=raw[start-N-1:start]
        assert current.shape==previous.shape==(N+1,735,3)
        loop=(current*(1-weight)+previous*weight).astype(np.float32)
        maximum={key:0 for key in targets}
        for i in range(N+1):
            bpy.context.scene.frame_set(start+i)
            probe.data.vertices.foreach_set('co',loop[i].ravel());probe.data.update()
            for key,obj in targets.items():
                maximum[key]=max(maximum[key],base.bm.crossings([probe],base.bm.tree_of([obj])))
        rows.append(dict(cycle=k,start=start,raw_seam_m=float(np.linalg.norm(current[-1]-current[0],axis=1).max()),
            loop_deviation_m=float(np.linalg.norm(loop-current,axis=2).max()),maximum=maximum,
            clean=all(maximum[x]==0 for x in ('arms','horse','spear','quiver','shield'))))
        print('## loop cycle',k,rows[-1]['maximum'],round(rows[-1]['loop_deviation_m'],4),flush=True)
    (OUT/'loop_cycle_probe.json').write_text(json.dumps(dict(candidate_sha256=source['candidate_sha256'],cycles=rows),indent=2),encoding='utf-8')

if __name__=='__main__':main()
