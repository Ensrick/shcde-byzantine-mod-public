"""Reuse actual MP4 sample/timing parser with this batch's paths."""
from pathlib import Path
from common import *
p=ROOT/'art/varangian/review_tools/sword_remaining_overnight_r1/check_video.py'
record('video_check_dependency.json',{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)})
exec(compile(p.read_text(),str(p),'exec'))
