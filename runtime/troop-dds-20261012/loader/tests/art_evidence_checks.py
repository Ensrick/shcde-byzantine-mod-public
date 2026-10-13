"""Source-bound tiny art diagnostics controls; never invokes game/native helpers."""
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

active_out = None
active_inputs = None
active_before = None


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def plain(path):
    path = Path(os.path.abspath(path))
    for ancestor in (path, *path.parents):
        try:
            value = ancestor.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(value.st_mode) or getattr(value, "st_file_attributes", 0) & 0x400:
            raise ValueError("symlink/reparse path refused: " + str(ancestor))
    return path.resolve()


def run(command, log, expected=0):
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log.write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode != expected:
        raise ValueError("exit " + str(result.returncode) + ": see " + str(log))
    return result.stdout


def guard_gate_controls(gate, lines, identity, policy="full"):
    """Parser controls on caller-contract logs; not actual Guard execution proof."""
    suffix = ";guard_faults=0;guard_unreported=0"
    terminal = len(lines) - 1
    parsed = gate.parse(lines[terminal])
    if parsed is None or parsed[2].get("event") != "art-summary":
        raise ValueError("guard controls require an existing terminal Core summary")
    context = parsed[2].get("context", "")
    if not context.endswith(suffix):
        raise ValueError("guard controls require explicit zero-count caller contract")
    prefix = context[:-len(suffix)]

    def summary_context(value):
        changed = lines[:]
        changed[terminal] = re.sub(r'context=("(?:\\.|[^"\\])*"|[^\s"]+)',
                                   lambda unused: "context=" + json.dumps(value), lines[terminal], count=1)
        return changed

    result = [{"name": "ready terminal Summary guard counts zero", "policy": policy,
               "passed": bool(gate.validate(lines, identity, policy)), "actual_guard_execution": False}]
    escaped = 'caller;prefix="quoted"\\path\nnext' + suffix
    if not gate.validate(summary_context(escaped), identity, policy):
        raise ValueError("guard suffix rejected preserved escaped caller prefix")
    result.append({"name": "guard suffix preserves escaped caller prefix", "passed": True})
    contexts = {
        "guard suffix missing": prefix,
        "guard fault nonzero": prefix + ";guard_faults=1;guard_unreported=0",
        "guard unreported nonzero": prefix + ";guard_faults=0;guard_unreported=1",
        "guard suffix duplicated": context + suffix,
        "guard faults field duplicated": prefix + ";guard_faults=0" + suffix,
        "guard unreported field duplicated": prefix + ";guard_unreported=0" + suffix,
        "guard faults negative": prefix + ";guard_faults=-1;guard_unreported=0",
        "guard unreported negative": prefix + ";guard_faults=0;guard_unreported=-1",
        "guard faults signed plus": prefix + ";guard_faults=+0;guard_unreported=0",
        "guard faults nondecimal": prefix + ";guard_faults=0.0;guard_unreported=0",
        "guard unreported nondecimal": prefix + ";guard_faults=0;guard_unreported=zero",
        "guard faults Unicode digit": prefix + ";guard_faults=\u0660;guard_unreported=0",
        "guard unreported Unicode digit": prefix + ";guard_faults=0;guard_unreported=\uff10",
        "guard faults Int64 overflow": prefix + ";guard_faults=9223372036854775808;guard_unreported=0",
        "guard unreported Int64 overflow": prefix + ";guard_faults=0;guard_unreported=9223372036854775808",
        "guard enormous decimal overflow": prefix + ";guard_faults=" + "9" * 5000 + ";guard_unreported=0",
        "guard faults empty": prefix + ";guard_faults=;guard_unreported=0",
        "guard unreported missing": prefix + ";guard_faults=0",
        "guard suffix reversed": prefix + ";guard_unreported=0;guard_faults=0",
        "guard suffix trailing text": context + ";tail=0",
        "guard suffix trailing newline": context + "\n",
    }
    mutations = {name: summary_context(value) for name, value in contexts.items()}
    mutations.update({"helper unavailable leaves no stream": [],
                      "helper unavailable leaves ready stream without summary": lines[:-1]})
    for name, mutated in mutations.items():
        try:
            gate.validate(mutated, identity, policy)
        except (ValueError, KeyError, TypeError) as error:
            result.append({"name": name, "policy": policy, "refused": True, "reason": str(error)})
        else:
            raise ValueError("guard gate control unexpectedly passed: " + name)
    return result


def gate_controls(gate, lines, identity):
    result = [{"name": "exact runtime fixture log", "passed": bool(gate.validate(lines, identity))}]
    phase = next(i for i, line in enumerate(lines) if "event=art-phase" in line)
    mutations = {
        "bootstrap missing": lines[1:],
        "terminal summary missing": lines[:-1],
        "phase dropped": lines[:phase] + lines[phase + 1:],
        "wrong channel": [line.replace("[Info :", "[Debug :") for line in lines],
        "console channel": [line.replace(identity["providers"][0]["source_name"], "Console", 1) for line in lines],
        "unknown tick": [line.replace("tick=123", "tick=unknown") for line in lines],
        "unknown identity": [line.replace("identity_known=1", "identity_known=0") for line in lines],
        "wrong version": [line.replace("ver=art-checks+runtime-attribute", "ver=wrong") for line in lines],
        "missing UTC": [re.sub(r"utc=[^ ]+", "utc=unknown", line) for line in lines],
        "wrong slow threshold": [line.replace("slow=0", "slow=1") if "event=art-phase" in line else line for line in lines],
        "pixel claim": [line.replace("pixels_observed=0", "pixels_observed=1") for line in lines],
        "duplicate field": [line + " tick=123" if i == phase else line for i, line in enumerate(lines)],
        "fault record": [line.replace("kind=counter", "kind=fault") if i == phase else line for i, line in enumerate(lines)],
        "wrong phase kind": [line.replace("kind=counter", "kind=summary") if i == phase else line for i, line in enumerate(lines)],
        "bootstrap pixel claim": [line.replace("pixels_observed=0", "pixels_observed=1") if i == 0 else line for i, line in enumerate(lines)],
        "diagnostic sink failure": [line.replace("sink_failures=0", "sink_failures=1") for line in lines],
        "missing realization": [line.replace("asset=gate-page", "asset=wrong-page") for line in lines],
        "subscriber completion claim": [line.replace("subscriber_completion_verified=0", "subscriber_completion_verified=1") for line in lines],
        "broad SE capability claim": [line.replace("existing-constructed-time-provider;initialization-attempt-observed", "SE-initialization-complete") for line in lines],
        "unknown ready capability": [re.sub(r' tick_capability=("(?:\\.|[^"\\])*"|[^\s"]+)', ' tick_capability=unknown', line) for line in lines],
        "tick reason missing": [re.sub(r' tick_context_reason=("(?:\\.|[^"\\])*"|[^\s"]+)', '', line) for line in lines],
        "tick reason unbounded": [re.sub(r' tick_context_reason=("(?:\\.|[^"\\])*"|[^\s"]+)', ' tick_context_reason='+('x'*129), line) for line in lines],
        "tick reason duplicated": [line+' tick_context_reason=duplicate' for line in lines],
        "truncated after 16": [line for line in lines if not any("asset=additional" + str(i) + " " in line for i in range(16, 20))],
    }
    for name, mutated in mutations.items():
        try:
            gate.validate(mutated, identity)
        except (ValueError, KeyError, TypeError) as error:
            result.append({"name": name, "refused": True, "reason": str(error)})
        else:
            raise ValueError("gate negative control unexpectedly passed: " + name)
    mixed = lines[:1] + ["[Info : unrelated] BZSTAT schema=1 kind=profile plugin=other WARN conflict=1"] + lines[1:]
    if not gate.validate(mixed, identity):
        raise ValueError("other owner's profile stream interfered with art scope")
    result.append({"name": "unrelated owner profile coexistence", "passed": True})
    result.extend(guard_gate_controls(gate, lines, identity))
    return result


def partial_gate_controls(gate, lines, identity):
    result = []
    observed = gate.validate(lines, identity, "partial-preinit")
    if observed["full_art_tick_coverage"]:
        raise ValueError("partial preinit fixture falsely claims full coverage")
    result.append({"name": "explicit partial-preinit policy", "passed": True, "full_art_tick_coverage": False})
    preinit = next(i for i, line in enumerate(lines) if "event=art-phase" in line and "phase=preinit" in line)
    mutations = {
        "no automatic full-to-partial fallback": (lines, identity, "full"),
        "unknown policy": (lines, identity, "automatic"),
        "unknown ready tick": ([line.replace("tick=123", "tick=unknown") if "phase=ready" in line else line for line in lines], identity, "partial-preinit"),
        "preinit native upload": ([line.replace("stage=read", "stage=upload") if i == preinit else line for i, line in enumerate(lines)], identity, "partial-preinit"),
        "preinit native realization": ([line.replace("event=art-phase", "event=art-realization").replace("stage=read", "stage=realization").replace("result=ok", "result=ready") if i == preinit else line for i, line in enumerate(lines)], identity, "partial-preinit"),
        "preinit fake ready tick": ([line.replace("tick=unknown", "tick=0") if i == preinit else line for i, line in enumerate(lines)], identity, "partial-preinit"),
        "preinit relabelled on dispatch": ([line.replace("phase=preinit", "phase=ready").replace("tick=unknown", "tick=123") if i == preinit else line for i, line in enumerate(lines)], identity, "partial-preinit"),
        "ready transition missing": ([line for line in lines if "event=art-tick-ready" not in line], identity, "partial-preinit"),
        "ready transition duplicated": (lines[:1] + [line for line in lines if "event=art-tick-ready" in line] + lines[1:], identity, "partial-preinit"),
        "preinit count mismatch": ([line.replace("preinit_operations=", "preinit_operations=9") if "event=art-summary" in line else line for line in lines], identity, "partial-preinit"),
        "partial claims full coverage": ([line.replace("full_art_tick_coverage=0", "full_art_tick_coverage=1") for line in lines], identity, "partial-preinit"),
        "partial claims observed state": ([line.replace("state=partial-preinit", "state=observed") for line in lines], identity, "partial-preinit"),
        "preinit cannot satisfy required native stage": (lines, {**identity, "providers": [{**identity["providers"][0], "required_stages": ["metadata"]}]}, "partial-preinit"),
        "missing known preinit allowlist": (lines, {**identity, "providers": [{**identity["providers"][0], "preinit_stages": []}]}, "partial-preinit"),
        "allowlist cannot permit native stages": (lines, {**identity, "providers": [{**identity["providers"][0], "preinit_stages": ["metadata", "read", "hash", "upload"]}]}, "partial-preinit"),
    }
    for name, (mutated, contract, policy) in mutations.items():
        try:
            gate.validate(mutated, contract, policy)
        except (ValueError, KeyError, TypeError) as error:
            result.append({"name": name, "refused": True, "reason": str(error)})
        else:
            raise ValueError("partial gate negative control unexpectedly passed: " + name)
    result.extend(guard_gate_controls(gate, lines, identity, "partial-preinit"))
    return result


def summary_gate_controls(gate, lines, identity):
    result = [{"name": "actual Summary mode fixture", "passed": bool(gate.validate(lines, identity))}]
    mutations = {
        "silent sample stop removal": [line for line in lines if "event=art-sample-stop" not in line],
        "sample stop limit change": [line.replace("sample_limit=0", "sample_limit=16") for line in lines],
        "sample stop count mismatch": [line.replace("sample_stops=1", "sample_stops=0") for line in lines],
        "negative suppressed count": [line.replace("suppressed=2", "suppressed=-2") for line in lines],
    }
    for name, mutated in mutations.items():
        try:
            gate.validate(mutated, identity)
        except (ValueError, KeyError, TypeError) as error:
            result.append({"name": name, "refused": True, "reason": str(error)})
        else:
            raise ValueError("Summary gate control unexpectedly passed: " + name)
    result.extend(guard_gate_controls(gate, lines, identity))
    return result


def main():
    global active_out, active_inputs, active_before
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--stack", required=True, type=Path)
    parser.add_argument("--cecil", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--old-art", type=Path, help="Preserved fe9638 helper for same-input delayed registry RED/GREEN.")
    parser.add_argument("--old-time-art", type=Path, help="Preserved18610 helper for creating tick consumer RED/GREEN.")
    args = parser.parse_args()
    source, stack, cecil, out = map(plain, (args.source, args.stack, args.cecil, args.out))
    if plain(__file__) != source / "tests/art_evidence_checks.py":
        raise ValueError("executed runner is not the exact requested source")
    repo = source.parents[2]
    namespace = plain(repo / "_work/bc7-dds-20261012/review/loader")
    if out.parent != namespace or not out.name.startswith("art-evidence-"):
        raise ValueError("fresh owned private art evidence output required")
    try:
        out.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ValueError("output already exists")
    names = ("ArtEvidence.cs", "DdsTexture.cs", "DdsHeader.cs", "Helpers.csproj", "ART_EVIDENCE.md",
             "tests/BoundaryStubs.cs", "tests/ArtEvidenceBoundaryStubs.cs", "tests/ArtEvidenceChecks.cs",
             "tests/ArtEvidenceChecks.csproj", "tests/ArtEvidenceApiChecks.cs", "tests/ArtEvidenceApiChecks.csproj",
             "tests/art_log_gate.py", "tests/art_evidence_checks.py", "tests/DelayedRegistryChecks.cs", "tests/DelayedRegistryChecks.csproj",
             "ArtTimeCapability.cs", "tests/art_time_contract.json", "tests/ArtTimeCapabilityBoundaryStub.cs",
             "tests/TimeConsumerRedGreen.cs", "tests/TimeConsumerRedGreen.csproj", "tests/ArtIdentityBoundaryStub.cs")
    inputs = {"source/" + name: plain(source / name) for name in names}
    inputs["source/FastHash.cs"] = plain(source.parents[1] / "startup-hash-20261012/FastHash.cs")
    old_art = plain(args.old_art or repo / "_work/bc7-dds-20261012/review/loader/art-evidence-checks-5/source-snapshot/runtime/troop-dds-20261012/loader/ArtEvidence.cs")
    inputs["source/archived_ArtEvidence.cs"] = old_art
    old_time_art = plain(args.old_time_art or repo / "_work/bc7-dds-20261012/review/loader/time-consumer-before-85fff/ArtEvidence.cs")
    inputs["source/archived_TimeArtEvidence.cs"] = old_time_art
    managed = stack / "Stronghold Crusader Definitive Edition_Data/Managed"
    for name, path in {"bepinex": stack / "BepInEx/core/BepInEx.dll",
                       "se": stack / "BepInEx/plugins/000shcdese/SHCDESE.dll",
                       "unity_core": managed / "UnityEngine.CoreModule.dll",
                       "unity_facade": managed / "UnityEngine.dll", "cecil": cecil,
                       "dotnet": Path(shutil.which("dotnet") or "missing-dotnet"), "python": Path(sys.executable)}.items():
        inputs["dependency/" + name] = plain(path)
    initial = {name: sha(path) for name, path in inputs.items()}
    pins = {"dependency/bepinex": "8255b28902886085c578b9e427d3073c97002db85176d2090cdeda90ef14ce70",
            "dependency/se": "b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780"}
    pins["source/archived_ArtEvidence.cs"] = "fe9638b61ab4afad2460c750384ffe1e78a0848ed2084371ba56c502c24335d0"
    pins["source/archived_TimeArtEvidence.cs"] = "18610af64b03683d9b759b4eec2b2b84bed01ca9811058aa5809f2d4b36478a4"
    if any(initial[name] != digest for name, digest in pins.items()):
        raise ValueError("captured public API identity changed")
    out.mkdir()
    active_out, active_inputs, active_before = out, inputs, initial
    (out / "initial.json").write_text(json.dumps({"schema": "troop_art_checks_initial/1", "before": initial,
        "paths": {name: str(path) for name, path in inputs.items()}}, indent=2) + "\n", encoding="utf-8")
    snapshot_repo = out / "source-snapshot"
    snapshot_inputs = {}
    for name, path in inputs.items():
        if name.startswith("source/"):
            # Explicit historical source inputs are hash-pinned and may be
            # outside an immutable committed archive export.
            target = snapshot_repo / path.relative_to(repo) if path.is_relative_to(repo) else snapshot_repo / "archived" / name.removeprefix("source/")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            if sha(target) != initial[name]:
                raise ValueError("source changed while freezing exact bytes")
            snapshot_inputs[name] = target
    frozen_source = snapshot_repo / source.relative_to(repo)
    helper = out / "helper"
    run(["dotnet", "build", str(frozen_source / "Helpers.csproj"), "-c", "Release", "--nologo",
         f"-p:HelperWork={helper}", f"-p:StackPath={stack}", f"-p:ManagedPath={managed}"], out / "helper-build.log")
    helper_dll = helper / "bin/ByzantineTroopDds.Helpers.dll"
    helper_hash = sha(helper_dll)
    executed_modules = {str(helper_dll): helper_hash}
    api = out / "api"
    run(["dotnet", "build", str(frozen_source / "tests/ArtEvidenceApiChecks.csproj"), "-c", "Release", "--nologo",
         f"-p:TestWork={api}", f"-p:CecilPath={cecil}"], out / "api-build.log")
    api_dll = api / "bin/ArtEvidenceApiChecks.dll"
    api_hash = sha(api_dll)
    executed_modules[str(api_dll)] = api_hash
    api_receipt = json.loads(run(["dotnet", str(api_dll), str(helper_dll), str(stack), str(frozen_source / "tests/art_time_contract.json")], out / "api-checks.log"))
    if sha(api_dll) != api_hash or sha(helper_dll) != helper_hash or not api_receipt["passed"]:
        raise ValueError("metadata checker/helper module changed or failed")
    spec = importlib.util.spec_from_file_location("owned_art_log_gate", frozen_source / "tests/art_log_gate.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    runs = []
    for provider in ("ByzantineUnits", "ByzantineTeamHeraldry"):
        work = out / provider
        run(["dotnet", "build", str(frozen_source / "tests/ArtEvidenceChecks.csproj"), "-c", "Release", "--nologo",
             f"-p:TestWork={work}", f"-p:Provider={provider}"], out / (provider + "-build.log"))
        module = work / ("bin/" + provider + ".dll")
        module_before = sha(module)
        executed_modules[str(module)] = module_before
        fixtures = work / "fixtures"
        result = run(["dotnet", str(module), str(fixtures)], out / (provider + "-checks.log"))
        match = re.search(r"ART EVIDENCE CHECKS PASS: ([0-9]+)", result)
        if not match or sha(module) != module_before:
            raise ValueError("actual control module changed or missing PASS")
        identity = json.loads((fixtures / "identity.json").read_text(encoding="utf-8"))
        if identity["providers"][0]["sha256"] != module_before:
            raise ValueError("runtime computed DLL identity differs from executed module")
        lines = (fixtures / "good.log").read_text(encoding="utf-8").splitlines()
        controls = gate_controls(gate, lines, identity)
        partial_lines = (fixtures / "partial.log").read_text(encoding="utf-8").splitlines()
        partial_identity = json.loads((fixtures / "partial-identity.json").read_text(encoding="utf-8"))
        if partial_identity["providers"][0]["sha256"] != module_before:
            raise ValueError("partial evidence identity differs from actual executed module")
        partial_controls = partial_gate_controls(gate, partial_lines, partial_identity)
        summary_controls = []
        if provider == "ByzantineUnits":
            summary_identity = json.loads((fixtures / "summary-identity.json").read_text(encoding="utf-8"))
            if summary_identity["providers"][0]["sha256"] != module_before:
                raise ValueError("Summary evidence identity differs from actual executed module")
            summary_controls = summary_gate_controls(gate, (fixtures / "summary.log").read_text(encoding="utf-8").splitlines(), summary_identity)
        runs.append({"provider": provider, "checks": int(match[1]), "gate_controls": controls,
                     "partial_gate_controls": partial_controls, "summary_gate_controls": summary_controls,
                     "module_sha256_before_and_after": module_before,
                     "actual_log_sha256": sha(fixtures / "good.log"), "actual_identity_sha256": sha(fixtures / "identity.json"),
                     "partial_log_sha256": sha(fixtures / "partial.log"), "partial_identity_sha256": sha(fixtures / "partial-identity.json"),
                     "summary_log_sha256": sha(fixtures / "summary.log") if summary_controls else None,
                     "summary_identity_sha256": sha(fixtures / "summary-identity.json") if summary_controls else None})
    delayed = []
    for label, art, expected in (("old-RED", snapshot_inputs["source/archived_ArtEvidence.cs"], 17), ("new-GREEN", frozen_source / "ArtEvidence.cs", 0)):
        work = out / ("delayed-registry-" + label)
        run(["dotnet", "build", str(frozen_source / "tests/DelayedRegistryChecks.csproj"), "-c", "Release", "--nologo",
             f"-p:TestWork={work}", f"-p:ArtSource={art}"], out / ("delayed-" + label + "-build.log"))
        module = work / "bin/ByzantineUnits.dll"
        digest = sha(module)
        executed_modules[str(module)] = digest
        result = run(["dotnet", str(module)], out / ("delayed-" + label + ".log"), expected)
        if sha(module) != digest or "early=False recovered=" + ("False" if expected else "True") not in result:
            raise ValueError("delayed registry replay result/module changed")
        delayed.append({"label": label, "art_source_sha256": sha(art), "actual_exit": expected,
                        "module_sha256_before_and_after": digest, "same_control_source_sha256": sha(frozen_source / "tests/DelayedRegistryChecks.cs")})
    time_consumers = []
    for label, art, define, expected in (("old-RED", snapshot_inputs["source/archived_TimeArtEvidence.cs"], "OLD_TIME_CONSUMER", 17),
                                        ("new-GREEN", frozen_source / "ArtEvidence.cs", "NEW_TIME_CONSUMER", 0)):
        work = out / ("time-consumer-" + label)
        run(["dotnet", "build", str(frozen_source / "tests/TimeConsumerRedGreen.csproj"), "-c", "Release", "--nologo",
             f"-p:TestWork={work}", f"-p:ArtSource={art}", f"-p:ConsumerDefine={define}"], out / ("time-consumer-" + label + "-build.log"))
        module = work / "bin/ByzantineUnits.dll";digest = sha(module);executed_modules[str(module)] = digest
        result = run(["dotnet", str(module), str(work / "fixtures")], out / ("time-consumer-" + label + ".log"), expected)
        if sha(module) != digest or "TIME_CONSUMER noncreating=" + ("False" if expected else "True") not in result:
            raise ValueError("creating tick consumer RED/GREEN or exact module differs")
        if not expected and "returned_delegate_unknown=True original_publication=True" not in result:
            raise ValueError("actual returned-delegate consumer failure boundary missing")
        callback_gate_refused = False
        if not expected:
            fault_lines = (work / "fixtures/callback-throw.log").read_text().splitlines()
            fault_identity = {"schema":"troop_art_log_expected/1","providers":[{"plugin":"time.guid","ver":"time-consumer-source-control",
                              "sha256":digest,"source_name":"time friendly","owner_kind":"plugin","required_stages":["realization"],"realizations":["returned-delegate-throw"]}]}
            try:
                gate.validate(fault_lines, fault_identity)
            except ValueError:
                callback_gate_refused = True
            if not callback_gate_refused:
                raise ValueError("strict full gate accepted actual returned-delegate capture fault")
        time_consumers.append({"label": label, "art_source_sha256": sha(art), "actual_exit": expected,
                               "module_sha256_before_and_after": digest, "same_control_source_sha256": sha(frozen_source / "tests/TimeConsumerRedGreen.cs"),
                               "actual_callback_fault_strict_gate_refused": callback_gate_refused,
                               "original_publication_boundary": "owned scalar double; actual ArtEvidence Capture consumer, no native pixels"})
    final = {name: sha(path) for name, path in inputs.items()}
    snapshot_final = {name: sha(path) for name, path in snapshot_inputs.items()}
    if initial != final or any(snapshot_final[name] != initial[name] for name in snapshot_final):
        raise ValueError("source/dependency mutation during run")
    final_modules = {name: sha(Path(name)) for name in executed_modules}
    if final_modules != executed_modules:
        raise ValueError("compiled metadata/managed-control module mutated before final receipt")
    receipt = {"schema": "troop_art_evidence_checks/1", "passed": True, "sources_and_dependencies_stable": True,
               "source_and_module_identities_stable": True, "before": initial, "after": final,
               "paths": {name: str(path) for name, path in inputs.items()}, "actual_public_api_link": api_receipt,
               "exact_source_snapshot_used_for_compilation_and_gate": True, "snapshot_sha256": snapshot_final,
               "helper_sha256_before_and_after": helper_hash, "api_checker_sha256_before_and_after": api_hash,
               "executed_module_sha256_before": executed_modules, "executed_module_sha256_after": final_modules,
               "runs": runs, "delayed_registry_red_green": delayed, "time_consumer_red_green": time_consumers,
               "managed_doubles": "named BepInEx/SE/Unity boundaries; no game/native helper invoked",
               "provider_integration": False, "native_pixel_frame_profile_acceptance": False}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "receipt": str(out / "receipt.json"),
                      "runs": [{"provider": r["provider"], "checks": r["checks"], "gate_controls": len(r["gate_controls"]),
                                "partial_gate_controls": len(r["partial_gate_controls"])} for r in runs], "delayed_registry_red_green": delayed}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        if active_out is not None:
            after = {name: sha(path) if path.is_file() else "missing" for name, path in active_inputs.items()}
            (active_out / "failure.json").write_text(json.dumps({"schema": "troop_art_evidence_failure/1", "passed": False,
                "reason": str(error), "before": active_before, "after": after,
                "sources_and_dependencies_stable": active_before == after}, indent=2) + "\n", encoding="utf-8")
        raise
