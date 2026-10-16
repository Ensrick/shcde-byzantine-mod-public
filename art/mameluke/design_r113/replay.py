"""Exact captured R113 native pose: -- scale|lamellar stationary|riding INDEX saber|lance.

Builds from immutable R112 setups and frozen current Border Rider carry samples;
does not save or modify their sources. Use indices listed in capture_receipt.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fitted import *
args=sys.argv[sys.argv.index('--')+1:];assert len(args)==4
style,mode,index,weapon=args;assert weapon in ['saber','lance'];x,data,br=load(style,mode);check=apply(x,data,br,list(data['indices']).index(int(index)),weapon);print(json.dumps(check))
