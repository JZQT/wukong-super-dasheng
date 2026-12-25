#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the mod pak from src/ (stdlib only, needs Python 3).

The output file name comes from mod.json's "pakName" (currently super_dasheng.pak).
v2.4 packs three PBTable tables into one pak:
  * NoneRuntime/FUStSuitDesc.data  — 大圣套 / 行者套 / 金身套 / 玄铁套 四套合一
  * Runtime/EquipAttrDesc.data     — 青田葫芦盛酒量 1 口 -> 5 口
  * Runtime/EquipDesc.data         — 神珍大圣套头冠 12001 加行者戒箍独门妙用「疾奔时可饮酒」

Steps (any failure aborts with a non-zero exit code and leaves no half-built pak):
  1. Baseline sanity: every retail table in orig/ must survive decode -> encode unchanged.
  2. Encode every table under src/ to protobuf, verify it decodes back to the JSON source.
  3. Pack the staged tables into dist/<pakName>.pak with b1pak.py (mount = PBTable/).
  4. Read every file back from the pak and compare it with the staged bytes (b1pak.py check).
Finally each table diff (orig -> new) and SHA-256 hashes are printed.

Run:  python -I scripts/build.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import equipdesc   # noqa: E402  (same folder)
import equipattr  # noqa: E402  (same folder)
import fustsuit    # noqa: E402  (same folder)

ORIG = ROOT / "orig"
SRC = ROOT / "src"
DIST = ROOT / "dist"
STAGE = DIST / "_stage"
B1PAK = SCRIPTS / "b1pak.py"

# Mount at PBTable/ and mirror each retail chunk's logical path:
#   ../../../b1/Content/00Main/PBTable/NoneRuntime/FUStSuitDesc.data
#   ../../../b1/Content/00Main/PBTable/Runtime/EquipAttrDesc.data
#   ../../../b1/Content/00Main/PBTable/Runtime/EquipDesc.data
PAK_MOUNT = "../../../b1/Content/00Main/PBTable/"

TABLES = [
    {
        "name": "FUStSuitDesc",
        "codec": fustsuit,
        "game_path": "b1/Content/00Main/PBTable/NoneRuntime/FUStSuitDesc.data",
        "entry": "NoneRuntime/FUStSuitDesc.data",
    },
    {
        "name": "EquipAttrDesc",
        "codec": equipattr,
        "game_path": "b1/Content/00Main/PBTable/Runtime/EquipAttrDesc.data",
        "entry": "Runtime/EquipAttrDesc.data",
    },
    {
        "name": "EquipDesc",
        "codec": equipdesc,
        "game_path": "b1/Content/00Main/PBTable/Runtime/EquipDesc.data",
        "entry": "Runtime/EquipDesc.data",
    },
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fail(msg: str) -> None:
    print(f"BUILD FAILED: {msg}", file=sys.stderr)
    raise SystemExit(1)


def run(args: list[str], what: str) -> None:
    proc = subprocess.run([sys.executable, "-I", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if out:
        print("    " + out.replace("\n", "\n    "))
    if proc.returncode != 0:
        if err:
            print("    " + err.replace("\n", "\n    "), file=sys.stderr)
        fail(f"{what} (exit code {proc.returncode})")
    if err:
        print("    " + err.replace("\n", "\n    "), file=sys.stderr)


def paths_for(table: dict) -> tuple[Path, Path, Path]:
    name = table["name"]
    orig = ORIG / f"{name}.data"
    json_path = SRC / (table["game_path"][: -len(".data")] + ".json")
    stage_path = STAGE / table["game_path"]
    return orig, json_path, stage_path


def report_suit(base: dict, new: dict) -> None:
    target = fustsuit.find_suit(new, fustsuit.TARGET_SUIT_ID)
    print(f"    大圣套 id={fustsuit.TARGET_SUIT_ID} {target.get('SuitName', '')} 现在的套装词条：")
    for info in target["SuitInfo"]:
        print(f"      - {fustsuit.describe(info)}")


def report_equipattr(base: dict, new: dict) -> None:
    row = equipattr.find_row(new, equipattr.TARGET_ROW_ID)
    attr = equipattr.find_attr(row, equipattr.TARGET_ATTR_ID)
    old_row = equipattr.find_row(base, equipattr.TARGET_ROW_ID)
    old_attr = equipattr.find_attr(old_row, equipattr.TARGET_ATTR_ID)
    print(f"    青田葫芦 EquipAttrDesc id={equipattr.TARGET_ROW_ID}: attr {equipattr.TARGET_ATTR_ID} "
          f"{old_attr.get('Value')!r} -> {attr.get('Value')!r} 口（回酒速度逻辑不改）")


def report_equipdesc(base: dict, new: dict) -> None:
    row = equipdesc.find_row(new, equipdesc.TARGET_ROW_ID)
    print(f"    大圣套头冠 EquipDesc id={equipdesc.TARGET_ROW_ID} {equipdesc.TARGET_ROW_NAME}：")
    print(f"      f13 EquipEffectID -> {equipdesc.TARGET_EFFECT_ID} "
          f"（TalentSDesc {equipdesc.TARGET_EFFECT_ID} -> PassiveSkillID {equipdesc.TARGET_PASSIVE_SKILL_ID}）")
    print(f"      f14 独门妙用 -> {equipdesc.TARGET_EFFECT_TEXT!r} "
          f"（行者戒箍 10441 / 900441 同样指向 PassiveSkillID {equipdesc.TARGET_PASSIVE_SKILL_ID}）")
    print(f"      结果：{equipdesc.describe_row(row)}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    mod = json.loads((ROOT / "mod.json").read_text(encoding="utf-8-sig"))
    pak_name = mod.get("pakName", "super_dasheng")
    pak = DIST / f"{pak_name}.pak"

    if STAGE.exists():
        shutil.rmtree(STAGE)
    if pak.exists():
        pak.unlink()
    DIST.mkdir(parents=True, exist_ok=True)

    # 1. baseline -----------------------------------------------------------------
    print("[1/4] baseline round-trip check")
    bases: dict[str, tuple[dict, bytes]] = {}
    for table in TABLES:
        orig, _json_path, _stage_path = paths_for(table)
        if not orig.exists():
            fail(f"missing original table {orig}")
        orig_bytes = orig.read_bytes()
        base = table["codec"].decode(orig_bytes)
        if table["codec"].encode(base) != orig_bytes:
            fail(f"orig/{table['name']}.data does not survive decode -> encode unchanged; the codec would corrupt untouched data")
        bases[table["name"]] = (base, orig_bytes)
        print(f"    OK: {table['name']}: {len(base['List'])} rows, {len(orig_bytes)} bytes, byte-identical round-trip")

    # 2. encode src ---------------------------------------------------------------
    print("[2/4] encode src -> protobuf and verify")
    models: dict[str, dict] = {}
    stage_bytes: dict[str, bytes] = {}
    files: list[str] = []
    for table in TABLES:
        _orig, json_path, stage_path = paths_for(table)
        if not json_path.exists():
            fail(f"missing source table {json_path}")
        model = table["codec"].load_json(json_path)
        data = table["codec"].encode(model)
        stage_path.parent.mkdir(parents=True, exist_ok=True)
        stage_path.write_bytes(data)
        if table["codec"].decode(data) != model:
            fail(f"{json_path.relative_to(ROOT)} does not decode back to its JSON source")
        models[table["name"]] = model
        stage_bytes[table["name"]] = data
        files.append(f"{table['entry']}={stage_path}")
        print(f"    OK: {table['game_path']} -> {len(data)} bytes (decodes back to JSON source)")

    # 3. pack ---------------------------------------------------------------------
    print("[3/4] pack")
    print(f"    mount: {PAK_MOUNT}")
    for table in TABLES:
        print(f"    entry: {table['entry']}")
    run([str(B1PAK), "pack", str(pak), PAK_MOUNT, *files], "packing failed")
    if not pak.exists() or pak.stat().st_size == 0:
        fail("pak was not created")

    # 4. check --------------------------------------------------------------------
    print("[4/4] verify pak contents")
    run([str(B1PAK), "check", str(pak), *files], "pak contents do not match the staged tables")

    # report ------------------------------------------------------------------------
    print()
    print("=== diff: orig -> patched tables ===")
    for table in TABLES:
        codec = table["codec"]
        base = bases[table["name"]][0]
        new = models[table["name"]]
        print(f"[{table['name']}]")
        lines = codec.diff(base, new)
        if lines:
            print("\n".join("  " + line for line in lines))
        else:
            print("  (no differences)")
        if table["name"] == "FUStSuitDesc":
            report_suit(base, new)
        elif table["name"] == "EquipAttrDesc":
            report_equipattr(base, new)
        elif table["name"] == "EquipDesc":
            report_equipdesc(base, new)

    print()
    print("=== files ===")
    for table in TABLES:
        orig_bytes = bases[table["name"]][1]
        new_bytes = stage_bytes[table["name"]]
        print(f"  orig/{table['name']}.data   {len(orig_bytes)} bytes  sha256 {sha256(orig_bytes)}")
        print(f"  stage {table['entry']}   {len(new_bytes)} bytes  sha256 {sha256(new_bytes)}")
    pak_bytes = pak.read_bytes()
    print(f"  dist/{pak.name}  {len(pak_bytes)} bytes  sha256 {sha256(pak_bytes)}")

    shutil.rmtree(STAGE)
    print(f"\nBuilt: {pak}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
