"""Compare optional-hook-off R4 renders; retain exact and one-byte differences separately."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image

p=argparse.ArgumentParser()
p.add_argument("approved",type=Path)
p.add_argument("rerender",type=Path)
args=p.parse_args()
records=[]
for path in sorted(args.approved.glob("*.png")):
    old=np.array(Image.open(path).convert("RGBA"))
    new=np.array(Image.open(args.rerender/path.name).convert("RGBA"))
    delta=np.abs(old.astype(int)-new.astype(int))
    assert np.array_equal(old[:, :, 3],new[:, :, 3])
    if path.name.startswith("close-neutral"):
        assert delta.max()<=1
    else:
        assert not delta.any(),path.name
    records.append(dict(file=path.name,maxByteDelta=int(delta.max()),changedChannels=int(np.count_nonzero(delta)),alphaExact=True))
assert len(records)==25
report=dict(files=records,exactFiles=sum(r["changedChannels"]==0 for r in records),
            closeOneByteChannels=sum(r["changedChannels"] for r in records),
            nativeBeautyAndMasksExact=True,allAlphaExact=True)
(args.rerender/"regression.json").write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!="files"}))
