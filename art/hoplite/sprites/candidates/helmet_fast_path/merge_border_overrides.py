"""Build a fresh full raw set using separately validated wider-border frames.

Copies the original candidate root, substitutes only the chosen border images
and ROI metadata, then reruns the complete compositor audit. Inputs remain
untouched and outputs must not exist beforehand.
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base-candidate", type=Path, required=True)
    p.add_argument("--override-candidate", type=Path, required=True)
    p.add_argument("--baseline-raw", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--default-pad", type=int, default=70)
    p.add_argument("--override-pad", type=int, required=True)
    p.add_argument("--driver", required=True)
    args = p.parse_args()
    base, override, out = [x.resolve() for x in (args.base_candidate, args.override_candidate, args.out)]
    if out.exists() or out == base or out == override or base in out.parents or override in out.parents:
        raise SystemExit("output must be a fresh independent directory")
    source_doc = json.loads((base / "helmet_border_rois.json").read_text())
    override_doc = json.loads((override / "helmet_border_rois.json").read_text())
    override_audit = json.loads((override / "helmet_border_audit.json").read_text())
    if override_audit["framesPassed"] != len(override_doc["rois"]) or override_audit["failures"]:
        raise SystemExit("override frames must all have passed their own complete audit")
    if not override_doc["rois"] or not set(override_doc["rois"]).issubset(source_doc["rois"]):
        raise SystemExit("override keys must be a nonempty subset of the full candidate")
    shutil.copytree(base, out)
    dest_doc = json.loads((out / "helmet_border_rois.json").read_text())
    pads = dest_doc.setdefault("pads", {})
    for key, roi in override_doc["rois"].items():
        group = override_doc["groups"][key]
        if group != dest_doc["groups"][key]:
            raise SystemExit(f"group mismatch for {key}")
        dest_doc["rois"][key] = roi
        pads[key] = args.override_pad
        shutil.copy2(override / "border" / group / f"{key}.png",
                     out / "border" / group / f"{key}.png")
        print("OVERRIDE", key, "border pad", args.override_pad)
    roi_path = out / "helmet_border_rois.json"
    roi_path.write_text(json.dumps(dest_doc, indent=2) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(HERE / "compose_border.py"), "--out", str(out),
                    "--baseline-raw", str(args.baseline_raw.resolve()),
                    "--roi-json", str(roi_path), "--driver", args.driver,
                    "--border-pad", str(args.default_pad)], check=True)
    print("MERGED_BORDER_PASS", len(dest_doc["rois"]), "frames")


if __name__ == "__main__":
    main()
