"""Offline v2.10 check: python -I -B scripts/verify_v210.py [installed.pak]."""
import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1pak
from equipdesc import _fields
from verify_v29 import BUFF, CONSUME, DIST, ROOT, V28, check, rows, verify_buffs, verify_consume

MOUNT = "../../../b1/Content/"
PB = "00Main/PBTable/"
ITEM = PB + "Runtime/ItemDesc.data"
ZH = "Localization/Game/zh/Game.locres"
V29 = {
    **V28,
    CONSUME: "8ff89290e0c74c3133178495fb14dbfd36fba88bff38e4ac80d60e9ff3f5cd6c",
    BUFF: "db997ad21c22b46503653393554f925c2602cf1e3c8f8830fc57594bc70e54a2",
}
RETAIL = {
    ITEM: "fd3853a54728893dd3bc7594fb741916d164d2fa0b98023084b20a731da20cd1",
    ZH: "3a581cea320f36056d5fa5176c7b04d4d3d64a492fe6afa95e0437ac4345b830",
}
RELEASE = {
    ITEM: "0ce3c545726b54a4c52da6d4389421219c281d5aad0af770f5d561f9b4d553c8",
    ZH: "8f1980cad413655b0fe0fd175b64464524dd4537583d8356e618e63668af8e44",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_items(before, after):
    old, new = rows(before), rows(after)
    check(len(old) == 952 and list(new) == list(old), "ItemDesc IDs/order")
    check([k for k in old if old[k] != new[k]] == [2012], "Unexpected ItemDesc changes")
    a, b = _fields(old[2012]), _fields(new[2012])
    check([(n, w) for n, w, _ in a] == [(n, w) for n, w, _ in b], "2012 field layout")
    changed = [(n, w) for (n, w, v), (_, _, u) in zip(a, b) if v != u]
    check(changed == [(15, 2), (24, 2)], f"Unexpected 2012 fields: {changed}")
    print("PASS: 952 items, only 2012 EffectDesc and HudEffectDesc changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pak", type=Path, nargs="?", help="installed pak to compare against dist")
    installed = parser.parse_args().pak
    raw = DIST.read_bytes()
    if installed is not None:
        check(installed.read_bytes() == raw, "Installed pak differs from dist")
        print("PASS: installed pak matches dist:", installed)
    version, mount, entries = b1pak.list_pak(DIST, None)
    expected = {PB + k for k in V29} | set(RELEASE)
    check(version == 11 and mount == MOUNT and len(entries) == 7, "Unexpected pak layout")
    check({e[5] for e in entries} == {MOUNT + k for k in expected}, "Unexpected members")
    data = {e[5][len(MOUNT):]: b1pak.read_file(DIST, e, None, None) for e in entries}
    for k, sha in V29.items():
        check(digest(data[PB + k]) == sha, f"v2.9 table changed: {k}")
    print("PASS: seven members, all five v2.9 tables byte-identical")
    verify_consume(data[PB + CONSUME])
    verify_buffs(data[PB + BUFF])
    original = {k: (ROOT / "orig" / Path(k).name).read_bytes() for k in RETAIL}
    for k, sha in RETAIL.items():
        check(digest(original[k]) == sha, f"Wrong retail baseline: {k}")
    verify_items(original[ITEM], data[ITEM])
    for k, sha in RELEASE.items():
        check(digest(data[k]) == sha, f"Unexpected v2.10 content: {k}")
    print("PASS: retail and release ItemDesc and zh/Game.locres hashes")
    print("PASS:", DIST, len(raw), digest(raw))


if __name__ == "__main__":
    main()
