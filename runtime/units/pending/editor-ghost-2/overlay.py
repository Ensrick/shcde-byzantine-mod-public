"""Apply the #2 pixie-preview fix to a runtime/units tree (the 940052eb base, or runtime/units itself).

Usage: py -3 overlay.py <units dir>
Copies src/EditorPixie.cs and makes one anchored replacement in src/UnitSprites.cs: IsEditorCursor also
answers true for a pixie renderer (EditorPixie.Is), so SetBodySpriteHook draws the armed variant's idle ghost
frame on the editor's troop preview as it already does on the cursor. Skipped when already present; fails
loudly when the anchor is missing. Line endings and BOM of the patched file are preserved.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

ANCHOR = (
    "            return (cursorRenderer != null && cursorRenderer == renderer) ||\n"
    "                   (secondCursorRenderer != null && secondCursorRenderer == renderer);\n"
)
REPLACEMENT = (
    "            // #2: the troop placement preview is a pixie, not a cursor (EditorPixie).\n"
    "            return (cursorRenderer != null && cursorRenderer == renderer) ||\n"
    "                   (secondCursorRenderer != null && secondCursorRenderer == renderer) ||\n"
    "                   EditorPixie.Is(renderer);\n"
)


def replace(path: Path, anchor: str, text: str) -> None:
    data = path.read_bytes()
    bom = data[:3] == b"\xef\xbb\xbf"
    raw = data[3:].decode("utf-8") if bom else data.decode("utf-8")
    crlf = "\r\n" in raw
    body = raw.replace("\r\n", "\n")
    if text in body:
        print("present:", path.name, "EditorPixie.Is")
        return
    if body.count(anchor) != 1:
        raise SystemExit(f"{path}: anchor found {body.count(anchor)} times: {anchor.strip()}")
    body = body.replace(anchor, text)
    if crlf:
        body = body.replace("\n", "\r\n")
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + body.encode("utf-8"))
    print("patched:", path.name, "IsEditorCursor -> EditorPixie.Is")


def main() -> None:
    units = Path(sys.argv[1]).resolve()
    shutil.copyfile(HERE / "src" / "EditorPixie.cs", units / "src" / "EditorPixie.cs")
    replace(units / "src" / "UnitSprites.cs", ANCHOR, REPLACEMENT)


if __name__ == "__main__":
    main()
