"""Check every recorded build on the current branch, including untagged prototypes."""
import argparse
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orig", type=Path, default=ROOT / "orig")
    parser.add_argument("--tags", action="store_true", help="Require local version tags")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    history = git("rev-list", "--reverse", "--topo-order", "HEAD",
                  "--", "build-lock.json").decode().splitlines()
    versions = []
    latest = None
    for rev in history:
        spec = json.loads(git("show", f"{rev}:build-lock.json"))
        label = spec["revision"]
        if label == latest:
            continue
        latest = label
        if spec["kind"] == "release":
            output = spec["output"]
            versions.append(f"{output['sha256']}  {label}/{output['name']}")
            if args.tags and git("rev-parse", "--verify", f"refs/tags/{label}^{{commit}}").decode().strip() != rev:
                raise SystemExit(f"Wrong tag for {label}")
        with tempfile.TemporaryDirectory(prefix="check-dasheng-") as path:
            with ZipFile(io.BytesIO(git("archive", "--format=zip", rev))) as archive:
                archive.extractall(path)
            proc = subprocess.run([sys.executable, "-I", "-B", "rebuild.py", "--orig",
                                   args.orig.resolve(), "--check"], cwd=path, capture_output=True)
        if proc.returncode:
            sys.stdout.buffer.write(proc.stdout)
            sys.stderr.buffer.write(proc.stderr)
            raise SystemExit(f"Failed: {label} at {rev}")
        print(rev[:9], proc.stdout.decode("utf-8", errors="replace").splitlines()[-1], flush=True)
    expected = (ROOT / "releases.sha256").read_text().splitlines()
    if not versions or versions != expected:
        raise SystemExit("Version history is missing or out of order. Use a complete Git clone.")
    print(f"PASS {len(versions)} releases")


if __name__ == "__main__":
    main()
