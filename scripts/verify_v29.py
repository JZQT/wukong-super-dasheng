"""Read-only check: python -I -B scripts/verify_v29.py [installed.pak]."""
import argparse
import hashlib
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import b1pak
from equipdesc import _fields, _read_varint

DIST = ROOT / "dist/super_dasheng.pak"
MOUNT = "../../../b1/Content/00Main/PBTable/"
V28 = {
    "NoneRuntime/FUStSuitDesc.data": "b52374d00fac14ca5661fed58663c12a532499a378f76b6f4c17f097edcee762",
    "Runtime/EquipAttrDesc.data": "d57f8645368ced6f6517357762a9c7fac23cb4256ef4bfd506dfd8c62f897c2e",
    "Runtime/EquipDesc.data": "4b5a07451500b6fbbbfb15b7bd6a4b2944a2f0e251bf7c13c7b26b1a70efe357",
}
CONSUME = "Runtime/ConsumeDesc.data"
BUFF = "NoneRuntime/FUStBuffDesc-Item.data"
RETAIL = {
    CONSUME: "74c48d7c0395bfa80e0761d0affcf9ee7bf2c72072c7541206be63f397c1c336",
    BUFF: "79a2ace931c9f1ba65f83c43f6e831ece15364caab63ba55f9c021795294f4a4",
}
EFFECTS = (92025, 92024, 92012, 92101, 92102, 92103, 92104, 2816)
DONORS = {92101: 92008, 92102: 92019, 92103: 92023, 92104: 92009}


def check(ok, context):
    if not ok:
        raise ValueError(context)


def rows(data):
    out = {}
    for tag, wire, body in _fields(data):
        check((tag, wire) == (1, 2) and body[:1] == b"\x08", "Invalid table row")
        key, _ = _read_varint(body, 1)
        check(key not in out, f"Duplicate row {key}")
        out[key] = body
    return out


def retail(entry):
    data = (ROOT / "orig" / Path(entry).name).read_bytes()
    check(hashlib.sha256(data).hexdigest() == RETAIL[entry], f"Wrong baseline: {entry}")
    return rows(data)


def verify_consume(data):
    old, new = retail(CONSUME), rows(data)
    check(len(old) == 72 and list(new) == list(old), "ConsumeDesc IDs/order")
    check([k for k in old if old[k] != new[k]] == [2012], "Only 2012 may change")
    row = _fields(new[2012])
    check([f for f in row if f[0] != 4] == [(1, 0, 2012), (2, 0, 1)], "2012 metadata")
    targets = [_fields(value) for tag, wire, value in row if tag == 4 and wire == 2]
    check(len(row) == len(EFFECTS) + 2 and targets == [[(2, 0, i)] for i in EFFECTS],
          f"Unexpected 2012 effects: {targets}")
    print("PASS: 72 items, only 2012 changed; 2008 retail, no soak or bitter-wine extras")
    print("2012:", *EFFECTS)


def verify_buffs(data):
    old, new = retail(BUFF), rows(data)
    check(len(old) == 118 and len(new) == 122 and set(new) - set(old) == set(DONORS),
          "Unexpected buff IDs")
    check(all(new[k] == body for k, body in old.items()), "Retail buffs changed")
    for key, donor in DONORS.items():
        src, dst = _fields(old[donor]), _fields(new[key])
        # Every donor's first effect is instant HP. Keep the remaining effects verbatim.
        effects = [f for f in src if f[0] == 19]
        check([f for f in dst if f[0] == 19] == effects[1:], f"{key}: wrong effects")
        expected = [f for f in src if f[0] not in (1, 2, 19)]
        if key == 92101:
            expected = [f for f in expected if f[0] not in (8, 9, 10)]
            expected.extend([(8, 0, 1000), (9, 0, 7000), (10, 0, 1000)])
        actual = [f for f in dst if f[0] not in (1, 2, 19)]
        check(sorted(actual) == sorted(expected), f"{key}: wrong timing or metadata")
        check([f for f in dst if f[0] == 1] == [(1, 0, key)], f"{key}: invalid ID")
    print("PASS: 118 original buffs unchanged, delayed regeneration, mana, dual energy and speed verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pak", type=Path, nargs="?", default=DIST)
    pak = parser.parse_args().pak
    raw = pak.read_bytes()
    check(raw == DIST.read_bytes(), "Installed pak differs from dist")
    version, mount, entries = b1pak.list_pak(pak, None)
    check(version == 11 and mount == MOUNT and len(entries) == 5, "Unexpected pak layout")
    check({e[5] for e in entries} == {MOUNT + k for k in (*V28, *RETAIL)}, "Unexpected members")
    data = {e[5][len(MOUNT):]: b1pak.read_file(pak, e, None, None) for e in entries}
    for k, digest in V28.items():
        check(hashlib.sha256(data[k]).hexdigest() == digest, f"v2.8 member changed: {k}")
    print("PASS: all three v2.8 tables byte-identical")
    verify_consume(data[CONSUME])
    verify_buffs(data[BUFF])
    print("PASS:", pak, len(raw), hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
