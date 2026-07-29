#!/usr/bin/env python3
"""fetch_pkgs — pull packages from any PEP-503 simple index (PyPI or mirror), extract archives.

Usage:
    python fetch_pkgs.py OUT_DIR NAME [NAME ...]
    python fetch_pkgs.py OUT_DIR --targets targets.txt [--index https://pypi.org/simple]

Python 3.8+ (stdlib only).
"""
import os, re, sys, gzip, json, tarfile, zipfile
import urllib.request, urllib.parse

def get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "sdk-auditor/1.0", "Accept-Encoding": "gzip"})
    resp = urllib.request.urlopen(req, timeout=timeout)
    data = resp.read()
    if resp.headers.get("Content-Encoding") == "gzip" or data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return data

def fetch(outdir, names, index):
    host = re.match(r"(https?://[^/]+)", index).group(1)
    os.makedirs(outdir, exist_ok=True)
    exdir = os.path.join(outdir, "extracted")
    os.makedirs(exdir, exist_ok=True)
    manifest = {}
    for name in names:
        try:
            html = get("%s/%s/" % (index.rstrip("/"), name)).decode("utf-8", "replace")
            links = re.findall(r'href="([^"]+)"', html)
            files = [l for l in links if re.search(r"\.(whl|tar\.gz|zip)(#|$)", l)]
            picked = [f for f in files if f.endswith(".whl")] or files
            if not picked:
                manifest[name] = {"error": "no files"}; continue
            url = urllib.parse.urljoin(host, picked[-1].split("#")[0])
            fn = url.split("/")[-1]
            data = get(url, 60)
            path = os.path.join(outdir, fn)
            with open(path, "wb") as fh: fh.write(data)
            dest = os.path.join(exdir, re.sub(r"\.(whl|tar\.gz|zip)$", "", fn))
            os.makedirs(dest, exist_ok=True)
            if fn.endswith((".whl", ".zip")):
                with zipfile.ZipFile(path) as z: z.extractall(dest)
            else:
                with tarfile.open(path) as t: t.extractall(dest, filter="data")
            manifest[name] = {"file": fn, "bytes": len(data), "extracted": dest}
            print("OK %s -> %s (%d B)" % (name, fn, len(data)))
        except Exception as e:
            manifest[name] = {"error": str(e)[:120]}
            print("FAIL %s: %s" % (name, str(e)[:80]))
    with open(os.path.join(outdir, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    ok = sum(1 for v in manifest.values() if "extracted" in v)
    print("%d/%d extracted" % (ok, len(names)))

if __name__ == "__main__":
    args = sys.argv[1:]
    outdir = args.pop(0)
    index = "https://pypi.org/simple"
    if "--index" in args:
        i = args.index("--index"); index = args[i + 1]; del args[i:i + 2]
    if "--targets" in args:
        i = args.index("--targets")
        names = [l.strip() for l in open(args[i + 1]) if l.strip() and not l.startswith("#")]
        del args[i:i + 2]
    else:
        names = args
    fetch(outdir, names, index)
