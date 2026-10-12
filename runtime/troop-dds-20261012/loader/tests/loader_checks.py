"""Compile the actual DDS helper and a declared source adapter, without a game launch.

The adapter replaces only DeferredArt.LoadTexture. Production IL transform coverage,
real Pfim decoding, native Unity upload/destruction and visual fidelity are separate
release/author gates. The original source is RED because its PNG path cannot upload DDS.
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, out, expected=0):
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out.write_text(result.stdout + result.stderr, encoding="utf-8")
    if expected is not None and result.returncode != expected:
        raise RuntimeError(f"Exit {result.returncode}: {command}; see {out}")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--stack", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    source, stack, out = args.source.resolve(), args.stack.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    core = source.parents[1] / "startup-art-20261012/DeferredArt.cs"
    managed = stack / "Stronghold Crusader Definitive Edition_Data/Managed"
    helper_work = out / "helper-build"
    run(["dotnet", "build", str(source / "Helpers.csproj"), "-c", "Release", "--nologo",
         f"-p:HelperWork={helper_work}", f"-p:StackPath={stack}", f"-p:ManagedPath={managed}"],
        out / "helper-build.log")

    original = core.read_text(encoding="utf-8-sig")
    begin = original.index("        private static Texture2D LoadTexture(")
    end = original.index("        private static Sprite MakeSprite(", begin)
    if "new Texture2D(2, 2, TextureFormat.RGBA32, false)" not in original[begin:end]:
        raise RuntimeError("Original source seam changed; inspect before adapting.")
    replacement = """        private static Texture2D LoadTexture(Page page, string path, string hash, string name)
        {
            totals.FileReads++;
            byte[] data = ByzantineTroopDds.DdsTexture.ReadVerified(path, hash, page.Width, page.Height);
            Texture2D texture = null;
            try
            {
                totals.DecodeAttempts++;
                texture = ByzantineTroopDds.DdsTexture.Upload(data, page.Width, page.Height, name);
                totals.TextureAllocations++;
                ByzantineTeamHeraldry.StandingPreview.SetContext(Path.GetDirectoryName(path));
                ByzantineTeamHeraldry.SpriteArtwork.CaptureBytes(texture, data);
                return texture;
            }
            catch { Destroy(texture); throw; }
        }

"""
    green = original[:begin] + replacement + original[end:]
    runs = []
    for name, body, unit_loader, red in [("original-red", original, True, True),
                                          ("units-green", green, True, False),
                                          ("preview-green", green, False, False)]:
        work = out / name
        work.mkdir(exist_ok=True)
        (work / "DeferredArt.Adapter.cs").write_text(body, encoding="utf-8")
        run(["dotnet", "build", str(source / "tests/LoaderChecks.csproj"), "-c", "Release", "--nologo",
             f"-p:TestWork={work}", f"-p:UnitLoader={str(unit_loader).lower()}"], work / "build.log")
        result = run(["dotnet", str(work / "bin/LoaderChecks.dll"), str(work / "fixtures")],
                     work / "checks.log", expected=None if red else 0)
        if red:
            if result.returncode == 0 or "PNG decode forbidden in DDS fixture" not in result.stdout + result.stderr:
                raise RuntimeError("Original source did not produce the expected DDS regression RED.")
            runs.append({"name": name, "expected_red": True, "exit": result.returncode})
        else:
            match = re.search(r"LOADER CHECKS PASS: (\d+)", result.stdout)
            if not match:
                raise RuntimeError("Candidate success count missing.")
            runs.append({"name": name, "passed": True, "checks": int(match.group(1))})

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
    }
    (out / "receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "runs": runs, "receipt": str(out / "receipt.json")}, indent=2))


if __name__ == "__main__":
    main()
