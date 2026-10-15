"""Apply the #64 selection-bar port to a runtime/units tree (the 940052eb base, or runtime/units itself).

Usage: py -3 overlay.py <units dir>
Copies src/SelectionBar.cs, src/SelectionBarPolicy.cs and checks/SelectionBarChecks.cs, then makes three
anchored insertions: UnitsPlugin.cs (field + guarded construction before the editor panel),
checks/UnitsChecks.csproj (compile items) and checks/Program.cs (the check call and a
--selection-bar-only mode). Each insertion is skipped when already present and fails loudly when its
anchor is missing. Line endings of each patched file are preserved; copied files keep LF.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

FIELD_ANCHOR = "        private static GarrisonReceiptBridge garrisonReceipts;\n"
FIELD = "        private static SelectionBar selectionBar;\n"

WIRING_ANCHOR = "            try\n            {\n                panel = new EditorPanel(logSource, placement, unitsDirectory);\n"
WIRING = (
    "            // #64: each Byzantine kind gets its own group on the troop selection bar. A failure here\n"
    "            // keeps native grouping and must not stop the rest of the plugin.\n"
    "            try { selectionBar = new SelectionBar(logSource, placement, unitsDirectory); }\n"
    "            catch (Exception ex)\n"
    "            {\n"
    "                selectionBar = null;\n"
    "                logSource.LogWarning(\"Troop selection bar split unavailable; Byzantine units stay in their carrier's group. \" + ex);\n"
    "            }\n"
)

CSPROJ_ANCHOR = "    <Compile Include=\"Program.cs\" />\n"
CSPROJ = (
    "    <Compile Include=\"SelectionBarChecks.cs\" />\n"
    "    <Compile Include=\"..\\src\\SelectionBarPolicy.cs\" Link=\"SelectionBarPolicy.cs\" />\n"
)

MODE_ANCHOR = "        if (args.Length == 5 && args[0] == \"--voices-only\")\n"
MODE = (
    "        if (args.Length == 3 && args[0] == \"--selection-bar-only\")\n"
    "        {\n"
    "            SelectionBarChecks.Check(args[1], args[2], Report);\n"
    "            Console.WriteLine(failures == 0 ? \"ALL CHECKS PASSED\" : $\"{failures} CHECK(S) FAILED\");\n"
    "            return failures == 0 ? 0 : 1;\n"
    "        }\n"
)
CALL_ANCHOR = "        CheckEditorCheer();\n"
CALL = "        SelectionBarChecks.Check(game, units, Report);\n"


def insert(path: Path, anchor: str, text: str, before: bool) -> None:
    raw = path.read_bytes().decode("utf-8-sig" if path.read_bytes()[:3] == b"\xef\xbb\xbf" else "utf-8")
    bom = path.read_bytes()[:3] == b"\xef\xbb\xbf"
    crlf = "\r\n" in raw
    body = raw.replace("\r\n", "\n")
    if text in body:
        print("present:", path.name, text.splitlines()[0].strip())
        return
    if body.count(anchor) != 1:
        raise SystemExit(f"{path}: anchor found {body.count(anchor)} times: {anchor.strip()}")
    at = body.index(anchor) + (0 if before else len(anchor))
    body = body[:at] + text + body[at:]
    if crlf:
        body = body.replace("\n", "\r\n")
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + body.encode("utf-8"))
    print("patched:", path.name, text.splitlines()[0].strip())


def main() -> None:
    units = Path(sys.argv[1]).resolve()
    for name in ("SelectionBar.cs", "SelectionBarPolicy.cs"):
        shutil.copyfile(HERE / "src" / name, units / "src" / name)
    shutil.copyfile(HERE / "checks" / "SelectionBarChecks.cs", units / "checks" / "SelectionBarChecks.cs")
    insert(units / "src" / "UnitsPlugin.cs", FIELD_ANCHOR, FIELD, before=False)
    insert(units / "src" / "UnitsPlugin.cs", WIRING_ANCHOR, WIRING, before=True)
    insert(units / "checks" / "UnitsChecks.csproj", CSPROJ_ANCHOR, CSPROJ, before=False)
    insert(units / "checks" / "Program.cs", MODE_ANCHOR, MODE, before=True)
    insert(units / "checks" / "Program.cs", CALL_ANCHOR, CALL, before=False)


if __name__ == "__main__":
    main()
