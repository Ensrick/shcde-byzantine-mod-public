"""Apply the #2 pixie-preview fix to a runtime/preview tree (Hoplite and Border Rider previews).

Usage: py -3 overlay_preview.py <preview dir>
Copies src/EditorPixie.cs as namespace ByzantinePreview and makes one anchored insertion in
src/SpriteSwap.cs: IsEditorCursor answers true for a pixie renderer first, so the Hoplite ghost and both
Border Rider layers are drawn on the editor's troop preview as they already are on the cursor (and
ByzantineBorderRiderActions, which binds IsEditorCursor through PreviewBridge, sees the same answer).
Skipped when already present; fails loudly when the anchor is missing. Line endings and BOM are preserved.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

ANCHOR = (
    "        private static bool IsEditorCursor(SpriteRenderer renderer)\n"
    "        {\n"
)
INSERT = (
    "            // #2: the troop placement preview is a pixie, not a cursor (EditorPixie).\n"
    "            if (EditorPixie.Is(renderer)) return true;\n"
)


def main() -> None:
    preview = Path(sys.argv[1]).resolve()
    source = (HERE / "src" / "EditorPixie.cs").read_text(encoding="utf-8")
    assert source.count("namespace ByzantineUnits") == 1
    (preview / "src" / "EditorPixie.cs").write_text(source.replace("namespace ByzantineUnits", "namespace ByzantinePreview"),
                                                     encoding="utf-8", newline="\n")
    path = preview / "src" / "SpriteSwap.cs"
    data = path.read_bytes()
    bom = data[:3] == b"\xef\xbb\xbf"
    raw = data[3:].decode("utf-8") if bom else data.decode("utf-8")
    crlf = "\r\n" in raw
    body = raw.replace("\r\n", "\n")
    if INSERT in body:
        print("present: SpriteSwap.cs EditorPixie.Is")
        return
    if body.count(ANCHOR) != 1:
        raise SystemExit(f"{path}: anchor found {body.count(ANCHOR)} times: {ANCHOR.strip()}")
    body = body.replace(ANCHOR, ANCHOR + INSERT)
    if crlf:
        body = body.replace("\n", "\r\n")
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + body.encode("utf-8"))
    print("patched: SpriteSwap.cs IsEditorCursor -> EditorPixie.Is")


if __name__ == "__main__":
    main()
