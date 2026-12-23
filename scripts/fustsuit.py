# -*- coding: utf-8 -*-
"""FUStSuitDesc.data codec + patch generator for Black Myth: Wukong.

FUStSuitDesc.data is a bare protobuf message (no length prefix), schema
(Black Myth: Wukong build 1.0.21.23831), field numbers taken from the game's
own BtlB1 protobuf definitions (GSE.ProtobufDB.dll) and verified against the
retail table:

    TBFUStSuitDesc
      1  repeated FUStSuitDesc List
    FUStSuitDesc
      1  int32  ID
      2  string SuitName
      3  repeated FUStSuitInfo SuitInfo
      4  FUStRedQualityInfo RedQualityInfo   (always written, 0 bytes if empty)
      5  int32  LocalizationTag
    FUStSuitInfo
      1  int32  TriggerNum         pieces needed
      2  int32  AttrEffectID       optional raw attribute effect (e.g. 705)
      3  int32  SuitEffectID       talent id in TalentSDesc
      4  string SuitEffectDesc     text shown in the tooltip
    FUStRedQualityInfo
      1  int32  AttrEffectID       (not present in the retail table)
      2  int32  TalentID           "divine" (red quality) bonus talent
      3  string RedQualityEffectDesc

Usage:
    python fustsuit.py decode <in.data> <out.json>
    python fustsuit.py encode <in.json> <out.data>
    python fustsuit.py check  <in.json> <in.data>
    python fustsuit.py patch  <orig.data> <out.json>     generate this mod's table
    python fustsuit.py diff   <a.data> <b.data>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

TYPE_NAME = "BtlB1.TBFUStSuitDesc"

# --- patch definition -------------------------------------------------------
TARGET_SUIT_ID = 20    # 试比天高 —— 神珍大圣套（凤翅紫金冠 / 锁子黄金甲 / 点翠飞龙釬 / 藕丝步云履 + 如意金箍棒）
# 要搬进大圣套的源套装：
#   4  日行千里（行者套）
#   10 借假修真（金身套）
#   18 铜心铁胆（玄铁套）
SOURCE_SUIT_IDS = (4, 10, 18)
# 源套装原有的套装效果沿用其原激活件数；需要特殊映射的写在这里（当前无需覆盖）。
TRIGGER_OVERRIDES = {900411: 2, 900412: 4}
# 行者套的神珍（红品）词条 900421 没有激活件数；这里把它挂在 4 件上：
# 4 件行者披挂即可凑齐行者套，对应到大圣套即“四件大圣披挂”（4 件时已生效；5 件含金箍棒同样生效）。
# 金身套、玄铁套的 RedQualityInfo 在零售表里为空，没有红品词条可搬。
RED_TALENT_TRIGGER = 4


# --- protobuf wire primitives ----------------------------------------------
def _varint(n: int) -> bytes:
    if n < 0:
        raise ValueError(f"negative varint {n} is not supported by this schema")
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
        if fno == 0:
            raise ValueError("field number 0")
        out.append((fno, wt, v))
    return out


def _ld(fno: int, payload: bytes) -> bytes:
    return _varint((fno << 3) | 2) + _varint(len(payload)) + payload


def _vi(fno: int, value: int) -> bytes:
    return _varint((fno << 3) | 0) + _varint(value)


def _text(raw: bytes) -> str:
    return raw.decode("utf-8")


# --- decode ----------------------------------------------------------------
def _decode_suit_info(b: bytes) -> dict:
    vals: dict = {}
    order: list[str] = []
    names = {1: "TriggerNum", 2: "AttrEffectID", 3: "SuitEffectID", 4: "SuitEffectDesc"}
    for fno, wt, v in _fields(b):
        if fno not in names:
            raise ValueError(f"FUStSuitInfo: unknown field {fno}")
        if (fno == 4) != (wt == 2):
            raise ValueError(f"FUStSuitInfo: field {fno} has wire type {wt}")
        vals[fno] = _text(v) if wt == 2 else v
    if 1 not in vals:
        raise ValueError("FUStSuitInfo without TriggerNum")
    out: dict = {"TriggerNum": vals[1]}
    for fno in (2, 3, 4):
        if fno in vals:
            out[names[fno]] = vals[fno]
    return out


def _decode_red(b: bytes) -> dict:
    names = {1: "AttrEffectID", 2: "TalentID", 3: "RedQualityEffectDesc"}
    out: dict = {}
    for fno, wt, v in _fields(b):
        if fno not in names:
            raise ValueError(f"FUStRedQualityInfo: unknown field {fno}")
        if (fno == 3) != (wt == 2):
            raise ValueError(f"FUStRedQualityInfo: field {fno} has wire type {wt}")
        out[names[fno]] = _text(v) if wt == 2 else v
    return out


def _decode_entry(b: bytes) -> dict:
    vals: dict = {}
    infos: list[dict] = []
    red: dict = {}
    for fno, wt, v in _fields(b):
        if fno == 1 and wt == 0:
            vals["ID"] = v
        elif fno == 2 and wt == 2:
            vals["SuitName"] = _text(v)
        elif fno == 3 and wt == 2:
            infos.append(_decode_suit_info(v))
        elif fno == 4 and wt == 2:
            red = _decode_red(v)
        elif fno == 5 and wt == 0:
            vals["LocalizationTag"] = v
        else:
            raise ValueError(f"FUStSuitDesc: unexpected field {fno} (wire type {wt})")
    if "ID" not in vals:
        raise ValueError("FUStSuitDesc without ID")
    out: dict = {"ID": vals["ID"]}
    if "SuitName" in vals:
        out["SuitName"] = vals["SuitName"]
    out["SuitInfo"] = infos
    out["RedQualityInfo"] = red
    if "LocalizationTag" in vals:
        out["LocalizationTag"] = vals["LocalizationTag"]
    return out


def decode(data: bytes) -> dict:
    """Binary table -> JSON-ready dict, preserving the game's entries/values."""
    out = {"$type": TYPE_NAME, "List": []}
    for fno, wt, v in _fields(data):
        if fno != 1 or wt != 2:
            raise ValueError(f"TBFUStSuitDesc: unexpected top-level field {fno} (wire type {wt})")
        out["List"].append(_decode_entry(v))
    return out


# --- encode ----------------------------------------------------------------
def _encode_info(info: dict) -> bytes:
    known = {"TriggerNum", "AttrEffectID", "SuitEffectID", "SuitEffectDesc"}
    unknown = set(info) - known
    if unknown:
        raise ValueError(f"FUStSuitInfo: unknown keys {sorted(unknown)}")
    if "TriggerNum" not in info:
        raise ValueError("FUStSuitInfo: TriggerNum is required")
    out = _vi(1, info["TriggerNum"])
    if info.get("AttrEffectID"):
        out += _vi(2, info["AttrEffectID"])
    if info.get("SuitEffectID"):
        out += _vi(3, info["SuitEffectID"])
    if "SuitEffectDesc" in info:
        out += _ld(4, info["SuitEffectDesc"].encode("utf-8"))
    return out


def _encode_red(red: dict) -> bytes:
    known = {"AttrEffectID", "TalentID", "RedQualityEffectDesc"}
    unknown = set(red) - known
    if unknown:
        raise ValueError(f"FUStRedQualityInfo: unknown keys {sorted(unknown)}")
    out = b""
    if red.get("AttrEffectID"):
        out += _vi(1, red["AttrEffectID"])
    if red.get("TalentID"):
        out += _vi(2, red["TalentID"])
    if "RedQualityEffectDesc" in red:
        out += _ld(3, red["RedQualityEffectDesc"].encode("utf-8"))
    return out


def _encode_entry(entry: dict) -> bytes:
    known = {"ID", "SuitName", "SuitInfo", "RedQualityInfo", "LocalizationTag"}
    unknown = set(entry) - known
    if unknown:
        raise ValueError(f"FUStSuitDesc: unknown keys {sorted(unknown)}")
    if "ID" not in entry:
        raise ValueError("FUStSuitDesc: ID is required")
    out = _vi(1, entry["ID"])
    if "SuitName" in entry:
        out += _ld(2, entry["SuitName"].encode("utf-8"))
    for info in entry.get("SuitInfo", []):
        out += _ld(3, _encode_info(info))
    out += _ld(4, _encode_red(entry.get("RedQualityInfo", {})))
    if "LocalizationTag" in entry:
        out += _vi(5, entry["LocalizationTag"])
    return out


def encode(model: dict) -> bytes:
    """JSON-ready dict -> binary table (canonical ascending field order)."""
    if not isinstance(model, dict) or "List" not in model:
        raise ValueError("table JSON must be an object with a List array")
    extra = set(model) - {"$type", "List"}
    if extra:
        raise ValueError(f"table JSON: unknown keys {sorted(extra)}")
    if "$type" in model and model["$type"] != TYPE_NAME:
        raise ValueError(f"table JSON: $type must be {TYPE_NAME}")
    out = b""
    for entry in model["List"]:
        out += _ld(1, _encode_entry(entry))
    return out


# --- patch -----------------------------------------------------------------
def find_suit(model: dict, suit_id: int) -> dict:
    for s in model["List"]:
        if s["ID"] == suit_id:
            return s
    raise KeyError(f"suit id {suit_id} not found")


def build_patch(base: dict) -> dict:
    """Return a copy of `base` with 行者套 + 金身套 + 玄铁套's set bonuses added to 大圣套.

    Every SuitInfo entry of the source suits is copied verbatim (including any
    AttrEffectID if a future game build adds one), keeping the source trigger
    count unless TRIGGER_OVERRIDES says otherwise.  A source suit's
    RedQualityInfo talent is carried over as a normal SuitInfo entry at
    RED_TALENT_TRIGGER; suits without one (金身套 id=10, 玄铁套 id=18 in the
    retail table) contribute only their SuitInfo entries.  New entries are
    stably ordered by TriggerNum so the tooltip lists the 2-piece bonuses
    together, then the 4-piece ones.
    """
    model = json.loads(json.dumps(base, ensure_ascii=False))
    target = find_suit(model, TARGET_SUIT_ID)

    added: list[dict] = []
    for source_id in SOURCE_SUIT_IDS:
        source = find_suit(model, source_id)
        for info in source["SuitInfo"]:
            effect_id = info.get("SuitEffectID")
            trigger = TRIGGER_OVERRIDES.get(effect_id, info["TriggerNum"])
            entry: dict = {"TriggerNum": trigger}
            if info.get("AttrEffectID"):
                entry["AttrEffectID"] = info["AttrEffectID"]
            if effect_id:
                entry["SuitEffectID"] = effect_id
            entry["SuitEffectDesc"] = info["SuitEffectDesc"]
            added.append(entry)
        red = source.get("RedQualityInfo") or {}
        if red.get("TalentID"):
            added.append({
                "TriggerNum": RED_TALENT_TRIGGER,
                "SuitEffectID": red["TalentID"],
                "SuitEffectDesc": red["RedQualityEffectDesc"],
            })
    added.sort(key=lambda i: i["TriggerNum"])  # stable: 2-piece group first, then 3/4/5

    have = {i.get("SuitEffectID") for i in target["SuitInfo"]}
    for info in added:
        if info.get("SuitEffectID") in have:
            continue  # already patched (idempotent)
        target["SuitInfo"].append(info)
        have.add(info.get("SuitEffectID"))
    return model


# --- reporting -------------------------------------------------------------
def describe(info: dict) -> str:
    bits = [f"{info['TriggerNum']} 件"]
    if info.get("SuitEffectID"):
        bits.append(f"效果ID {info['SuitEffectID']}")
    if info.get("AttrEffectID"):
        bits.append(f"属性ID {info['AttrEffectID']}")
    bits.append(f"文本：{info.get('SuitEffectDesc', '')!r}")
    return "，".join(bits)


def diff(a: dict, b: dict) -> list[str]:
    """Human-readable differences between two decoded tables."""
    lines: list[str] = []
    a_by = {s["ID"]: s for s in a["List"]}
    b_by = {s["ID"]: s for s in b["List"]}
    for sid in sorted(set(a_by) | set(b_by)):
        if sid not in a_by:
            lines.append(f"[新增套装] id={sid}")
            continue
        if sid not in b_by:
            lines.append(f"[删除套装] id={sid}")
            continue
        sa, sb = a_by[sid], b_by[sid]
        for key in ("SuitName", "LocalizationTag", "RedQualityInfo"):
            if sa.get(key) != sb.get(key):
                lines.append(f"id={sid} {key}: {sa.get(key)!r} -> {sb.get(key)!r}")
        old = [(i.get("TriggerNum"), i.get("SuitEffectID"), i.get("AttrEffectID"), i.get("SuitEffectDesc")) for i in sa["SuitInfo"]]
        new = [(i.get("TriggerNum"), i.get("SuitEffectID"), i.get("AttrEffectID"), i.get("SuitEffectDesc")) for i in sb["SuitInfo"]]
        if old != new:
            lines.append(f"[套装 id={sid} {sb.get('SuitName', '')}] SuitInfo: {len(old)} 条 -> {len(new)} 条")
            for entry in new:
                if entry not in old:
                    lines.append(f"  + 新增：{describe(dict(TriggerNum=entry[0], SuitEffectID=entry[1], AttrEffectID=entry[2], SuitEffectDesc=entry[3]))}")
            for entry in old:
                if entry not in new:
                    lines.append(f"  - 移除：{describe(dict(TriggerNum=entry[0], SuitEffectID=entry[1], AttrEffectID=entry[2], SuitEffectDesc=entry[3]))}")
    return lines


def load_json(path: Path) -> dict:
    # utf-8-sig: tolerate a BOM if the file was saved by Windows Notepad / PowerShell
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump_json(model: dict, path: Path) -> None:
    path.write_text(json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


# --- CLI -------------------------------------------------------------------
def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "decode" and len(argv) == 4:
        data = Path(argv[2]).read_bytes()
        dump_json(decode(data), Path(argv[3]))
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
        dump_json(build_patch(base), Path(argv[3]))
        return 0
    if cmd == "diff" and len(argv) == 4:
        a = decode(Path(argv[2]).read_bytes())
        b = decode(Path(argv[3]).read_bytes())
        lines = diff(a, b)
        print("\n".join(lines) if lines else "(no differences)")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
