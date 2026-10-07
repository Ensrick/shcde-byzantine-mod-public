"""Read-only incident collector. No game process access, launch or input."""
import argparse, datetime, hashlib, json, pathlib, shutil

p = argparse.ArgumentParser()
p.add_argument("game", type=pathlib.Path)
p.add_argument("output", type=pathlib.Path)
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=False)
repo = pathlib.Path(__file__).resolve().parents[3]
sources = {
    "session.log": a.game / "BepInEx/LogOutput.log",
    "installed.json": repo / "runtime/units/installed.json",
    "ByzantineUnits.dll": a.game / "BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll",
    "info.json": a.game / "BepInEx/plugins/ByzantineUnits/info.json",
    "ByzantineUnits.cfg": a.game / "BepInEx/config/ByzantineUnits.cfg",
}
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()
records = []
for name, source in sources.items():
    before = sha(source)
    shutil.copyfile(source, a.output / name)
    after = sha(source)
    records.append(dict(name=name, before=before, captured=sha(a.output / name),
                        after=after, changed_during_collection=before != after))
report = dict(collected_at=datetime.datetime.now().astimezone().isoformat(),
              files=records, session_boundary="Log header retained; no restart performed",
              collection="Read existing files only; no process/input/launch")
(a.output / "collection.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
