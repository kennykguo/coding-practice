"""Compile or test isolated RTL practice modules with Icarus/cocotb."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
PROBLEMS = json.loads((ROOT / "problems.json").read_text())["problems"]


def run(problem, source=None, syntax_only=False):
    source = Path(source).resolve() if source else ROOT / problem["starter"]
    if not source.is_file():
        raise FileNotFoundError(source)
    for parameters in problem.get("configurations", [{}]):
        with tempfile.TemporaryDirectory(prefix="rtl-practice-") as folder:
            build = Path(folder)
            if syntax_only:
                overrides = [f"-Ptop_module.{key}={value}" for key, value in parameters.items()]
                subprocess.run(["iverilog", "-g2012", "-s", "top_module", *overrides,
                                "-o", str(build / "sim.vvp"), str(source)], check=True)
            else:
                try:
                    from cocotb_tools.runner import get_runner
                except ImportError as exc:
                    raise RuntimeError("Install the refresher's requirements.txt first.") from exc
                runner = get_runner("icarus")
                runner.build(sources=[source], hdl_toplevel="top_module", build_dir=build,
                             parameters=parameters, timescale=("1ns", "1ps"), always=True)
                result = build / "results.xml"
                runner.test(hdl_toplevel="top_module",
                            test_module=problem.get("test_module", "test_practice"),
                            test_dir=ROOT / "tests", build_dir=build,
                            extra_env={"PRACTICE_ID": problem["id"],
                                       "PRACTICE_PARAMS": json.dumps(parameters)},
                            results_xml=result)
                tree = ET.parse(result)
                cases = tree.findall(".//testcase")
                if (not cases or tree.findall(".//failure") or tree.findall(".//error")
                        or tree.findall(".//skipped")):
                    raise RuntimeError("Behavioral checks failed; see the first assertion above.")
        label = "syntax" if syntax_only else "behavior"
        config = f" {parameters}" if parameters else ""
        print(f"PASS ({label}): {problem['id']} — {problem['title']}{config}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", nargs="?", help="ID 01–13 or a key from --list")
    parser.add_argument("--list", action="store_true", help="show the focused set")
    parser.add_argument("--all", action="store_true", help="check every starter")
    parser.add_argument("--designs", action="store_true", help="check design exercises 09–13")
    parser.add_argument("--syntax-only", action="store_true", help="compile without simulation")
    parser.add_argument("--source", type=Path, help="use another solution file for one problem")
    args = parser.parse_args()
    if args.list:
        for p in PROBLEMS:
            print(f"{p['id']}  {p['key']:<12} {p['title']}")
        return
    if args.all and args.designs:
        parser.error("choose --all or --designs")
    if (args.all or args.designs) and (args.problem or args.source):
        parser.error("use a group without a problem or --source")
    if args.designs:
        selected = [p for p in PROBLEMS if p.get("kind") == "local_design"]
    elif args.all:
        selected = PROBLEMS
    elif args.problem:
        selected = [p for p in PROBLEMS if args.problem in (p["id"], p["key"], str(int(p["id"])))]
        if not selected:
            parser.error("unknown problem; use --list")
    else:
        parser.error("choose a problem, --designs, --all, or --list")
    if not shutil.which("iverilog") or not shutil.which("vvp"):
        parser.error("Icarus Verilog (iverilog and vvp) must be on PATH")
    failures = []
    for p in selected:
        try:
            run(p, args.source, args.syntax_only)
        except (RuntimeError, subprocess.CalledProcessError, FileNotFoundError) as exc:
            print(f"FAIL: {p['id']} — {exc}", flush=True)
            failures.append(p["id"])
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
