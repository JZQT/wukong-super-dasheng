"""Recreate a historical build using only local game tables and Python 3.10+."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PATCHES = {
    "fustsuit": "NoneRuntime/FUStSuitDesc",
    "equipattr": "Runtime/EquipAttrDesc",
    "equipdesc": "Runtime/EquipDesc",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def validate_inputs(source, spec):
    result = {}
    errors = []
    for name, digest in spec["inputs"].items():
        if not re.fullmatch(r"[\w-]+\.(data|locres)", name):
            raise ValueError(f"Invalid input name: {name}")
        path = source / name
        if not path.is_file():
            errors.append(f"Missing: {name}")
            continue
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            errors.append(f"Wrong game data version: {name}")
        result[name] = data
    if errors:
        raise SystemExit("\n".join(errors))
    return result


def build(work, inputs, pak_name, check):
    scripts = work / "scripts"
    scripts.mkdir()
    for path in (ROOT / "scripts").glob("*.py"):
        shutil.copyfile(path, scripts / path.name)
    shutil.copyfile(ROOT / "mod.json", work / "mod.json")
    (work / "orig").mkdir()
    for name, data in inputs.items():
        (work / "orig" / name).write_bytes(data)

    def run(script, *args):
        subprocess.run([sys.executable, "-I", "-B", scripts / script, *args],
                       cwd=work, check=True)

    for module, table in PATCHES.items():
        if not (scripts / (module + ".py")).exists():
            continue
        src = work / "src/b1/Content/00Main/PBTable" / (table + ".json")
        src.parent.mkdir(parents=True, exist_ok=True)
        run(module + ".py", "patch", work / "orig" / (src.stem + ".data"), src)
    run("build.py")
    if check:
        for verifier in ("verify_v210.py", "verify_v29.py"):
            if (scripts / verifier).is_file():
                run(verifier)
                break
    return (work / "dist" / pak_name).read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orig", type=Path, default=ROOT / "orig",
                        help="Directory with the original, unmodified game tables")
    parser.add_argument("--check", action="store_true",
                        help="Run historical checks and compare bytes without saving the pak")
    args = parser.parse_args()
    spec = read_json(ROOT / "build-lock.json")
    name = read_json(ROOT / "mod.json")["pakName"] + ".pak"
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.pak", name):
        raise SystemExit("Invalid pakName")
    inputs = validate_inputs(args.orig, spec)
    with tempfile.TemporaryDirectory(prefix="dasheng-") as tmp:
        data = build(Path(tmp), inputs, name, args.check)
    digest = hashlib.sha256(data).hexdigest()
    actual = {"name": name, "bytes": len(data), "sha256": digest}
    if args.check:
        if actual != spec["output"]:
            raise SystemExit(f"Build mismatch: {actual}")
        print("PASS", spec["revision"], name, len(data), digest)
    else:
        dest = ROOT / "dist" / name
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(data)
        print("Built", dest, digest)


if __name__ == "__main__":
    main()
