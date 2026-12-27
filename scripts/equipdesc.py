#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EquipDesc.data codec + Dasheng unique-effect patch (v2.11).

EquipDesc.data (Black Myth: Wukong 1.0.21.23831, Runtime table) is a bare
protobuf message.  No .proto is shipped; the wire layout verified against all
310 retail rows is:

    EquipDesc
      1  repeated EquipRow List
    EquipRow
      1  int32  ID
      2  int32  body-slot (omitted on head pieces)
      3  string name
      4  string mesh / appearance path
      5  int32
      6  int32
      7  int32
      8  string AnimBlueprint path
      9  string static mesh / face path
      11 int32  series / suit id (observed: 行者 4, 大圣 20, 金身 10, 玄铁 18)
      12 int32  AttrEffectID (EquipAttrDesc row; only gourds use it in the DLC)
      13 int32  EquipEffectID (独门妙用; TalentSDesc id)
      14 string 独门妙用 description text
      17..22 int32

The wire only uses varint and UTF-8 string fields; every retail row has its
field numbers in ascending order.

Each equipment row has at most ONE EquipEffectID (108 retail rows carry f13,
none carries it twice).  All four 神珍大圣 pieces have NO unique effect in
the retail table.  Version history of this patch:

  v2.4  12001 凤翅紫金冠 += 行者头效果 900401 / "疾奔时可饮酒"
  v2.5  12002 锁子黄金甲 += 闭眼禅效果 907007 / EYE_TEXT (kept 12001 行者头)
  v2.6  per user request: REMOVE 疾奔时可饮酒 from 12001, MOVE 闭眼禅 onto
        12001 凤翅紫金冠, and restore 12002 锁子黄金甲 to the retail row.
  v2.7  12002 锁子黄金甲 gains 行者戒箍's 疾奔时可饮酒. Keep 12001 as in v2.6.
  v2.11 12003 点翠飞龙釬 gains 神珍赭黄臂甲's 900623. 12004 藕丝步云履 gains
        神珍锦鳞战袍's 900332. Keep both earlier effects unchanged.

  12001 凤翅紫金冠 (神珍大圣头冠)
    f13 = 907007  (眼罩 / 闭眼禅; TalentSDesc 907007 -> f6='1093')
    f14 = "更容易触发<EquipDetail_LegendDesc_KW>闪身</>"
    Equip 17007 (闭眼禅) carries exactly this f13/f14.  Buff 1093
    (FUStBuffDesc-Talent, "眼罩-增加精准闪避范围") runs
    SetPreciseCompRelativeScale = 1.5 on the player: it enlarges the
    precise-dodge range, not a timed window.  The f14 string is copied
    verbatim from the retail 17007 row.

  12002 锁子黄金甲 (神珍大圣衣甲)
    f13 = 900401  (行者戒箍 10401; TalentSDesc 900401 -> PassiveSkillID 90401)
    f14 = "疾奔时可饮酒"

All other rows, fields and bytes stay identical.

Usage:
    python equipdesc.py decode <in.data> <out.json>
    python equipdesc.py encode <in.json> <out.data>
    python equipdesc.py check  <in.json> <in.data>
    python equipdesc.py patch  <orig.data> <out.json>
    python equipdesc.py diff   <a.data> <b.data>
    python equipdesc.py show   <in.data> [row id]
    python equipdesc.py selftest <in.data>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# --- patch definition -------------------------------------------------------
TARGET_ROW_ID = 12001          # 神珍大圣套·头冠（凤翅紫金冠，Dashengtao）
TARGET_ROW_NAME = "凤翅紫金冠"
TARGET_EFFECT_ID = 907007      # TalentSDesc 907007（眼罩 / 闭眼禅）-> BuffID 1093
TARGET_EFFECT_TEXT = "更容易触发<EquipDetail_LegendDesc_KW>闪身</>"
SOURCE_EQUIP_ID = 17007        # 闭眼禅：f13=907007，f14 与本补丁逐字相同
SOURCE_EQUIP_NAME = "闭眼禅"

PATCH_TARGETS = (
    {
        "row_id": TARGET_ROW_ID,
        "row_name": TARGET_ROW_NAME,
        "slot": "头冠",
        "effect_id": TARGET_EFFECT_ID,
        "effect_text": TARGET_EFFECT_TEXT,
        "source_id": SOURCE_EQUIP_ID,
        "source_name": SOURCE_EQUIP_NAME,
        "source": "闭眼禅 17007 / TalentSDesc 907007 → BuffID 1093（SetPreciseCompRelativeScale 1.5，扩大精准闪避范围）",
    },
    {
        "row_id": 12002,
        "row_name": "锁子黄金甲",
        "slot": "衣甲",
        "effect_id": 900401,
        "effect_text": "疾奔时可饮酒",
        "source_id": 10401,
        "source_name": "行者戒箍",
        "source": "行者戒箍 10401 / TalentSDesc 900401 → PassiveSkillID 90401",
    },
    {
        "row_id": 12003,
        "row_name": "点翠飞龙釬",
        "slot": "臂甲",
        "effect_id": 900623,
        "effect_text": "每消耗一段积攒的棍势，少时内少许增加<EquipDetail_LegendDesc_KW>暴击率</>",
        "source_id": 10623,
        "source_name": "赭黄臂甲",
        "source": "神珍赭黄臂甲 10623 / TalentSDesc 900623",
    },
    {
        "row_id": 12004,
        "row_name": "藕丝步云履",
        "slot": "腿甲",
        "effect_id": 900332,
        "effect_text": "生命不足时，缓缓恢复些微生命，若在水中，效果较大增强",
        "source_id": 10342,
        "source_name": "锦鳞战袍",
        "source": "神珍锦鳞战袍 10342 / TalentSDesc 900332",
    },
)

FIELD_LABELS = {
    1: "ID",
    3: "名称",
    11: "套装ID",
    12: "AttrEffectID",
    13: "EquipEffectID（独门妙用）",
    14: "独门妙用文本",
}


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
    """Split one message into (field number, wire type, raw value) tuples."""
    pos, out = 0, []
    while pos < len(data):
        key, pos = _read_varint(data, pos)
        fno, wt = key >> 3, key & 7
        if fno == 0:
            raise ValueError("field number 0")
        if wt == 0:
            v, pos = _read_varint(data, pos)
        elif wt == 2:
            ln, pos = _read_varint(data, pos)
            if pos + ln > len(data):
                raise ValueError("field length runs past end of data")
            v = data[pos:pos + ln]
            pos += ln
        else:
            raise ValueError(f"EquipDesc: unsupported wire type {wt} for field {fno}")
        out.append((fno, wt, v))
    return out


def _vi(fno: int, value: int) -> bytes:
    return _varint((fno << 3) | 0) + _varint(value)


def _ld(fno: int, payload: bytes) -> bytes:
    return _varint((fno << 3) | 2) + _varint(len(payload)) + payload


# --- codec -----------------------------------------------------------------
def decode(data: bytes) -> dict:
    """Decode a bare EquipDesc message to its JSON model.

    Each row is {"ID": <int>, "Fields": [[fno, value], ...]} in wire order.
    varint fields become int, length-delimited fields become UTF-8 str.
    """
    rows = []
    for fno, wt, payload in _fields(data):
        if fno != 1 or wt != 2:
            raise ValueError(f"unexpected top-level field {fno} wire type {wt}")
        fields: list[list] = []
        for rf, rw, rv in _fields(payload):
            if rw == 0:
                fields.append([rf, rv])
            elif rw == 2:
                try:
                    fields.append([rf, rv.decode("utf-8")])
                except UnicodeDecodeError as exc:
                    raise ValueError(f"field {rf} in EquipDesc row is not UTF-8") from exc
            else:
                raise ValueError(f"unexpected row field {rf} wire type {rw}")
        if not fields or fields[0][0] != 1 or not isinstance(fields[0][1], int):
            raise ValueError("row is missing leading int ID field")
        rows.append({"ID": fields[0][1], "Fields": fields})
    return {"List": rows}


def encode(model: dict) -> bytes:
    """Encode the JSON model back to a bare EquipDesc message."""
    out = bytearray()
    for row in model["List"]:
        fields = row.get("Fields", [])
        if not fields or fields[0][0] != 1 or not isinstance(fields[0][1], int):
            raise ValueError(f"row {row.get('ID')!r} is missing leading int ID field")
        if "ID" in row and row["ID"] != fields[0][1]:
            raise ValueError(f"row ID {row['ID']} does not match Fields[0] {fields[0][1]}")
        body = bytearray()
        for item in fields:
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                raise ValueError(f"bad field entry {item!r}")
            fno, val = item
            if not isinstance(fno, int) or fno <= 0:
                raise ValueError(f"bad field number {fno!r}")
            if isinstance(val, bool):
                raise ValueError(f"unexpected bool value for field {fno}")
            if isinstance(val, int):
                if val < 0:
                    raise ValueError(f"negative value for field {fno} is not supported")
                body += _vi(fno, val)
            elif isinstance(val, str):
                body += _ld(fno, val.encode("utf-8"))
            else:
                raise ValueError(f"unsupported value type for field {fno}: {type(val).__name__}")
        out += _ld(1, bytes(body))
    return bytes(out)


# --- patch / reporting -----------------------------------------------------
def find_row(model: dict, row_id: int) -> dict:
    rows = [r for r in model["List"] if r["ID"] == row_id]
    if len(rows) != 1:
        raise ValueError(f"expected exactly one row with ID {row_id}, found {len(rows)}")
    return rows[0]


def field_map(row: dict, *, strict: bool = False) -> dict[int, int | str]:
    """Map field number -> value (last one wins on the few rows with repeated fields)."""
    result: dict[int, int | str] = {}
    for fno, value in row["Fields"]:
        if strict and fno in result:
            raise ValueError(f"row {row['ID']}: duplicate field {fno}")
        result[fno] = value
    return result


def _set_field(row: dict, fno: int, value: int | str) -> None:
    for item in row["Fields"]:
        if item[0] == fno:
            item[1] = value
            return
    row["Fields"].append([fno, value])
    row["Fields"].sort(key=lambda item: item[0])


def build_patch(base: dict) -> dict:
    """Copy each source's effect and description, preserving all other fields."""
    model = json.loads(json.dumps(base))
    for target in PATCH_TARGETS:
        source = field_map(find_row(base, target["source_id"]), strict=True)
        expected = (target["source_name"], target["effect_id"], target["effect_text"])
        if (source.get(3), source.get(13), source.get(14)) != expected:
            raise ValueError(f"unknown source effect on row {target['source_id']}: expected {expected!r}")
        row = find_row(model, target["row_id"])
        current = field_map(row, strict=True)
        if current.get(3) != target["row_name"]:
            raise ValueError(f"row {target['row_id']} is not {target['row_name']}: {current.get(3)!r}")
        if current.get(13) not in (None, target["effect_id"]):
            raise ValueError(f"row {target['row_id']} already has a different f13: {current.get(13)!r}")
        if current.get(14) not in (None, target["effect_text"]):
            raise ValueError(f"row {target['row_id']} already has a different f14: {current.get(14)!r}")
        _set_field(row, 13, source[13])
        _set_field(row, 14, source[14])
    return model


def diff(a: dict, b: dict) -> list[str]:
    """Human-readable field-level differences between two decoded tables."""
    lines: list[str] = []
    a_by = {r["ID"]: r for r in a["List"]}
    b_by = {r["ID"]: r for r in b["List"]}
    if [r["ID"] for r in a["List"]] != [r["ID"] for r in b["List"]]:
        lines.append("[行顺序或行数变化]")

    def by_field(row: dict) -> dict[int, list[int | str]]:
        out: dict[int, list[int | str]] = {}
        for fno, value in row["Fields"]:
            out.setdefault(fno, []).append(value)
        return out

    def fmt(values: list[int | str]) -> str:
        return "<无>" if not values else (repr(values[0]) if len(values) == 1 else repr(values))

    labels = {target["row_id"]: target["row_name"] for target in PATCH_TARGETS}
    for rid in sorted(set(a_by) | set(b_by)):
        label = f" {labels[rid]}" if rid in labels else ""
        if rid not in a_by:
            lines.append(f"[新增装备] id={rid}{label}")
            continue
        if rid not in b_by:
            lines.append(f"[删除装备] id={rid}{label}")
            continue
        if a_by[rid]["Fields"] == b_by[rid]["Fields"]:
            continue
        af = by_field(a_by[rid])
        bf = by_field(b_by[rid])
        for fno in sorted(set(af) | set(bf)):
            if af.get(fno) == bf.get(fno):
                continue
            name = FIELD_LABELS.get(fno, "")
            key = f"f{fno}" + (f"（{name}）" if name else "")
            lines.append(f"[装备 id={rid}{label}] {key}: {fmt(af.get(fno, []))} -> {fmt(bf.get(fno, []))}")
    return lines


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump_json(model: dict, path: Path) -> None:
    path.write_text(json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def describe_row(row: dict) -> str:
    fields = field_map(row)
    bits = [f"名称={fields.get(3)!r}", f"套装ID={fields.get(11, '<无>')}", f"AttrEffectID={fields.get(12, '<无>')}",
            f"EquipEffectID={fields.get(13, '<无>')}"]
    if 14 in fields:
        bits.append(f"独门妙用={fields[14]!r}")
    return "，".join(bits)


def _show(data: bytes, row_id: int | None = None) -> None:
    model = decode(data)
    row = find_row(model, row_id if row_id is not None else TARGET_ROW_ID)
    print(f"row ID {row['ID']}: {describe_row(row)}")
    for fno, val in row["Fields"]:
        name = FIELD_LABELS.get(fno, "")
        print(f"  f{fno:<2} {name}: {val!r}")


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
        for target in PATCH_TARGETS:
            print(f"patch: EquipDesc row {target['row_id']} ({target['row_name']}) -> "
                  f"EquipEffectID={target['effect_id']}, 独门妙用={target['effect_text']!r}")
        return 0
    if cmd == "diff" and len(argv) == 4:
        lines = diff(decode(Path(argv[2]).read_bytes()), decode(Path(argv[3]).read_bytes()))
        print("\n".join(lines) if lines else "(no differences)")
        return 0
    if cmd == "show" and len(argv) in (3, 4):
        _show(Path(argv[2]).read_bytes(), int(argv[3]) if len(argv) == 4 else None)
        return 0
    if cmd == "selftest" and len(argv) == 3:
        raw = Path(argv[2]).read_bytes()
        model = decode(raw)
        ok = encode(model) == raw
        print(f"{'PASS' if ok else 'FAIL'}: {len(model['List'])} rows, {len(raw)} bytes, decode -> encode byte-identical")
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
