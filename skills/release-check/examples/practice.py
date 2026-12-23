"""Run a disposable, offline CLI example. No project files are read or changed."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

CHECKER = Path(__file__).resolve().parents[1] / "scripts" / "check.py"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("pass", "fail", "blocked", "stale"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="release-practice-") as tmp:
        root = Path(tmp)
        # Change the actual program to demonstrate a broken candidate.
        source = "import sys\nprint(sys.argv[1].upper())\n"
        if args.case == "fail":
            source = source.replace("upper", "lower")
        cli = root / "shout.py"
        cli.write_text(source, encoding="utf-8")
        identity = dict(scope="release", candidate=hashlib.sha256(cli.read_bytes()).hexdigest(),
                        run=root.name)
        plan = root / "plan.json"
        plan.write_text(json.dumps(dict(**identity, required={"cli": "command"})), encoding="utf-8")
        process = subprocess.run([sys.executable, cli, "hello"], cwd=root, capture_output=True,
                                 timeout=10, text=True)
        passed = process.returncode == 0 and process.stdout.strip() == "HELLO"
        print(f"shout hello | expected HELLO | observed {process.stdout.strip()}", flush=True)
        if args.case != "blocked":
            (root / "evidence-cli.txt").write_text(
                f"shout hello | expected HELLO | observed {process.stdout.strip()}",
                encoding="utf-8")
        if args.case == "stale":
            identity["run"] = "prior-attempt"
        status = dict(status="pass" if passed else "fail", fresh=True, exit_code=process.returncode)
        report = root / "report.json"
        report.write_text(json.dumps(dict(**identity, results={"cli": status})), encoding="utf-8")
        return subprocess.run([sys.executable, CHECKER, plan, report]).returncode


if __name__ == "__main__":
    sys.exit(main())
