"""The prepared third-party gear files an identity atlas's blocks were rendered with, for its sources.json (system Python).

render_identity_sprites.py lists in each block's frames.json ("gear") every prepared file under
art/*/gear/_source/prepared/ the block's frames show, with its SHA-256 and its sidecar's key and source. This merges
the atlas's blocks (one entry per file, the blocks that show it; a file seen in two versions is an error) and adds the
release registry's key (tools/release/third_party_models.json, the canonical keys: the gear key itself where it is a
registry key, else the one entry naming the model's title and author, else "gear key <key>" in the registry's note).
Prints the JSON list sources.json's "gear" holds, in the
release gate's format: [{"path", "sha256", "key", "registry", "source", "uses", "blocks"}], [] when the frames show
no prepared gear (so an empty record differs from an older atlas without one).

  py -3.13 runtime/preview/tools/identity_gear.py runtime/preview/out/cataphract/raw walk_A walk_B ...
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
REGISTRY = REPO / "tools" / "release" / "third_party_models.json"


def registry_key(entry, registry):
    """The gear key itself where the registry has it (one downloaded model can give two registry entries: sheffrator's
    helmet and shield); else the one entry whose title names the model's title and author; else the entry whose note
    names the gear key."""
    if entry["key"] in registry:
        return entry["key"]
    src = entry.get("source") or {}
    title, author = (src.get("title") or "").lower(), (src.get("author") or "").lower()
    if title and author:
        found = [key for key, model in registry.items()
                 if title in (model.get("title") or "").lower() and author in (model.get("title") or "").lower()]
        if len(found) == 1:
            return found[0]
    for key, model in registry.items():
        if f"gear key {entry['key']}" in (model.get("note") or ""):
            return key
    return None


def merge(raw, blocks):
    registry = json.loads(REGISTRY.read_text(encoding="utf-8")).get("models", {}) if REGISTRY.is_file() else {}
    merged = {}
    for block in blocks:
        man = json.loads((Path(raw) / block / "frames.json").read_text(encoding="utf-8"))
        if "gear" not in man:                 # an older render records nothing: unknown is not "none"
            raise SystemExit(f"{block} has no gear record (rendered by render_unit_sprites.py): render it again with "
                             "render_identity_sprites.py")
        for g in man["gear"]:
            e = merged.setdefault(g["path"], dict(g, blocks=[]))
            if e["sha256"] != g["sha256"]:
                raise SystemExit(f"{g['path']}: two versions across the blocks ({e['sha256'][:12]}, {g['sha256'][:12]})")
            e["blocks"].append(block)
            e["uses"] = sorted(set(e["uses"]) | set(g["uses"]))
    return [{"path": path, "sha256": e["sha256"], "key": e["key"], "registry": registry_key(e, registry),
             "source": e["source"], "uses": e["uses"], "blocks": e["blocks"]} for path, e in sorted(merged.items())]


if __name__ == "__main__":
    print(json.dumps(merge(sys.argv[1], sys.argv[2:])))
