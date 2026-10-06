"""R109 adapter: the R35/R80 gallop with the rider holding the shot's rest pose.

For the cape capture (mantle_round_r92.py 5th argument). The lower body, horse,
seat, bow flex and shield fitting are exactly the approved riding-shot stack;
the upper body stays at the shot's t=0 rest key for the whole 4 s, so the cape
rides five complete 0.8 s gallop cycles and the loop closes on the gait.
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_shot_r80 as prior
setup=prior.setup;lower=prior.lower;combine=prior.combine;apply=prior.apply;check=prior.check

def upper(s,t):
    f=prior.upper(s,0);f['time_s']=t
    return f
