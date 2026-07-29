#!/usr/bin/env python3
"""run_audit — helper that orchestrates fetch + audit as isolated subprocesses.

Each stage runs in its own subprocess so a crash in one package never takes
down the sweep. Python 3.8+ (stdlib only).

Usage:
    python run_audit.py WORK_DIR NAME [NAME ...] [--index URL]
"""
import os, sys, json, subprocess, time

HERE = os.path.dirname(os.path.abspath(__file__))

def sh(cmd, timeout=300):
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return {"rc": p.returncode, "secs": round(time.time() - t0, 1),
            "out": p.stdout[-2000:], "err": p.stderr[-2000:]}

def main():
    args = sys.argv[1:]
    work = os.path.abspath(args.pop(0))
    index = "https://pypi.org/simple"
    if "--index" in args:
        i = args.index("--index"); index = args[i + 1]; del args[i:i + 2]
    names = args
    os.makedirs(work, exist_ok=True)
    results = {}

    print("[1/2] fetch", len(names), "packages from", index)
    results["fetch"] = sh([sys.executable, os.path.join(HERE, "fetch_pkgs.py"),
                           os.path.join(work, "pkgs"), "--index", index] + names, timeout=1800)
    print(results["fetch"]["out"][-800:])

    ex = os.path.join(work, "pkgs", "extracted")
    print("[2/2] audit extracted trees")
    results["audit"] = sh([sys.executable, os.path.join(HERE, "audit_engine.py"),
                           ex, os.path.join(work, "reports")], timeout=1800)
    print(results["audit"]["out"][-400:])

    with open(os.path.join(work, "run_results.json"), "w") as fh:
        json.dump(results, fh, indent=1)
    fails = [k for k, v in results.items() if v["rc"] != 0]
    print("DONE", "stages failed: " + ",".join(fails) if fails else "all stages ok")

if __name__ == "__main__":
    main()
