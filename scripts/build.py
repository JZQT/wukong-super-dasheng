#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the mod pak from src/ (stdlib only, needs Python 3).

The patch suffix on super_dasheng_1_P.pak raises its priority over the retail update.
v2.14 packs nine PBTable tables and simplified Chinese strings into one pak:
  * NoneRuntime/FUStSuitDesc.data  — 神珍大圣套 / 行者套 / 金身套 / 玄铁套 / 凡品大圣套
  * Runtime/EquipAttrDesc.data     — 青田葫芦盛酒量 1 口 -> 5 口、四件珍玩属性
  * Runtime/EquipDesc.data         — 凤翅紫金冠 12001「更容易触发闪身」
                                     锁子黄金甲 12002「疾奔时可饮酒」
                                     点翠飞龙釬 12003「消耗积攒的棍势增加暴击率」
                                     藕丝步云履 12004「生命不足时缓回，水中增强」
                                     四件珍玩保留原有套装和外观，增加属性、天赋和分行说明
  * Runtime/ConsumeDesc.data       — 龙膏 2012 增加六种酒的附加效果
  * NoneRuntime/FUStBuffDesc-Item.data — 拆出缓回、回蓝、元气及移速
  * NoneRuntime/FUStBuffIconDesc.data — 保留原版图标和龙膏的移速、下一击攻击图标

  * Runtime/ItemDesc.data — 龙膏说明与 22 种人间丹药的十倍随身上限
  * Runtime/TalentSDesc.data — 不空的三档携带效果和四件珍玩的被动与增益
  * Runtime/SoulSkillDesc.data — 不空的六阶携带说明
  * Localization/Game/zh/Game.locres — 龙膏、不空和四件珍玩的简体中文说明

Steps (any failure aborts with a non-zero exit code and leaves no half-built pak):
  1. Round-trip the three equipment baselines and check retail wine table hashes.
  2. Apply the cross-table patches to the three JSON models and the other tables.
  3. Pack the staged tables into dist/<pakName>.pak with b1pak.py (mount = b1/Content/).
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
import loong_balm
import loong_balm_text
import medicine
import non_void
import curios

ORIG = ROOT / "orig"
SRC = ROOT / "src"
DIST = ROOT / "dist"
STAGE = DIST / "_stage"
B1PAK = SCRIPTS / "b1pak.py"

# Both the gameplay tables and the localization resource are below Content/.
PAK_MOUNT = "../../../b1/Content/"
TABLE_PREFIX = "00Main/PBTable/"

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
    for target in equipdesc.PATCH_TARGETS:
        row = equipdesc.find_row(new, target["row_id"])
        print(f"    大圣套{target['slot']} EquipDesc id={target['row_id']} {target['row_name']}：")
        fields = equipdesc.field_map(row, strict=True)
        print(f"      f13 EquipEffectID -> {fields.get(13)}")
        print(f"      f14 独门妙用 -> {fields.get(14)!r}")
        print(f"      结果：{equipdesc.describe_row(row)}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    mod = json.loads((ROOT / "mod.json").read_text(encoding="utf-8-sig"))
    pak_name = mod["pakName"]
    pak = DIST / f"{pak_name}.pak"

    if STAGE.exists():
        shutil.rmtree(STAGE)
    DIST.mkdir(parents=True, exist_ok=True)
    candidate = STAGE / pak.name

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
    models = {}
    for table in TABLES:
        _, path, _ = paths_for(table)
        if not path.exists():
            fail(f"missing source table {path}")
        models[table["name"]] = table["codec"].load_json(path)

    wine = loong_balm.build(ORIG)
    extra = {TABLE_PREFIX + name: data for name, data in wine.items()}
    extra.update(loong_balm_text.build(ORIG))
    extra[loong_balm_text.ITEMS] = medicine.raise_limits(
        extra[loong_balm_text.ITEMS], wine[loong_balm.CONSUME]
    )
    extra.update(non_void.build(ORIG, extra[loong_balm_text.ZH]))
    curios.apply(models["EquipDesc"], models["EquipAttrDesc"], extra)

    stage_bytes: dict[str, bytes] = {}
    files: list[str] = []
    for table in TABLES:
        _, _, stage_path = paths_for(table)
        model = models[table["name"]]
        data = table["codec"].encode(model)
        stage_path.parent.mkdir(parents=True, exist_ok=True)
        stage_path.write_bytes(data)
        if table["codec"].decode(data) != model:
            fail(f"{table['name']} does not decode back to the staged model")
        stage_bytes[table["name"]] = data
        files.append(f"{TABLE_PREFIX}{table['entry']}={stage_path}")
        print(f"    OK: {table['game_path']} -> {len(data)} bytes (matches staged model)")

    for entry, data in extra.items():
        stage_path = STAGE / "b1/Content" / entry
        stage_path.parent.mkdir(parents=True, exist_ok=True)
        stage_path.write_bytes(data)
        files.append(f"{entry}={stage_path}")
        print(f"    OK: {entry} -> {len(data)} bytes")

    # 3. pack ---------------------------------------------------------------------
    print("[3/4] pack")
    print(f"    mount: {PAK_MOUNT}")
    # Group by directory, preserving the original order inside each folder.
    files.sort(key=lambda spec: spec.partition("=")[0].rpartition("/")[0])
    for spec in files:
        print(f"    entry: {spec.partition('=')[0]}")
    run([str(B1PAK), "pack", str(candidate), PAK_MOUNT, *files], "packing failed")
    if not candidate.exists() or candidate.stat().st_size == 0:
        fail("pak was not created")

    # 4. check --------------------------------------------------------------------
    print("[4/4] verify pak contents")
    run([str(B1PAK), "check", str(candidate), *files], "pak contents do not match the staged tables")
    candidate.replace(pak)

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
    for entry, data in extra.items():
        print(f"  stage {entry}   {len(data)} bytes  sha256 {sha256(data)}")
    pak_bytes = pak.read_bytes()
    print(f"  dist/{pak.name}  {len(pak_bytes)} bytes  sha256 {sha256(pak_bytes)}")

    shutil.rmtree(STAGE)
    print(f"\nBuilt: {pak}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
