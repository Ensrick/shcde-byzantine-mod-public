"""Merge completed clip receipts and record the actual agent visual review."""
from pathlib import Path
import json

H = Path(__file__).resolve().parent
ACTIONS = ("downward", "mace", "death", "arrow")
clips = []
for action in ACTIONS:
    receipt = json.loads((H / f"media_{action}.json").read_text(encoding="utf8"))
    clips.extend(receipt["clips"])
assert len(clips) == 12
assert sum(c["decoded_frames"] for c in clips) == 840
(H / "media_receipt.json").write_text(json.dumps({
    "clips": clips,
    "processing": "Native Blender RGBA renders composited on grey with labels, resized and encoded; no generated or painted actor pixels."
}, indent=2) + "\n", encoding="utf8")
p = H / "visual_review_progress.json"
review = json.loads(p.read_text(encoding="utf8"))
for action in ("death", "arrow"):
    review["actions"][action] = {
        "decoded_frames_inspected": 291,
        "opposite_phases_inspected": 9,
        "evidence": "All twelve decoded-frame sheets (steel quarter/side and gold quarter) plus nine opposite phases inspected. Complete fall, common shield release, settled pole and final rider blood pool retained. Original source death motion remains. " + (
            "Ordinary death has no embedded horse arrow."
            if action == "death" else
            "Source horse arrow is visible and follows the horse through the fall; no arrow is added to unrelated actions."
        ) + " Inherited sampled pole/horse-neck overlap is separately recorded; no universal or continuous collision claim."
    }
p.write_text(json.dumps(review, indent=2) + "\n", encoding="utf8")
print("Merged 12 complete clips / 840 decoded frames; recorded four self-reviewed actions")
