"""Hash offline release evidence and the exact environment; never launch/write the game.

The wrapper records which executable succeeded, its raw output, and declared
boundaries. It does not turn offline checks into live gameplay acceptance.
"""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def environment(game):
    game = Path(game).resolve()
    excluded = {"BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll",
                "BepInEx/plugins/ByzantineUnits/info.json"}
    files = {}
    roots = ("BepInEx/plugins", "BepInEx/core", "BepInEx/patchers", "BepInEx/config",
             "Stronghold Crusader Definitive Edition_Data/Managed")
    for root in roots:
        for path in (game / root).rglob("*"):
            if path.is_file():
                rel = path.relative_to(game).as_posix()
                if rel not in excluded:
                    files[rel] = dict(path=rel, sha256=sha(path), bytes=path.stat().st_size)
    for name in ("CrusaderDE.dll", "winhttp.dll", ".doorstop_version", "doorstop_config.ini",
                 "Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll"):
        path = game / name
        if path.is_file():
            files[name] = dict(path=name, sha256=sha(path), bytes=path.stat().st_size)
    return dict(schema="fire-environment/1", files=[files[k] for k in sorted(files)])


def validate_raw(name, raw_path, candidate, extender, requested_scenarios=None):
    def require(condition, message):
        if not condition:
            raise ValueError(f"{name}: {message}")

    text = raw_path.read_text(encoding="utf-8-sig")
    if name in ("startup", "planner", "scope", "native-range", "native-burn"):
        data = json.loads(text)
        if name in ("startup", "planner"):
            require(data.get("schema") == "fire_production_startup_checks/1", "unrecognized schema")
            require(data.get("passed") is True and data.get("actualProductionConstructorSucceeded") is True,
                    "production constructor did not pass")
            require(data.get("actualRegisteredSESubject") is True, "registered SE dispatch missing")
            require(data.get("candidateSha256") == sha(candidate), "candidate hash mismatch")
            require(data.get("scriptExtenderSha256") == sha(extender), "SE hash mismatch")
            rows = data.get("scenarios")
            require(isinstance(rows, list) and rows and all(isinstance(x, dict) and x.get("passed") is True for x in rows),
                    "missing or failed scenarios")
            def names(key):
                values = data.get(key)
                require(isinstance(values, list) and values and all(isinstance(x, dict) and x.get("passed") is True
                        and isinstance(x.get("name"), str) and x["name"].strip() for x in values), "invalid " + key)
                result = [x["name"] for x in values]
                require(len(result) == len(set(result)), "duplicate names in " + key)
                return result
            all_names = names("scenarios")
            startup_names, planner_names = names("startupScenarios"), names("plannerScenarios")
            partition_names = startup_names + planner_names
            require(len(all_names) == len(partition_names) and set(all_names) == set(partition_names),
                    "scenario partition differs from executed scenarios")
            require(requested_scenarios == (startup_names if name == "startup" else planner_names),
                    "requested scenario names differ from the actual executed partition")
        elif name == "scope":
            require(data.get("candidateSha256") == sha(candidate), "candidate hash mismatch")
            require(data.get("preservedMethods", 0) > 0 and data.get("preservedTypes", 0) > 0,
                    "empty preservation check")
        else:
            require(data.get("native_sha256", "").upper() == "FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2",
                    "native hash mismatch")
            rows = data.get("results") if name == "native-range" else data.get("tests")
            require(isinstance(rows, list) and rows and all(isinstance(x, dict) for x in rows), "missing native cases")
            if name == "native-range":
                require(data.get("cases") == len(rows), "native case count mismatch")
    elif name == "production":
        require("ALL CHECKS PASSED" in text and "FAIL " not in text, "production checks did not pass")
    elif name == "incident":
        require("production-binary handoff and production-geometry assertions" in text and "FAIL " not in text,
                "incident checks did not pass")
    elif name == "candidate-abi":
        require(text.count("PASS:") >= 2 and "FAIL:" not in text and "BROKEN" not in text, "ABI checks did not pass")
    else:
        raise ValueError("Unknown release check " + name)


def main():
    p = argparse.ArgumentParser()
    commands = p.add_subparsers(dest="command", required=True)
    env = commands.add_parser("environment")
    env.add_argument("game", type=Path)
    env.add_argument("output", type=Path)
    check = commands.add_parser("check")
    check.add_argument("name")
    check.add_argument("candidate", type=Path)
    check.add_argument("source_commit")
    check.add_argument("extender", type=Path)
    check.add_argument("raw", type=Path)
    check.add_argument("output", type=Path)
    check.add_argument("--scenario", action="append", required=True)
    check.add_argument("--limits", required=True)
    check.add_argument("--producer", action="append", type=Path, required=True)
    check.add_argument("--command-json", action="append", required=True)
    check.add_argument("--exit-code", type=int, required=True)
    a = p.parse_args()
    if a.command == "environment":
        data = environment(a.game)
    else:
        command_runs = [json.loads(s) for s in a.command_json]
        if a.exit_code != 0 or not all(isinstance(c, list) and c and all(isinstance(x, str) and x.strip() for x in c) for c in command_runs):
            raise ValueError("Failed or missing producer command")
        if not all(p.is_file() for p in a.producer):
            raise ValueError("Missing producer file")
        validate_raw(a.name, a.raw, a.candidate, a.extender, a.scenario)
        data = dict(schema="fire-release-check/1", name=a.name, passed=True,
                    candidateSha256=sha(a.candidate), sourceCommit=a.source_commit,
                    scriptExtenderSha256=sha(a.extender),
                    raw=dict(path=str(a.raw.resolve()), sha256=sha(a.raw)),
                    producer=[dict(path=str(p.resolve()), sha256=sha(p)) for p in a.producer],
                    command=command_runs[0], exitCode=a.exit_code,
                    commands=[dict(argv=c, exitCode=a.exit_code) for c in command_runs],
                    scenarios=[dict(name=s, passed=True) for s in a.scenario],
                    limits=a.limits, liveAcceptance="pending author")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"PASS {a.command}: {a.output}")


if __name__ == "__main__":
    main()
