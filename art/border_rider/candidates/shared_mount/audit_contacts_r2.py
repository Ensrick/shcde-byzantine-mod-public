"""Separate expected enarme contact from shield-board penetration of the sleeve."""
import sys
import json
from pathlib import Path
from collections import Counter
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import arm_shield_r2 as candidate
base = candidate.base
base.rr.wear_on_build(shield=True,team=base.cs.RED)
stage = base.bid.Stage()
base.warrior.build_parts()
frames,_sway = base.bid.idle_props(stage,base.bid.idle_frames(stage))
results = []
for f in frames:
    base.apply(stage,f)
    obj = base.rr._SCENE['shields']['arm']
    co,tr = base.hc.ac.world_mesh(obj)
    obj.data.calc_loop_triangles()
    mats = [obj.data.materials[t.material_index].name for t in obj.data.loop_triangles]
    mine = BVHTree.FromPolygons(co.tolist(),tr.tolist(),all_triangles=True)
    co,tr = base.hc.ac.world_mesh(base.warrior._STATE['display'])
    forearm = base.rr.forearm_mask()[tr].any(axis=1)
    assert forearm.any(), 'Actual forearm selection required'
    limb = BVHTree.FromPolygons(co.tolist(),tr[forearm].tolist(),all_triangles=True)
    contact = Counter(mats[a] for a,_b in mine.overlap(limb))
    results.append({'phase':f['p'],'material_contacts':dict(contact)})
report = {'phases_checked':len(results),'contacts':results,
          'board_forearm_pairs_max':max(sum(n for k,n in r['material_contacts'].items()
                                           if not k.endswith('_Leather')) for r in results),
          'coverage':'Triangle crossings with the visible warrior left sleeve/forearm region; not containment.'}
(base.OUT/'forearm_contact_audit.json').write_text(json.dumps(report,indent=2))
print('## board/forearm pairs max',report['board_forearm_pairs_max'],flush=True)
print('## first-phase contacts',results[0],flush=True)
