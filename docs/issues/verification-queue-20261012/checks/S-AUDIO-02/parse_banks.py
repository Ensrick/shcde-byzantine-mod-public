"""Read-only parser for installed Byzantine *Voices.dat banks (format per decompiled *VoicePack.Parse).
Prints per-clip name, samples, duration, decoded PCM sha256 (first 12), peak, RMS dBFS, and duplicates."""
import hashlib, json, math, struct, sys, array

G = r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\plugins"
BANKS = {
    "Hoplite": (G + r"\ByzantinePreview\HopliteAudio\HopliteVoices.dat", "HPLTVOX1", "ByzantineMod/HopliteVoices/v1"),
    "BorderRider": (G + r"\ByzantinePreview\BorderRiderVoices.dat", "BRDRVOX1", "ByzantineMod/BorderRiderVoices/v1"),
    "Sentinel": (G + r"\ByzantineUnits\SentinelVoices.dat", "SNTLVOX1", "ByzantineMod/SentinelVoices/v1"),
    "Vanguard": (G + r"\ByzantineUnits\VanguardVoices.dat", "VNGDVOX1", "ByzantineMod/VanguardVoices/v1"),
    "Varangian": (G + r"\ByzantineUnits\VarangianVoices.dat", "VRNGVOX1", "ByzantineMod/VarangianVoices/v1"),
    "IconBearer": (G + r"\ByzantineUnits\IconBearerVoices.dat", "ICONVOX1", "ByzantineMod/IconBearerVoices/v1"),
    "FireSiphoner": (G + r"\ByzantineUnits\FireSiphonerVoices.dat", "FSIPVOX1", "ByzantineMod/FireSiphonerVoices/v1"),
    "Cataphract": (G + r"\ByzantineUnits\CataphractVoices.dat", "CTPHVOX1", "ByzantineMod/CataphractVoices/v1"),
}


def decode(key, nonce, payload):
    out = bytearray(payload)
    n = len(out)
    base = key + nonce
    ctr = 0
    pos = 0
    while pos < n:
        h = hashlib.sha256(base + struct.pack("<I", ctr)).digest()
        m = min(32, n - pos)
        for i in range(m):
            out[pos + i] ^= h[i]
        pos += 32
        ctr += 1
    return bytes(out)


def stats(pcm):
    a = array.array("h")
    a.frombytes(pcm)
    if not a:
        return 0, -999.0
    peak = max(abs(x) for x in a)
    rms = math.sqrt(sum(x * x for x in a) / len(a))
    db = 20 * math.log10(rms / 32768) if rms > 0 else -999.0
    return peak, db


def main(decode_pcm):
    result = {}
    for unit, (path, magic, keymat) in BANKS.items():
        raw = open(path, "rb").read()
        key = hashlib.sha256(keymat.encode()).digest()
        off = 0
        mg = raw[off:off + 8].decode("ascii"); off += 8
        assert mg == magic, (unit, mg)
        count, = struct.unpack_from("<i", raw, off); off += 4
        clips = []
        for _ in range(count):
            nl, = struct.unpack_from("<H", raw, off); off += 2
            name = raw[off:off + nl].decode("ascii"); off += nl
            rate, = struct.unpack_from("<i", raw, off); off += 4
            ch, = struct.unpack_from("<H", raw, off); off += 2
            samples, = struct.unpack_from("<i", raw, off); off += 4
            nonce = raw[off:off + 16]; off += 16
            plen, = struct.unpack_from("<i", raw, off); off += 4
            payload = raw[off:off + plen]; off += plen
            c = {"name": name, "rate": rate, "ch": ch, "samples": samples, "sec": round(samples / rate, 3)}
            if decode_pcm:
                pcm = decode(key, nonce, payload)
                c["pcm_sha"] = hashlib.sha256(pcm).hexdigest()
                c["peak"], c["rms_db"] = stats(pcm)
                c["rms_db"] = round(c["rms_db"], 1)
            clips.append(c)
        assert off == len(raw), (unit, off, len(raw))
        result[unit] = {"path": path, "sha256": hashlib.sha256(raw).hexdigest(), "count": count, "clips": clips}
    return result


if __name__ == "__main__":
    r = main("--decode" in sys.argv)
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(r, f, indent=1)
    for u, d in r.items():
        print(f"== {u} count={d['count']} sha={d['sha256'][:16]}")
        for c in d["clips"]:
            extra = f" pcm={c.get('pcm_sha','')[:12]} peak={c.get('peak','')} rms={c.get('rms_db','')}" if "pcm_sha" in c else ""
            print(f"   {c['name']:<32} {c['sec']:>6}s{extra}")
