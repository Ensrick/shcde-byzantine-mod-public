"""Compile the actual DDS helper and current DeferredArt, without a game launch.

GREEN compiles current DeferredArt unchanged. RED substitutes only its LoadTexture
with the authenticated historical PNG method. Production IL transform coverage, real
Pfim decoding, native Unity upload/destruction and visual fidelity are separate gates.
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, out, expected=0, cwd=None):
    with out.open("wb") as output:
        result = subprocess.run([str(value) for value in command], cwd=cwd,
                                creationflags=subprocess.CREATE_NO_WINDOW,
                                stdout=output, stderr=subprocess.STDOUT)
    result.stdout = out.read_text(encoding="utf-8", errors="replace")
    result.stderr = ""
    if expected is not None and result.returncode != expected:
        raise RuntimeError(f"Exit {result.returncode}: {command}; see {out}")
    return result


def offline_build(args, project, work, properties, log, out, capture_target):
    """Reuse the transform's serial offline build and actual Csc capture seam."""
    work.mkdir(parents=True, exist_ok=True)
    capture = work / "compile-capture"
    capture.mkdir(exist_ok=False)
    common = [
        "-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
        "-p:UseSharedCompilation=false", "-p:BuildInParallel=false", "-p:TreatWarningsAsErrors=true",
        "-p:NuGetAudit=false", "-p:RestoreFallbackFolders=",
        "-p:RestoreUseStaticGraphEvaluation=false", *properties]
    run([args.dotnet_host, "restore", project, "--disable-parallel", "--no-cache",
         "--configfile", args.offline_config, "--packages", args.nuget_packages, *common],
        work / "restore.log", cwd=out)
    run([args.dotnet_host, "build", project, "-c", "Release", "--nologo", "-v", "q",
         "--no-restore", "--disable-build-servers", "-m:1", "-nr:false", *common,
         "-p:CustomAfterMicrosoftCSharpTargets=" + str(capture_target),
         "-p:ProvideCommandLineArgs=true", "-p:SkipCompilerExecution=false",
         "-p:FixtureWork=" + work.as_posix(), "-p:FixtureCaptureRoot=" + capture.as_posix()],
        log, cwd=out)
    for name in ("files.b64", "args.b64"):
        sidecar = capture / name
        if not sidecar.is_file() or not 0 < sidecar.stat().st_size <= 2 * 1024 * 1024:
            raise RuntimeError("Actual bounded Csc source/argument capture is required")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--stack", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--dotnet-host", required=True, type=Path)
    parser.add_argument("--offline-config", required=True, type=Path)
    parser.add_argument("--nuget-packages", required=True, type=Path)
    parser.add_argument("--sdk-version", required=True)
    parser.add_argument("--runtime-version", required=True)
    args = parser.parse_args()
    source, stack, out = args.source.resolve(), args.stack.resolve(), args.out.resolve()
    args.dotnet_host, args.offline_config, args.nuget_packages = (
        value.resolve() for value in (args.dotnet_host, args.offline_config, args.nuget_packages))
    if not args.dotnet_host.is_file() or not args.offline_config.is_file() or not args.nuget_packages.is_dir():
        raise RuntimeError("Declared offline build prerequisites are missing")
    if not all(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value)
               for value in (args.sdk_version, args.runtime_version)):
        raise RuntimeError("Exact stable SDK/runtime versions are required")
    if (out.exists() or out.is_relative_to(source) or source.is_relative_to(out)
            or out.is_relative_to(stack) or stack.is_relative_to(out)):
        raise RuntimeError("Fresh isolated adapter output outside source/stack is required")
    capture_target = source.parent / "fixtures/CaptureFixtureCompilerInputs.targets"
    if not capture_target.is_file():
        raise RuntimeError("Committed fixture compiler capture target is required")
    out.mkdir(parents=True, exist_ok=False)
    (out / "global.json").write_text(json.dumps({"sdk": {
        "version": args.sdk_version, "rollForward": "disable", "allowPrerelease": False}}, indent=2) + "\n",
        encoding="utf-8")
    core = source.parents[1] / "startup-art-20261012/DeferredArt.cs"
    managed = stack / "Stronghold Crusader Definitive Edition_Data/Managed"
    helper_work = out / "helper-build"
    offline_build(args, source / "Helpers.csproj", helper_work,
        [f"-p:HelperWork={helper_work}", f"-p:StackPath={stack}", f"-p:ManagedPath={managed}"],
        out / "helper-build.log", out, capture_target)

    current = core.read_bytes().decode("utf-8")
    begin = current.index("        private static Texture2D LoadTexture(")
    end = current.index("        private static Sprite MakeSprite(", begin)
    current_method = current[begin:end].replace("\r\n", "\n")
    if hashlib.sha256(current_method.encode("utf-8")).hexdigest() != "5d79d0fd7adf03c42a02c3a5b23085604c75db66c25b5d04ce3f83b471e629f6":
        raise RuntimeError("Current DDS source seam changed; inspect before adapting.")
    # Exact LF method from commit69fdbcf9cc4c522486a9c3aca10edcd774117a95,
    # runtime/startup-art-20261012/DeferredArt.cs (Git source SHA256 a65a95a2fe6d0b4c43df8c0892b0b4a412edc6c452360fccafc0e5bcee11d584).
    # Only this method is substituted for the declared legacy-PNG negative control.
    historical_png = """        private static Texture2D LoadTexture(Page page, string path, string hash, string name)
        {
            // Neither bytes nor a verified-atlas object enter descriptor state.
            totals.FileReads++;
            byte[] png = File.ReadAllBytes(path);
            using (SHA256 sha = SHA256.Create())
                if (!string.Equals(BitConverter.ToString(sha.ComputeHash(png)).Replace("-", ""), hash,
                    StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Deferred art asset hash changed: " + name);
            Texture2D texture = null;
            try
            {
                texture = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                totals.TextureAllocations++;
                texture.name = name; texture.filterMode = FilterMode.Point; texture.wrapMode = TextureWrapMode.Clamp;
                totals.DecodeAttempts++;
                if (!texture.LoadImage(png, true)) throw new InvalidDataException("Unity could not decode " + name);
                if (texture.width != page.Width || texture.height != page.Height)
                    throw new InvalidDataException("Decoded art dimensions changed: " + name);
                Keep(texture);
                // The heraldry integration has thread-local folder identity. Loading another
                // bank between metadata and demand must never change this page's identity.
                ByzantineTeamHeraldry.StandingPreview.SetContext(Path.GetDirectoryName(path));
                ByzantineTeamHeraldry.SpriteArtwork.CaptureBytes(texture, png);
                return texture;
            }
            catch { Destroy(texture); throw; }
        }

"""
    historical_method_sha = hashlib.sha256(historical_png.encode("utf-8")).hexdigest()
    if historical_method_sha != "ea41c53b05aa8dd0e1207ba972444b03485ecfc58bb158f2fca7f25a3631326f":
        raise RuntimeError("Captured historical PNG method changed")
    newline = "\r\n" if "\r\n" in current else "\n"
    original = current[:begin] + historical_png.replace("\n", newline) + current[end:]
    green = current
    runs = []
    for name, body, unit_loader, red in [("original-red", original, True, True),
                                          ("units-green", green, True, False),
                                          ("preview-green", green, False, False)]:
        work = out / name
        work.mkdir(exist_ok=True)
        (work / "DeferredArt.Adapter.cs").write_bytes(body.encode("utf-8"))
        offline_build(args, source / "tests/LoaderChecks.csproj", work,
            [f"-p:TestWork={work}", f"-p:UnitLoader={str(unit_loader).lower()}",
             "-p:RuntimeFrameworkVersion=" + args.runtime_version, "-p:TargetLatestRuntimePatch=true"],
            work / "build.log", out, capture_target)
        result = run([args.dotnet_host, str(work / "bin/LoaderChecks.dll"), str(work / "fixtures")],
                     work / "checks.log", expected=None if red else 0, cwd=out)
        if red:
            if result.returncode == 0 or "PNG decode forbidden in DDS fixture" not in result.stdout + result.stderr:
                raise RuntimeError("Original source did not produce the expected DDS regression RED.")
            runs.append({"name": name, "expected_red": True, "exit": result.returncode})
        else:
            match = re.search(r"LOADER CHECKS PASS: (\d+)", result.stdout)
            if not match:
                raise RuntimeError("Candidate success count missing.")
            runs.append({"name": name, "passed": True, "checks": int(match.group(1))})

    compiled_sources = {name: sha(out / name / "DeferredArt.Adapter.cs")
                        for name in ("original-red", "units-green", "preview-green")}
    if any(compiled_sources[name] != sha(core) for name in ("units-green", "preview-green")):
        raise RuntimeError("Current GREEN DeferredArt source bytes changed")
    inputs = {str(path.relative_to(source)): sha(path) for path in source.rglob("*") if path.is_file()}
    report = {
        "schema": "troop_dds_loader_checks/1", "passed": True, "runs": runs,
        "actual_helper_source_compiled": True, "exact_se_reference_compile": True,
        "source_adapter_fixture": True, "installed_transform_coverage": False,
        "native_unity_se_heraldry_boundaries": "declared managed stubs; no GPU, Pfim decode or native texture lifetime",
        "pixel_fidelity_orientation_acceptance": "not established by structural upload-boundary tests",
        "contracts": ["strict_header_and_payload", "source_adapter_red_green", "both_wrapper_aliases",
                      "fast_hash_integrity", "no_png_fallback", "single_mip_compressed_nonreadable",
                      "gpu_capability_refusal", "alpha_row_buffer_unchanged", "logical_frame_rect_padding",
                      "format_specific_single_mip_cache_payload_accounting",
                      "heraldry_context_and_dds_hash", "all_seven_material_bindings", "terminal_retry_memoization",
                      "partial_resource_rollback", "owner_thread_guard", "owned_alias_disposal"],
        "inputs": inputs, "deferred_art_source_sha256": sha(core),
        "fast_hash_source_sha256": sha(source.parents[1] / "startup-hash-20261012/FastHash.cs"),
        "stack": {"se_sha256": sha(stack / "BepInEx/plugins/000shcdese/SHCDESE.dll"),
                  "unity_core_sha256": sha(managed / "UnityEngine.CoreModule.dll")},
        "helper_dll_sha256": sha(helper_work / "bin/ByzantineTroopDds.Helpers.dll"),
        "source_control": {
            "green_current_deferred_art_compiled_byte_identical": True,
            "green_current_source_sha256": sha(core),
            "current_load_texture_lf_sha256": hashlib.sha256(current_method.encode("utf-8")).hexdigest(),
            "red_kind": "current source with only LoadTexture replaced by captured historical PNG method",
            "red_is_whole_installed_original": False,
            "historical_origin_commit": "69fdbcf9cc4c522486a9c3aca10edcd774117a95",
            "historical_origin_path": "runtime/startup-art-20261012/DeferredArt.cs",
            "historical_source_git_sha256": "a65a95a2fe6d0b4c43df8c0892b0b4a412edc6c452360fccafc0e5bcee11d584",
            "historical_method_lf_sha256": historical_method_sha,
            "compiled_adapter_sources": compiled_sources},
        "offline_build": {"dotnet_host_sha256": sha(args.dotnet_host),
                          "offline_config_sha256": sha(args.offline_config),
                          "sdk": args.sdk_version, "runtime": args.runtime_version,
                          "capture_target_sha256": sha(capture_target),
                          "compiler_captures": {str(path.relative_to(out)).replace("\\", "/"): sha(path)
                              for work in (helper_work, *(out / name for name in
                                  ("original-red", "units-green", "preview-green")))
                              for path in (work / "compile-capture/files.b64", work / "compile-capture/args.b64")}},
    }
    (out / "receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "runs": runs, "receipt": str(out / "receipt.json")}, indent=2))


if __name__ == "__main__":
    main()
