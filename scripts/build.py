#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the mod pak from src/ (stdlib only, needs Python 3).

The output file name comes from mod.json's "pakName" (currently super_dasheng.pak).

Steps (any failure aborts with a non-zero exit code and leaves no half-built pak):
  1. Baseline sanity: the retail table in orig/ must survive decode -> encode unchanged.
  2. Encode every table under src/ to protobuf, verify it decodes back to the JSON source.
  3. Pack the staged tables into dist/<pakName>.pak with b1pak.py (mount = deepest shared game folder).
  4. Read every file back from the pak and compare it with the staged bytes (b1pak.py check).
Finally the table diff (orig -> new) and SHA-256 hashes are printed.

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
import fustsuit  # noqa: E402  (same folder)

ORIG = ROOT / "orig" / "FUStSuitDesc.data"
SRC = ROOT / "src"
DIST = ROOT / "dist"
STAGE = DIST / "_stage"
B1PAK = SCRIPTS / "b1pak.py"

# Where the table lives in the game, and how we spell it inside the mod pak.
# We mount the pak one folder higher (PBTable/) and store the table under NoneRuntime/,
# exactly mirroring the retail chunk's logical path:
#   ../../../b1/Content/00Main/PBTable/NoneRuntime/FUStSuitDesc.data
# (mounting at .../NoneRuntime/ would put the file in the pak's root "/" folder and
#  yield a logical path with a doubled slash, so we avoid that layout.)
GAME_TABLE = "b1/Content/00Main/PBTable/NoneRuntime/FUStSuitDesc.data"
PAK_MOUNT = "../../../b1/Content/00Main/PBTable/"
PAK_NAME = "NoneRuntime/FUStSuitDesc.data"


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
    orig_bytes = ORIG.read_bytes()
    base = fustsuit.decode(orig_bytes)
    if fustsuit.encode(base) != orig_bytes:
        fail("orig/FUStSuitDesc.data does not survive decode -> encode unchanged; the codec would corrupt untouched data")
    print(f"    OK: {len(base['List'])} suits, {len(orig_bytes)} bytes, byte-identical round-trip")

    # 2. encode src ---------------------------------------------------------------
    print("[2/4] encode src -> protobuf and verify")
    json_path = SRC / (GAME_TABLE[: -len(".data")] + ".json")
    if not json_path.exists():
        fail(f"missing source table {json_path}")
    rel = json_path.relative_to(SRC)
    model = fustsuit.load_json(json_path)
    data = fustsuit.encode(model)
    stage_path = STAGE / rel.with_suffix(".data")
    stage_path.parent.mkdir(parents=True, exist_ok=True)
    stage_path.write_bytes(data)
    new_model = fustsuit.decode(data)
    if new_model != model:
        fail(f"{rel} does not decode back to its JSON source")
    print(f"    OK: {GAME_TABLE} -> {len(data)} bytes (decodes back to JSON source)")

    # 3. pack ---------------------------------------------------------------------
    print("[3/4] pack")
    files = [f"{PAK_NAME}={stage_path}"]
    print(f"    mount: {PAK_MOUNT}")
    print(f"    entry: {PAK_NAME}")
    run([str(B1PAK), "pack", str(pak), PAK_MOUNT, *files], "packing failed")
    if not pak.exists() or pak.stat().st_size == 0:
        fail("pak was not created")

    # 4. check --------------------------------------------------------------------
    print("[4/4] verify pak contents")
    run([str(B1PAK), "check", str(pak), *files], "pak contents do not match the staged tables")

    # report ------------------------------------------------------------------------
    stage_bytes = stage_path
    print()
    print("=== diff: orig -> patched table ===")
    if new_model is not None:
        lines = fustsuit.diff(base, new_model)
        print("\n".join(lines) if lines else "(no differences)")
        target = fustsuit.find_suit(new_model, fustsuit.TARGET_SUIT_ID)
        print(f"\n大圣套 id={fustsuit.TARGET_SUIT_ID} {target.get('SuitName', '')} 现在的套装词条：")
        for info in target["SuitInfo"]:
            print(f"  - {fustsuit.describe(info)}")
    print()
    print("=== files ===")
    print(f"  orig/FUStSuitDesc.data   {len(orig_bytes)} bytes  sha256 {sha256(orig_bytes)}")
    if stage_bytes.exists():
        new_bytes = stage_bytes.read_bytes()
        print(f"  stage FUStSuitDesc.data  {len(new_bytes)} bytes  sha256 {sha256(new_bytes)}")
    pak_bytes = pak.read_bytes()
    print(f"  dist/{pak.name}  {len(pak_bytes)} bytes  sha256 {sha256(pak_bytes)}")

    shutil.rmtree(STAGE)
    print(f"\nBuilt: {pak}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
