#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EquipAttrDesc.data codec + Qingtian gourd capacity patch.

EquipAttrDesc.data (Black Myth: Wukong 1.0.21.23831, Runtime table) is a bare
protobuf message with this wire layout (field numbers verified against every
one of the 506 retail rows; no .proto file is shipped with the game):

    EquipAttrDesc
      1  repeated EquipAttrRow List
    EquipAttrRow
      1  int32 ID
      2  repeated EquipAttr Attrs
    EquipAttr
      1  int32 AttrID
      2  float Value        (wire type 5 = little-endian fixed32; a few rows
                             have an attr with only AttrID, e.g. ID 101)

All 17 gourds (rows 8001-8017) carry exactly one attribute: AttrID 136,
whose value equals their number of drinks (老葫芦 4 ... 上清宝 10).  The
community schema calls AttrID 136 "BloodBottomNumMaxBase" / 酒量.  For the
Qingtian gourd (EquipDesc id 18011, AttrEffectId 8011) the retail value is
1.0.  This mod's patch changes ONLY that float to 3.0; every other row,
field and byte stays identical.

Usage:
    python equipattr.py decode <in.data> <out.json>
    python equipattr.py encode <in.json> <out.data>
    python equipattr.py check  <in.json> <in.data>
    python equipattr.py patch  <orig.data> <out.json>
    python equipattr.py diff   <a.data> <b.data>
    python equipattr.py show   <in.data> [row id]
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

# --- patch definition -------------------------------------------------------
TARGET_ROW_ID = 8011        # EquipAttrDesc row referenced by EquipDesc 18011 (青田葫芦)
TARGET_ATTR_ID = 136        # BloodBottomNumMaxBase（盛酒量 / 可饮口数）
TARGET_VALUE = 3.0          # v2.2: 青田葫芦 1 口 -> 3 口
TARGET_LABEL = "青田葫芦"
ATTR_NAMES = {136: "酒量/可饮口数（BloodBottomNumMaxBase）"}


# --- protobuf wire primitives ----------------------------------------------
def _varint(n: int) -> bytes:
    if n < 0:
        raise ValueError(f"negative varint {n} is not supported")
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _read_varint(data: bytes, pos: int) -> tuple[int, int]:
    result = shift = 0
    while True:
        if pos >= len(data):
            raise ValueError("truncated varint")
        b = data[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, pos
        shift += 7
        if shift > 63:
            raise ValueError("varint too long")


def _fields(data: bytes) -> list[tuple[int, int, int | bytes]]:
    """Split one message into (field number, wire type, value) tuples."""
    pos, out = 0, []
    while pos < len(data):
        key, pos = _read_varint(data, pos)
        fno, wt = key >> 3, key & 7
        if fno == 0:
            raise ValueError("field number 0")
        if wt == 0:
            v, pos = _read_varint(data, pos)
        elif wt == 1:
            v = data[pos:pos + 8]
            pos += 8
        elif wt == 2:
            ln, pos = _read_varint(data, pos)
            if pos + ln > len(data):
                raise ValueError("field length runs past end of data")
            v = data[pos:pos + ln]
            pos += ln
        elif wt == 5:
            v = data[pos:pos + 4]
            pos += 4
        else:
            raise ValueError(f"unsupported wire type {wt} for field {fno}")
        if isinstance(v, (bytes, bytearray)):
            if len(v) not in (0, 4, 8) and wt in (1, 5):
                raise ValueError("truncated fixed-width field")
        out.append((fno, wt, v))
    return out


def _vi(fno: int, value: int) -> bytes:
    return _varint((fno << 3) | 0) + _varint(value)


def _ld(fno: int, payload: bytes) -> bytes:
    return _varint((fno << 3) | 2) + _varint(len(payload)) + payload


def _f32(fno: int, value: float) -> bytes:
    return _varint((fno << 3) | 5) + struct.pack("<f", value)


# --- codec -----------------------------------------------------------------
def _decode_attr(payload: bytes) -> dict:
    attr: dict = {}
    for fno, wt, v in _fields(payload):
        if fno == 1 and wt == 0:
            attr = {"AttrID": v}
        elif fno == 2 and wt == 5:
            attr["Value"] = struct.unpack("<f", v)[0]
        else:
            raise ValueError(f"unexpected EquipAttr field {fno} wire type {wt}")
    return attr


def _encode_attr(attr: dict) -> bytes:
    if not attr:
        # Three retail rows contain an explicitly empty Attr message; keep it.
        return b""
    if "AttrID" not in attr:
        raise ValueError(f"Attr missing AttrID: {attr!r}")
    out = _vi(1, int(attr["AttrID"]))
    if "Value" in attr:
        out += _f32(2, float(attr["Value"]))
    return out


def decode(data: bytes) -> dict:
    """Decode a bare EquipAttrDesc message to its JSON model."""
    rows = []
    for fno, wt, v in _fields(data):
        if fno != 1 or wt != 2:
            raise ValueError(f"unexpected top-level field {fno} wire type {wt}")
        row: dict = {"ID": None, "Attrs": []}
        for rf, rw, rv in _fields(v):
            if rf == 1 and rw == 0:
                if row["ID"] is not None:
                    raise ValueError(f"duplicate row ID field in row with ID {row['ID']}")
                row["ID"] = rv
            elif rf == 2 and rw == 2:
                row["Attrs"].append(_decode_attr(rv))
            else:
                raise ValueError(f"unexpected row field {rf} wire type {rw}")
        if row["ID"] is None:
            raise ValueError("row missing ID")
        rows.append(row)
    return {"List": rows}


def encode(model: dict) -> bytes:
    """Encode the JSON model back to a bare EquipAttrDesc message."""
    out = bytearray()
    for row in model["List"]:
        if "ID" not in row:
            raise ValueError(f"row missing ID: {row!r}")
        body = _vi(1, int(row["ID"]))
        for attr in row.get("Attrs", []):
            body += _ld(2, _encode_attr(attr))
        out += _ld(1, body)
    return bytes(out)


# --- patch / reporting -----------------------------------------------------
def find_row(model: dict, row_id: int) -> dict:
    rows = [r for r in model["List"] if r["ID"] == row_id]
    if len(rows) != 1:
        raise ValueError(f"expected exactly one row with ID {row_id}, found {len(rows)}")
    return rows[0]


def find_attr(row: dict, attr_id: int) -> dict:
    attrs = [a for a in row.get("Attrs", []) if a.get("AttrID") == attr_id]
    if len(attrs) != 1:
        raise ValueError(f"row {row['ID']}: expected exactly one AttrID {attr_id}, found {len(attrs)}")
    return attrs[0]


def build_patch(base: dict) -> dict:
    """Return a copy of base with only TARGET_ROW_ID/TARGET_ATTR_ID changed."""
    model = json.loads(json.dumps(base))
    row = find_row(model, TARGET_ROW_ID)
    attr = find_attr(row, TARGET_ATTR_ID)
    attr["Value"] = TARGET_VALUE
    return model


def _fmt_attr(attr: dict) -> str:
    if not attr:
        return "（空属性）"
    aid = attr.get("AttrID")
    name = ATTR_NAMES.get(aid)
    label = f"{aid} {name}" if name else str(aid)
    if "Value" not in attr:
        return f"{label}（无值）"
    return f"{label}={attr['Value']!r}"


def diff(a: dict, b: dict) -> list[str]:
    """Human-readable differences between two decoded tables."""
    lines: list[str] = []
    a_by = {r["ID"]: r for r in a["List"]}
    b_by = {r["ID"]: r for r in b["List"]}
    if [r["ID"] for r in a["List"]] != [r["ID"] for r in b["List"]]:
        lines.append("[行顺序或行数变化]")
    for rid in sorted(set(a_by) | set(b_by)):
        if rid not in a_by:
            lines.append(f"[新增装备属性] id={rid}: {b_by[rid]}")
            continue
        if rid not in b_by:
            lines.append(f"[删除装备属性] id={rid}")
            continue
        old = [(x.get("AttrID"), x.get("Value")) for x in a_by[rid]["Attrs"]]
        new = [(x.get("AttrID"), x.get("Value")) for x in b_by[rid]["Attrs"]]
        if old == new:
            continue
        label = f" {TARGET_LABEL}" if rid == TARGET_ROW_ID else ""
        lines.append(f"[装备属性 id={rid}{label}] Attrs: {len(old)} 条 -> {len(new)} 条")
        oldmap = {x[0]: x[1] for x in old}
        newmap = {x[0]: x[1] for x in new}
        for aid in sorted(set(oldmap) | set(newmap), key=lambda x: (x is None, x)):
            ov = oldmap.get(aid, "<无>")
            nv = newmap.get(aid, "<无>")
            if ov != nv:
                name = ATTR_NAMES.get(aid, "")
                label2 = f"{aid} {name}".strip()
                lines.append(f"  ~ AttrID {label2}: {ov!r} -> {nv!r}")
    return lines


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump_json(model: dict, path: Path) -> None:
    path.write_text(json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def _show(data: bytes, row_id: int | None = None) -> None:
    model = decode(data)
    if row_id is None:
        row = find_row(model, TARGET_ROW_ID)
    else:
        row = find_row(model, row_id)
    print(f"row ID {row['ID']}: {len(row['Attrs'])} attr(s)")
    for attr in row["Attrs"]:
        print("  - " + _fmt_attr(attr))


# --- CLI -------------------------------------------------------------------
def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "decode" and len(argv) == 4:
        dump_json(decode(Path(argv[2]).read_bytes()), Path(argv[3]))
        return 0
    if cmd == "encode" and len(argv) == 4:
        Path(argv[3]).write_bytes(encode(load_json(Path(argv[2]))))
        return 0
    if cmd == "check" and len(argv) == 4:
        expected = load_json(Path(argv[2]))
        actual = decode(Path(argv[3]).read_bytes())
        if actual != expected:
            print("FAIL: table does not decode back to the JSON source")
            return 1
        print("OK: data decodes back to the JSON source")
        return 0
    if cmd == "patch" and len(argv) == 4:
        base = decode(Path(argv[2]).read_bytes())
        model = build_patch(base)
        dump_json(model, Path(argv[3]))
        row = find_row(model, TARGET_ROW_ID)
        print(f"patch: EquipAttrDesc row {TARGET_ROW_ID} ({TARGET_LABEL}) -> {_fmt_attr(find_attr(row, TARGET_ATTR_ID))}")
        return 0
    if cmd == "diff" and len(argv) == 4:
        a = decode(Path(argv[2]).read_bytes())
        b = decode(Path(argv[3]).read_bytes())
        lines = diff(a, b)
        print("\n".join(lines) if lines else "(no differences)")
        return 0
    if cmd == "show" and len(argv) in (3, 4):
        _show(Path(argv[2]).read_bytes(), int(argv[3]) if len(argv) == 4 else None)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
