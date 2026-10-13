import hashlib, json, re, struct, sys, os

GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition"
REPO = r"C:\Users\danjo\source\repos\shcde-byzantine-mod"
DEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "decomp")

UNITS = {
    # name: (bank path, magic, key, names cs, native prefix, clip prefix, art folder)
    "Hoplite": (r"BepInEx\plugins\ByzantinePreview\HopliteAudio\HopliteVoices.dat", "HPLTVOX1", "ByzantineMod/HopliteVoices/v1", None, "Pike_", "Hoplite_", "hoplite"),
    "Sentinel": (r"BepInEx\plugins\ByzantineUnits\SentinelVoices.dat", "SNTLVOX1", "ByzantineMod/SentinelVoices/v1", r"units\ByzantineUnits\SentinelVoiceNames.cs", "Arch_", "Sentinel_", "sentinel"),
    "Vanguard": (r"BepInEx\plugins\ByzantineUnits\VanguardVoices.dat", "VNGDVOX1", "ByzantineMod/VanguardVoices/v1", r"units\ByzantineUnits\VanguardVoiceNames.cs", "Bedouin_", "Vanguard_", "vanguard"),
    "Varangian": (r"BepInEx\plugins\ByzantineUnits\VarangianVoices.dat", "VRNGVOX1", "ByzantineMod/VarangianVoices/v1", r"units\ByzantineUnits\VarangianVoiceNames.cs", "Sword_", "Varangian_", "varangian"),
    "IconBearer": (r"BepInEx\plugins\ByzantineUnits\IconBearerVoices.dat", "ICONVOX1", "ByzantineMod/IconBearerVoices/v1", r"units\ByzantineUnits\IconBearerVoiceNames.cs", "Healer_", "IconBearer_", "icon_bearer"),
    "FireSiphoner": (r"BepInEx\plugins\ByzantineUnits\FireSiphonerVoices.dat", "FSIPVOX1", "ByzantineMod/FireSiphonerVoices/v1", r"units\ByzantineUnits\FireSiphonerVoiceNames.cs", "Agrenadier_", "FireSiphoner_", "fire_siphoner"),
    "Cataphract": (r"BepInEx\plugins\ByzantineUnits\CataphractVoices.dat", "CTPHVOX1", "ByzantineMod/CataphractVoices/v1", r"units\ByzantineUnits\CataphractVoiceNames.cs", "Knight_", "Cataphract_", "cataphract"),
    "BorderRider": (r"BepInEx\plugins\ByzantinePreview\BorderRiderVoices.dat", "BRDRVOX1", "ByzantineMod/BorderRiderVoices/v1", r"preview\ByzantinePreview\BorderRiderVoiceNames.cs", "Ahorse_", "BorderRider_", "border_rider"),
}


def required_from_cs(path, nprefix, cprefix):
    src = open(os.path.join(DEC, path), encoding="utf-8").read()
    m = re.search(r"Native = new string\[(\d+)\]\s*\{(.*?)\};", src, re.S)
    n = int(m.group(1))
    native = re.findall(r'"([^"]+)"', m.group(2))
    assert len(native) == n, (path, n, len(native))
    return native, [cprefix + x[len(nprefix):] for x in native]


def hoplite_required():
    out = []
    for fam, c in [("S", 6), ("M", 5), ("ATKS", 4), ("ATKW", 4), ("Disband", 1), ("Ladder", 3), ("Moat", 3)]:
        out += ["Hoplite_%s%d.wav" % (fam, i) for i in range(1, c + 1)]
    out.append("Hoplite_Recruit1.wav")
    return out


def parse(raw, magic, keymat):
    key = hashlib.sha256(keymat.encode()).digest()
    assert raw[:8].decode("ascii") == magic, "magic"
    (n,) = struct.unpack_from("<i", raw, 8)
    p = 12
    ents = []
    for _ in range(n):
        (ln,) = struct.unpack_from("<H", raw, p); p += 2
        name = raw[p:p + ln].decode("utf-8"); p += ln
        rate, ch, samples = struct.unpack_from("<iHi", raw, p); p += 10
        nonce = raw[p:p + 16]; p += 16
        (plen,) = struct.unpack_from("<i", raw, p); p += 4
        payload = raw[p:p + plen]; p += plen
        assert len(payload) == plen and plen == samples * 2 and rate == 44100 and ch == 1
        buf = bytearray(payload)
        ctr = 0
        for off in range(0, len(buf), 32):
            ks = hashlib.sha256(key + nonce + struct.pack("<I", ctr)).digest()
            for i in range(min(32, len(buf) - off)):
                buf[off + i] ^= ks[i]
            ctr += 1
        ents.append((name, samples, bytes(buf)))
    assert p == len(raw), "trailing"
    return ents


def wav_data(path):
    b = open(path, "rb").read()
    assert b[:4] == b"RIFF" and b[8:12] == b"WAVE"
    p = 12
    fmt = None
    while p < len(b):
        cid = b[p:p + 4]; (sz,) = struct.unpack_from("<I", b, p + 4)
        body = b[p + 8:p + 8 + sz]
        if cid == b"fmt ":
            fmt = struct.unpack_from("<HHIIHH", body, 0)
        if cid == b"data":
            return fmt, body, hashlib.sha256(b).hexdigest()
        p += 8 + sz + (sz & 1)
    raise ValueError("no data")


man = json.load(open(os.path.join(REPO, r"art\voices\replacements_20261008\manifest.json"), encoding="utf-8"))
pm = man["protectedMasters"]
masters_sha = {}
if isinstance(pm, dict):
    for k, v in pm.items():
        masters_sha[k.replace("\\", "/")] = v if isinstance(v, str) else v.get("sha256") or v.get("SHA256")
for e in man["entries"]:
    masters_sha[e["masterPath"].replace("\\", "/")] = e["masterSHA256"]

speech = os.path.join(GAME, r"Stronghold Crusader Definitive Edition_Data\StreamingAssets\EnglishSpeech\Troops")
native_files = os.listdir(speech) if os.path.isdir(speech) else []

total = 0
report = {}
for unit, (bank, magic, keymat, cs, nprefix, cprefix, folder) in UNITS.items():
    raw = open(os.path.join(GAME, bank), "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    ents = parse(raw, magic, keymat)
    names = [e[0] for e in ents]
    if cs:
        native, req = required_from_cs(cs, nprefix, cprefix)
        allowed = set(x.lower() for x in req) | {(cprefix + "Recruit1.wav").lower()}
    else:
        native = None
        req = hoplite_required()
        allowed = set(x.lower() for x in req)
    lower = [x.lower() for x in names]
    missing = [r for r in req if r.lower() not in lower]
    unexpected = [x for x in names if x.lower() not in allowed]
    dup = len(lower) != len(set(lower))
    nat_present = sorted(f for f in native_files if f.lower().startswith(nprefix.lower()) and f.lower().endswith(".wav"))
    nat_cmp = None
    if native is not None:
        nat_cmp = {"native_on_disk": len(nat_present), "table": len(native),
                   "table_not_on_disk": [x for x in native if x.lower() not in set(y.lower() for y in nat_present)],
                   "disk_not_in_table": [y for y in nat_present if y.lower() not in set(x.lower() for x in native)]}
    else:
        nat_cmp = {"native_on_disk": len(nat_present), "files": nat_present}
    mism = []
    pcm_hash = {}
    for name, samples, pcm in ents:
        mp = "art/%s/audio/%s" % (folder, name)
        full = os.path.join(REPO, mp.replace("/", "\\"))
        if not os.path.exists(full):
            # case-insensitive lookup
            d = os.path.dirname(full)
            cand = [f for f in os.listdir(d) if f.lower() == name.lower()]
            full = os.path.join(d, cand[0]) if cand else full
            mp = "art/%s/audio/%s" % (folder, cand[0]) if cand else mp
        try:
            fmt, data, fsha = wav_data(full)
            ok_pcm = data == pcm
            ms = masters_sha.get(mp)
            ok_man = (ms is None) or (ms.lower() == fsha.lower())
            if not ok_pcm or not ok_man:
                mism.append((name, ok_pcm, ok_man, ms is None))
            if ms is None:
                mism.append((name, "not in manifest"))
        except Exception as ex:
            mism.append((name, "ERR " + str(ex)))
        pcm_hash[name] = (hashlib.sha256(pcm).hexdigest()[:12], round(samples / 44100, 2))
    total += len(ents)
    report[unit] = {"bank_sha": sha, "count": len(ents), "required": len(req), "missing": missing,
                    "unexpected": unexpected, "dup": dup, "native": nat_cmp, "master_mismatch": mism,
                    "recruit": pcm_hash.get(cprefix + "Recruit1.wav")}
    if unit == "Hoplite":
        report[unit]["atk_pcm"] = {k: v for k, v in pcm_hash.items() if "ATK" in k}
    # duplicate PCM within bank
    rev = {}
    for k, v in pcm_hash.items():
        rev.setdefault(v[0], []).append(k)
    report[unit]["dup_pcm"] = [v for v in rev.values() if len(v) > 1]

report["_total"] = total
print(json.dumps(report, indent=1, ensure_ascii=False))
