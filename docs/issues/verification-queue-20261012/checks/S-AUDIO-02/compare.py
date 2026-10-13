"""Read-only: compare installed bank clips (banks.json from parse_banks.py) against
(a) Required tables transcribed from the installed-DLL decompile, (b) native carrier WAV inventory,
(c) committed master WAVs (file sha vs replacement manifest; data-chunk PCM sha vs bank PCM)."""
import hashlib, json, os, struct, sys

REPO = r"C:\Users\danjo\source\repos\shcde-byzantine-mod"
TROOPS = r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\Stronghold Crusader Definitive Edition_Data\StreamingAssets\EnglishSpeech\Troops"
banks = json.load(open(sys.argv[1], encoding="utf-8"))
manifest = json.load(open(os.path.join(REPO, r"art\voices\replacements_20261008\manifest.json"), encoding="utf-8"))
expected_master = dict(manifest["protectedMasters"])
for e in manifest["entries"]:
    expected_master[e["masterPath"]] = e["masterSHA256"]

# unit -> (folder, carrier prefix, clip prefix, Required list exactly as decompiled, recruit_in_required)
def fam(prefix, clip, names):
    return [clip + n[len(prefix):] for n in names]

REQ = {
    "Sentinel": ("sentinel", "Arch_", fam("Arch_", "Sentinel_", ["Arch_s1.wav","Arch_s2.wav","Arch_s3.wav","Arch_s4.wav","Arch_s5.wav","Arch_s6.wav","Arch_m1.wav","Arch_m2.wav","Arch_m3.wav","Arch_m4.wav","Arch_m5.wav","Arch_ATK_EQP1.wav","Arch_ATKA1.wav","Arch_ATKH1.wav","Arch_ATKM1.wav","Arch_ATKM2.wav","Arch_ATKM3.wav","Arch_ATKM4.wav","Arch_ATKNT.wav","Arch_Light_Pitch1.wav","Arch_Disband1.wav","Arch_Moat1.wav","Arch_Moat2.wav","Arch_Moat3.wav"])),
    "Vanguard": ("vanguard", "Bedouin_", fam("Bedouin_", "Vanguard_", ["Bedouin_S1.wav","Bedouin_S2.wav","Bedouin_S3.wav","Bedouin_S4.wav","Bedouin_S5.wav","Bedouin_S6.wav","Bedouin_M1.wav","Bedouin_M2.wav","Bedouin_M3.wav","Bedouin_M4.wav","Bedouin_M5.wav","Bedouin_ATKS1.wav","Bedouin_ATKS2.wav","Bedouin_ATKS3.wav","Bedouin_ATKS4.wav","Bedouin_ATKW1.wav","Bedouin_ATKW2.wav","Bedouin_ATKW3.wav","Bedouin_ATKW4.wav","Bedouin_Disband1.wav","Bedouin_Moat1.wav","Bedouin_Moat2.wav","Bedouin_Moat3.wav"])),
    "Varangian": ("varangian", "Sword_", fam("Sword_", "Varangian_", ["Sword_s1.wav","Sword_s2.wav","Sword_s3.wav","Sword_s4.wav","Sword_s5.wav","Sword_s6.wav","Sword_m1.wav","Sword_m2.wav","Sword_m3.wav","Sword_m4.wav","Sword_m5.wav","Sword_ATKW1.wav","Sword_ATKW2.wav","Sword_ATKW3.wav","Sword_ATKW4.wav","Sword_Disband1.wav","Sword_Moat1.wav","Sword_Moat2.wav","Sword_Moat3.wav"])),
    "IconBearer": ("icon_bearer", "Healer_", fam("Healer_", "IconBearer_", ["Healer_S1.wav","Healer_S2.wav","Healer_S3.wav","Healer_S4.wav","Healer_S5.wav","Healer_S6.wav","Healer_M1.wav","Healer_M2.wav","Healer_M3.wav","Healer_M4.wav","Healer_M5.wav","Healer_ATKS1.wav","Healer_ATKS2.wav","Healer_ATKS3.wav","Healer_ATKS4.wav","Healer_Heal1.wav","Healer_Heal2.wav","Healer_Heal3.wav","Healer_Heal4.wav","Healer_Disband1.wav","Healer_Moat1.wav","Healer_Moat2.wav","Healer_Moat3.wav"])),
    "FireSiphoner": ("fire_siphoner", "Agrenadier_", fam("Agrenadier_", "FireSiphoner_", ["Agrenadier_S1.wav","Agrenadier_S2.wav","Agrenadier_S3.wav","Agrenadier_S4.wav","Agrenadier_S5.wav","Agrenadier_S6.wav","Agrenadier_M1.wav","Agrenadier_M2.wav","Agrenadier_M3.wav","Agrenadier_M4.wav","Agrenadier_M5.wav","Agrenadier_ATKH1.wav","Agrenadier_ATKM1.wav","Agrenadier_ATKM2.wav","Agrenadier_ATKM3.wav","Agrenadier_ATKM4.wav","Agrenadier_Disband1.wav","Agrenadier_Moat1.wav"])),
    "Cataphract": ("cataphract", "Knight_", fam("Knight_", "Cataphract_", ["Knight_s1.wav","Knight_s2.wav","Knight_s3.wav","Knight_s4.wav","Knight_s5.wav","Knight_s6.wav","Knight_m1.wav","Knight_m2.wav","Knight_m3.wav","Knight_m4.wav","Knight_m5.wav","Knight_ATKW1.wav","Knight_ATKW2.wav","Knight_ATKW3.wav","Knight_ATKW4.wav","Knight_Disband1.wav","Knight_Moat1.wav","Knight_Moat2.wav","Knight_Moat3.wav"])),
    "BorderRider": ("border_rider", "Ahorse_", fam("Ahorse_", "BorderRider_", ["Ahorse_S1.wav","Ahorse_S2.wav","Ahorse_S3.wav","Ahorse_S4.wav","Ahorse_S5.wav","Ahorse_S6.wav","Ahorse_M1.wav","Ahorse_M2.wav","Ahorse_M3.wav","Ahorse_M4.wav","Ahorse_M5.wav","Ahorse_ATKA1.wav","Ahorse_ATKH1.wav","Ahorse_ATKM1.wav","Ahorse_ATKM2.wav","Ahorse_ATKM3.wav","Ahorse_ATKM4.wav","Ahorse_Disband1.wav","Ahorse_Moat1.wav"])),
}
hop = []
for f, n in (("S", 6), ("M", 5), ("ATKS", 4), ("ATKW", 4), ("Disband", 1), ("Ladder", 3), ("Moat", 3)):
    hop += [f"Hoplite_{f}{i}.wav" for i in range(1, n + 1)]
hop.append("Hoplite_Recruit1.wav")
REQ["Hoplite"] = ("hoplite", "Pike_", hop)

native = os.listdir(TROOPS)

def wav_pcm(path):
    b = open(path, "rb").read()
    assert b[:4] == b"RIFF" and b[8:12] == b"WAVE"
    off = 12
    fmt = None
    while off + 8 <= len(b):
        cid = b[off:off + 4]; size, = struct.unpack_from("<I", b, off + 4)
        body = b[off + 8: off + 8 + size]
        if cid == b"fmt ":
            fmt = struct.unpack_from("<HHIIHH", body)
        if cid == b"data":
            return hashlib.sha256(b).hexdigest(), hashlib.sha256(body).hexdigest(), fmt
        off += 8 + size + (size & 1)
    raise ValueError(path)

report = {}
allok = True
for unit, (folder, nprefix, required) in REQ.items():
    d = banks[unit]
    present = [c["name"] for c in d["clips"]]
    pl = {p.lower() for p in present}
    recruit = f"{'Hoplite' if unit=='Hoplite' else unit}_Recruit1.wav"
    missing = [r for r in required if r.lower() not in pl]
    extra = [p for p in present if p.lower() not in {r.lower() for r in required} and p.lower() != recruit.lower()]
    carrier = sorted(n for n in native if n.lower().startswith(nprefix.lower()))
    if unit == "Hoplite":
        carrier_mapped = sorted("Hoplite_" + n[len("Pike_"):] for n in carrier)
    else:
        clipprefix = required[0].split("_")[0] + "_"
        carrier_mapped = sorted(clipprefix + n[len(nprefix):] for n in carrier)
    native_not_required = [c for c in carrier_mapped if c.lower() not in {r.lower() for r in required}]
    required_not_native = [r for r in required if r.lower() not in {c.lower() for c in carrier_mapped}]
    # master comparisons
    mism = []
    dup = {}
    for c in d["clips"]:
        rel = f"art/{folder}/audio/{c['name']}"
        p = os.path.join(REPO, rel.replace("/", "\\"))
        if not os.path.exists(p):
            mism.append((c["name"], "master missing"))
            continue
        fsha, psha, fmt = wav_pcm(p)
        exp = expected_master.get(rel)
        if exp != fsha:
            mism.append((c["name"], f"master file sha {fsha[:12]} != manifest {str(exp)[:12]}"))
        if psha != c["pcm_sha"]:
            mism.append((c["name"], f"bank pcm {c['pcm_sha'][:12]} != master data {psha[:12]}"))
        dup.setdefault(c["pcm_sha"], []).append(c["name"])
    dups = [v for v in dup.values() if len(v) > 1]
    ok = not missing and not extra and not mism
    allok &= ok
    report[unit] = {
        "bank_sha256": d["sha256"], "count": d["count"], "required": len(required),
        "recruit_present": recruit.lower() in pl, "missing_required": missing, "unexpected": extra,
        "native_carrier_files": len(carrier), "native_not_in_required": native_not_required,
        "required_not_native": required_not_native, "master_mismatches": mism, "identical_pcm_groups": dups,
    }
    print(f"{unit:13} bank={d['sha256'][:12]} count={d['count']} required={len(required)} recruit={'Y' if recruit.lower() in pl else 'N'} "
          f"missing={missing} unexpected={extra} carrierFiles={len(carrier)} nativeNotRequired={native_not_required} "
          f"requiredNotNative={required_not_native} masterMismatch={mism} dupPCM={dups}")
print("ALL_MATCH" if allok else "DIFFERENCES")
json.dump(report, open(sys.argv[2], "w", encoding="utf-8"), indent=1)
