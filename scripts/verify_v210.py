"""Offline v2.13.1 check: python -I -B scripts/verify_v210.py [installed.pak]."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1pak
import equipdesc
from equipdesc import _fields, _ld, _vi
from loong_balm_text import string_pool
from verify_v29 import BUFF, CONSUME, ROOT, V28, check, rows, verify_buffs, verify_consume

DIST = ROOT / "dist/super_dasheng_1_P.pak"

MOUNT = "../../../b1/Content/"
PB = "00Main/PBTable/"
EQUIP = "Runtime/EquipDesc.data"
ITEM = PB + "Runtime/ItemDesc.data"
ICONS = PB + "NoneRuntime/FUStBuffIconDesc.data"
ZH = "Localization/Game/zh/Game.locres"
SPIRIT = PB + "Runtime/SoulSkillDesc.data"
TALENT = PB + "Runtime/TalentSDesc.data"
V29 = {
    **V28,
    CONSUME: "8ff89290e0c74c3133178495fb14dbfd36fba88bff38e4ac80d60e9ff3f5cd6c",
    BUFF: "db997ad21c22b46503653393554f925c2602cf1e3c8f8830fc57594bc70e54a2",
}
RETAIL = {
    SPIRIT: "93a5205571c8436e765eebcab210203f453fc145b0f36b37a105d0591dffe217",
    TALENT: "4d303fa3f2e64b63fa9765198065425fb656dc18c24af55de59f5f652e912496",
    ICONS: "bba50595883e99252540f1c998151a6c74259131e5bbde140a58bf629ae2a5a8",
    ITEM: "fd3853a54728893dd3bc7594fb741916d164d2fa0b98023084b20a731da20cd1",
    ZH: "3a581cea320f36056d5fa5176c7b04d4d3d64a492fe6afa95e0437ac4345b830",
}
RELEASE = {
    SPIRIT: "ee5215e608507a07b540f178d7ae6427f347348aad286c4bf6e3f07856e7ad05",
    TALENT: "087f5e717c771c7a6df4e8faf3f474881dffc7affabbe8f353790eb52841e1cb",
    ICONS: "2cabcdd53daee526ee073d8ddcb27bfb8b354c51b3a08396945effea5a1f6406",
    ITEM: "35b8160f204b36a6a3f12da170df6d3a5f8088f040e79e99de5666388bce9653",
    ZH: "21c01943b7f77f96fc255f92678db3707ec9a23bd7583855d24a4c46d246585c",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_equipment(raw):
    model = equipdesc.decode(raw)
    check(equipdesc.encode(model) == raw, "EquipDesc round-trip mismatch")
    for target, donor, effect in ((12003, 10623, 900623), (12004, 10342, 900332)):
        row = equipdesc.find_row(model, target)
        dst = equipdesc.field_map(row, strict=True)
        src = equipdesc.field_map(equipdesc.find_row(model, donor), strict=True)
        check(dst[11] == 20 and dst[13] == effect == src[13] and dst[14] == src[14],
              f"Wrong suit, effect or description on {target}")
        row["Fields"] = [f for f in row["Fields"] if f[0] not in (13, 14)]
    check(digest(equipdesc.encode(model)) == V28[EQUIP], "Unexpected EquipDesc changes")
    print("PASS: only 12003 and 12004 gained the original donor effects and descriptions")


def verify_items(before, after):
    old, new = rows(before), rows(after)
    check(len(old) == 952 and list(new) == list(old), "ItemDesc IDs/order")
    # Check against a fixed roster, independent of the builder's ConsumeType filter.
    medicines = {
        1: (2210, 2211, 2213, 2215, 2245, 2251),
        3: (2207, 2236, 2253, 2254),
        6: (2218, 2221, 2224, 2230, 2234, 2252),
        9: (2204, 2205, 2206, 2208, 2227, 2247),
    }
    ids = {i for group in medicines.values() for i in group}
    check({i for i in old if old[i] != new[i]} == ids | {2012}, "Unexpected ItemDesc changes")
    for limit, group in medicines.items():
        for i in group:
            fields = _fields(old[i])
            check(fields.count((7, 0, limit)) == 1, f"Unexpected CarryMax for {i}")
            fields[fields.index((7, 0, limit))] = (7, 0, 10 * limit)
            check(_fields(new[i]) == fields, f"Unexpected medicine change for {i}")
    print("PASS: only CarryMax changed for 22 medicines (10/30/60/90)")
    a, b = _fields(old[2012]), _fields(new[2012])
    check([(n, w) for n, w, _ in a] == [(n, w) for n, w, _ in b], "2012 field layout")
    changed = [(n, w) for (n, w, v), (_, _, u) in zip(a, b) if v != u]
    check(changed == [(15, 2), (24, 2)], f"Unexpected 2012 fields: {changed}")
    print("PASS: Loong Balm descriptions and 22 medicines changed, 929 other items intact")


def verify_spirits(original, data):
    old, new = rows(original[TALENT]), rows(data[TALENT])
    expected = {
        303172: (b"33188", b"21172,21100,21161,21162"),
        303472: (b"33488", b"21472,21400,21461,21462"),
        303672: (b"33688", b"21672,21600,21661,21662"),
    }
    check(len(old) == 347 and list(old) == list(new), "Talent IDs/order")
    check({i for i in old if old[i] != new[i]} == expected.keys(), "Unrelated talents changed")
    for i, (passive, buffs) in expected.items():
        before = _ld(6, buffs.split(b",")[0])
        after = _ld(5, passive) + _ld(6, buffs)
        check(new[i].count(after) == 1 and new[i].replace(after, before) == old[i],
              f"Wrong Non-Void passive or buffs at {i}")

    old, new = rows(original[SPIRIT]), rows(data[SPIRIT])
    tiers = (303172, 303172, 303172, 303472, 303472, 303672)
    ranks = dict(zip((8020, 8120, 8220, 8320, 8420, 8520), tiers))
    check(len(old) == 329 and list(old) == list(new), "Spirit IDs/order")
    check({i for i in old if old[i] != new[i]} == ranks.keys(), "Unrelated Spirits changed")
    text, refs, _, _ = string_pool(data[ZH])[8781]
    lines = text.split("\r\n")
    sources = (8020, 8031, 8029, 8070, 8086)
    check(refs == 12 and len(lines) == len(sources), "Non-Void localization or line count")
    items = rows(original[ITEM])
    for line, source in zip(lines, sources):
        name, = (v.decode() for n, w, v in _fields(items[source]) if (n, w) == (2, 2))
        label = f"【{name}】"
        check(line.startswith(label) and _ld(30, line[len(label):].encode()) in old[source],
              f"Non-Void line does not match the original description for {source}")
    for i, tier in ranks.items():
        before = _ld(30, "受到攻击时，恢复少许气力".encode())
        check(old[i].endswith(_vi(29, tier) + before), f"Wrong retail tier for {i}")
        check(new[i] == old[i][:-len(before)] + _ld(30, text.encode()),
              f"Non-Void skill or upgrade changed at {i}")
    print("PASS: all six Non-Void ranks, three passive tiers, active skill and Chinese text")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pak", type=Path, nargs="?", help="installed pak to compare against dist")
    installed = parser.parse_args().pak
    config = json.loads((ROOT / "mod.json").read_text(encoding="utf-8-sig"))
    check(config["pakName"] + ".pak" == DIST.name, "Patch priority filename mismatch")
    raw = DIST.read_bytes()
    if installed is not None:
        check(installed.name == DIST.name, "Wrong patch filename")
        check(not installed.with_name("super_dasheng.pak").exists(), "Old pak still present")
        check(installed.read_bytes() == raw, "Installed pak differs from dist")
        print("PASS: installed pak matches dist:", installed)
    target = installed or DIST
    version, mount, entries = b1pak.list_pak(target, None)
    expected = {PB + k for k in V29} | set(RELEASE)
    check(version == 11 and mount == MOUNT and len(entries) == 10, "Unexpected pak layout")
    check({e[5] for e in entries} == {MOUNT + k for k in expected}, "Unexpected members")
    data = {e[5][len(MOUNT):]: b1pak.read_file(target, e, None, None) for e in entries}
    for k, sha in V29.items():
        if k == EQUIP:
            verify_equipment(data[PB + k])
        else:
            check(digest(data[PB + k]) == sha, f"v2.9 table changed: {k}")
    print("PASS: ten members, four other v2.9 tables byte-identical")
    verify_consume(data[PB + CONSUME])
    verify_buffs(data[PB + BUFF])
    original = {k: (ROOT / "orig" / Path(k).name).read_bytes() for k in RETAIL}
    for k, sha in RETAIL.items():
        check(digest(original[k]) == sha, f"Wrong retail baseline: {k}")
    verify_items(original[ITEM], data[ITEM])
    verify_spirits(original, data)
    old_icons, icons = rows(original[ICONS]), rows(data[ICONS])
    check(data[ICONS].startswith(original[ICONS]) and len(old_icons) == 275,
          "Retail HUD mappings changed")
    check(set(icons) - set(old_icons) == {92104, 92012} and 2816 not in icons,
          "Unexpected or duplicate icon assignment")
    check(_fields(icons[92104])[1:] == _fields(icons[92009])[1:] ==
          [(2, 0, 3004), (3, 2, b"Guard")], "Wrong movement speed icon")
    check(_fields(icons[92012])[1:] == _fields(icons[96029])[1:] ==
          [(2, 0, 1030), (3, 2, b"Guard")], "Wrong attack icon")
    print("PASS: 275 original HUD rows retained, speed 92104 -> 3004, attack 92012 -> 1030")
    for k, sha in RELEASE.items():
        check(digest(data[k]) == sha, f"Unexpected release content: {k}")
    print("PASS: retail and release ItemDesc and zh/Game.locres hashes")
    print("PASS:", DIST, len(raw), digest(raw))


if __name__ == "__main__":
    main()
