"""Bounded primary-source facts for bulk-mode damping (no Blender job)."""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

base="https://raw.githubusercontent.com/blender/blender/v4.4.0/"
files={
    "implicit":("source/blender/simulation/intern/implicit_blender.cc",
        "ad046876bebdade81a62cdba0d0b5e0428da960add7419afa73aed010c92b1b5",
        [(1384,1406),(1779,1784),(1798,1812),(1914,1920),(1939,1945)]),
    "dispatch":("source/blender/simulation/intern/SIM_mass_spring.cc",
        "20832c7179eac4bc12d8b8980e44e49b29d456995befbc88fb618bd365297c5e",
        [(375,380),(575,576),(613,617)]),
    "defaults":("source/blender/makesdna/DNA_modifier_defaults.h",None,[(139,142)]),
}
result={}
for name,(relative,expected,spans) in files.items():
    url=base+relative;raw=urllib.request.urlopen(url,timeout=20).read()
    digest=hashlib.sha256(raw).hexdigest()
    if expected:assert digest==expected
    lines=raw.decode().splitlines()
    result[name]={"url":url,"sha256":digest,"excerpts":[
        {"first_line":lo,"last_line":hi,"text":"\n".join(lines[lo-1:hi])} for lo,hi in spans]}
out=Path(sys.argv[1]);assert not out.exists()
out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({name:{"url":v["url"],"sha256":v["sha256"]} for name,v in result.items()},indent=2))
