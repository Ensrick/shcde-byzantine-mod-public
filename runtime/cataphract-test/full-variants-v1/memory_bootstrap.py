"""Explicit child-only image-buffer policy before the frozen core exporter runs."""
from pathlib import Path
import hashlib,json,os,sys
H=Path(__file__).resolve().parent;R=H.parents[2];W=R/'_work/cataphract-full-variants-20261028'
source=os.environ['CAT_IMAGE_POLICY_SOURCE'];expected=json.loads(os.environ['CAT_IMAGE_POLICY_FILES'])
for name,digest in expected.items():
    path=R/name;assert path.resolve().is_relative_to(H) and hashlib.sha256(path.read_bytes()).hexdigest()==digest,('Execution-policy source drift',name)
evidence=Path(os.environ['CAT_IMAGE_POLICY_DIRECTORY']).resolve();assert evidence.is_relative_to(W) and evidence.exists()
sys.path.insert(0,str(H))
from cache_probe_images import ReleasedUnusedBuffers
import tiled_capture
assert not getattr(tiled_capture.TiledCapture,'_cat_image_policy',False),'Duplicate image policy bootstrap'
class ProductionCapture(ReleasedUnusedBuffers):
    production_policy=True
    policy_evidence_directory=evidence
    _cat_image_policy=True
tiled_capture.TiledCapture=ProductionCapture
print('## CAT image-policy bootstrap source',source,'core exporter unchanged',flush=True)
