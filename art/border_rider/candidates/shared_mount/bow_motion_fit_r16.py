"""Refine R16 bow fit across all existing idle poses, never change the rider."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bow_palm_r16 as r16
r14=r16.r14;base=r16.base;OUT=r16.OUT

def main():
    stage,frames,frozen=r14.prepare()
    frozen[str(Path(r16.__file__).relative_to(base.REPO))]=base.sha(Path(r16.__file__))
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    attempts=[];chosen=None
    # The first static R16 trial grazed the horse at some phases. Keep the
    # intended palmar facing; search bounded rigid bow orientations only.
    for roll,x,y in ((103.,10.,0.),(106.,10.,0.),(100.,12.,0.),(110.,10.,0.),(110.,7.,7.),(100.,14.,0.)):
        checks=[]
        for original in frames:
            r14.apply(stage,original);a=r16.anatomy(stage,original)
            f=r16.tilt(stage,original,roll,x,y)
            row={'phase':f['p'],**r16.measure(stage,f,a)};checks.append(row)
        hits=max(sum(v for k,v in r.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs') for r in checks)
        rec={'roll_deg':roll,'tilt_x_deg':x,'tilt_y_deg':y,'max_non_grip_pairs':hits,'checks':checks}
        attempts.append(rec);print('## R16 motion fit',roll,x,y,hits,flush=True)
        if hits==0:
            chosen=rec;break
    assert chosen is not None,'No collision-free full-idle trial; do not claim a complete fit'
    for rel,expected in frozen.items():assert base.sha(base.REPO/rel)==expected,rel
    (OUT/'motion_fit.json').write_text(json.dumps({'attempts':attempts,'chosen':chosen,'source_sha256':frozen},indent=2))

if __name__=='__main__':main()
