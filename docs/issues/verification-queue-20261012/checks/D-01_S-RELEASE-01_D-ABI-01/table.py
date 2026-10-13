import json, os, re
OUT = os.path.dirname(os.path.abspath(__file__))
inst = {r["target"]: r for r in json.load(open(os.path.join(OUT, "installed_ident.json"), encoding="utf-8-sig"))}
L1 = r"C:\Users\danjo\source\repos\shcde-byzantine-mod\_work\critical-20261012\evidence-1906\LogOutput.log"
L2 = r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\LogOutput.log"

def loading(path):
    d = {}
    for n, l in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
        m = re.match(r"\[Info   :   BepInEx\] Loading \[(.+) ([0-9][0-9.]*)\]", l)
        if m:
            d[m.group(1)] = (n, m.group(2))
    return d
lo1, lo2 = loading(L1), loading(L2)

# plugin -> (dll target, info target or None, self-print regex)
P = "BepInEx/plugins/"
rows = [
 ("ByzantineAbiGuard", P+"ByzantineAbiGuard/ByzantineAbiGuard.dll", P+"ByzantineAbiGuard/info.json", None),
 ("ByzantineSdk", P+"ByzantineSdk/ByzantineSdk.dll", P+"ByzantineSdk/info.json", r"Byzantine SDK ([0-9.]+) ready"),
 ("ByzantineArmorerUI", P+"ByzantineArmorerUI/ByzantineArmorerUI.dll", P+"ByzantineArmorerUI/info.json", None),
 ("StrongholdStaticPreview", P+"StrongholdStaticPreview/StrongholdStaticPreview.dll", P+"StrongholdStaticPreview/info.json", None),
 ("ByzantinePreview", P+"ByzantinePreview/ByzantinePreview.dll", P+"ByzantinePreview/info.json", r"Byzantine animation preview ([0-9.]+) waiting"),
 ("ByzantineUnits", P+"ByzantineUnits/ByzantineUnits.dll", P+"ByzantineUnits/info.json", r"Byzantine units ([0-9.]+) waiting"),
 ("ByzantineBorderRiderActions", P+"ByzantineBorderRiderActions/ByzantineBorderRiderActions.dll", P+"ByzantineBorderRiderActions/info.json", None),
 ("ByzantineCombatAudio", P+"ByzantineCombatAudio/ByzantineCombatAudio.dll", None, r"Combat audio ([0-9.]+) waiting"),
 ("ByzantineHopliteBalance", P+"ByzantineHopliteBalance/ByzantineHopliteBalance.dll", None, None),
 ("ByzantineIconBearerController", P+"ByzantineIconBearerController/ByzantineIconBearerController.dll", P+"ByzantineIconBearerController/info.json", r"\[IBDIAG\] stage=awake .* version=([0-9.]+)"),
 ("ByzantineGoodsIntegration", P+"ByzantineGoodsIntegration/ByzantineGoodsIntegration.dll", P+"ByzantineGoodsIntegration/info.json", None),
 ("ByzantineMountedHybrid", P+"ByzantineMountedHybrid/ByzantineMountedHybrid.dll", P+"ByzantineMountedHybrid/info.json", r"\[HYBRID\] loaded version=([0-9.]+)"),
 ("ByzantineNaval", P+"ByzantineNaval/ByzantineNaval.dll", P+"ByzantineNaval/info.json", r"Byzantine naval and Fishing Wharf ([0-9.]+) awake"),
 ("ByzantineRawhide", P+"ByzantineRawhide/ByzantineRawhide.dll", P+"ByzantineRawhide/info.json", None),
 ("ByzantineRosterBalance", P+"ByzantineRosterBalance/ByzantineRosterBalance.dll", P+"ByzantineRosterBalance/info.json", None),
 ("ByzantineTeamHeraldry", P+"ByzantineTeamHeraldry/ByzantineTeamHeraldry.dll", None, None),
 ("ByzantineVanguardBalance (loose)", P+"ByzantineVanguardBalance.dll", None, r"Byzantine Vanguard balance ([0-9.]+):"),
 ("ByzantineVanguardLiveSliceProbe (loose)", P+"ByzantineVanguardLiveSliceProbe.dll", None, None),
 ("HospitallerTest", P+"HospitallerTest/HospitallerTest.dll", P+"HospitallerTest/info.json", None),
 ("LandscapeThemes", P+"LandscapeThemes/LandscapeThemes.dll", P+"LandscapeThemes/info.json", r"Landscape themes ([0-9.]+) hooks installed"),
 ("LandscapeAnimals", P+"LandscapeAnimals/LandscapeAnimals.dll", P+"LandscapeAnimals/info.json", r"ANIMALS_LIBRARY_READY version=([0-9.]+)"),
 ("CrusaderDEHandicap (other project)", P+"CrusaderDEHandicap/CrusaderDEHandicap.dll", P+"CrusaderDEHandicap/info.json", None),
]

def selfprint(path, rx):
    if not rx:
        return ""
    for n, l in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
        m = re.search(rx, l)
        if m:
            return "%s@L%d" % (m.group(1), n)
    return ""

hdr = ["plugin", "dll_sha256", "AssemblyVersion", "AssemblyFileVersion", "InformationalVersion", "Win32 FileVersion / ProductVersion", "BepInPlugin", "const Version", "info.json Version", "info_sha256", "log1906 Loading", "log1906 self", "log2043 Loading", "log2043 self"]
lines = ["\t".join(hdr)]
for name, dll, info, rx in rows:
    r = inst[dll]
    bep = (r.get("bepInPlugins") or [""])
    bepv = bep[0].split("|")[2] if bep and bep[0] else "(none)"
    pname = bep[0].split("|")[1] if bep and bep[0] else None
    consts = ";".join(c.split("=")[1] for c in (r.get("versionConsts") or []))
    iv = ""
    ish = ""
    if info:
        ir = inst[info]
        ish = ir["sha256"][:12]
        raw = ir.get("infoJsonRaw") or ""
        vs = re.findall(r'"([Vv]ersion)"\s*:\s*"([^"]+)"', raw)
        iv = ",".join("%s=%s" % v for v in vs)
    else:
        iv = "(no info.json)"
    l1 = lo1.get(pname); l2 = lo2.get(pname)
    lines.append("\t".join([
        name, r["sha256"][:12], r.get("assemblyVersion", ""), r.get("attrFileVersion") or "", r.get("attrInformationalVersion") or "",
        "%s / %s" % (r.get("win32FileVersion"), r.get("win32ProductVersion")), bepv, consts, iv, ish,
        "%s@L%d" % (l1[1], l1[0]) if l1 else "(not loaded as plugin)", selfprint(L1, rx),
        "%s@L%d" % (l2[1], l2[0]) if l2 else "(not loaded as plugin)", selfprint(L2, rx)]))
open(os.path.join(OUT, "version_identity.tsv"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
