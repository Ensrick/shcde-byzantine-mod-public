"""Bounded complete-phase native reach/arm/torso feasibility before full baking."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from diagonal import *
p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
rig,guard,solver,controls,initial=setup()
rows=[]
for f in (121.,127.,133.,139.,145.,147.,149.,151.,153.,155.,157.,159.,161.,169.,177.,185.,197.):
    body_pose(rig,solver,controls,f)
    bank=choices(solver,*arm_controls(rig,solver,controls,f))
    if bank: solver.apply(bank[0])
    rows.append(dict(frame=f,candidates=len(bank),counts=solver.counts,best=bank[:1]))
    print('LEFT DIAGONAL',f,len(bank),solver.counts,flush=True)
dump(a.out,dict(source_sha256=SOURCE_SHA,rows=rows,scope='Native pose feasibility only, not contacts/complete connected action.'))
