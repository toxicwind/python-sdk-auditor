<div align="center">

# 🔬 python-sdk-auditor

**X-ray any Python package.** Full API maps, every comment & TODO harvested,
obfuscation scan, dependency webs — from source or straight off any PyPI mirror.

[![Python 3.8+](https://img.shields.io/badge/python-3.8%E2%80%933.12+-blue.svg)](https://www.python.org/downloads/)
[![stdlib only](https://img.shields.io/badge/deps-stdlib%20only-green.svg)](#)
[![License: MIT](https://img.shields.io/badge/license-MIT-black.svg)](#license)

</div>

---

## Why

`pip show` tells you a version. This tells you **everything**: every class, method,
signature, docstring, inline comment, TODO, and suspicious pattern — across an entire
package or an entire ecosystem — written to plain files with **no truncation**. Built for
auditing SDKs you have to trust but didn't write.

## Features

- 🗺️ **Full API maps** — every module, class (with bases + decorators), method
  (async-aware, full arg signatures), and top-level function, as Markdown + JSON
- 💬 **Comment & TODO harvest** — tokenizer-level extraction (AST drops comments; we don't)
- 🕵️ **Obfuscation scan** — base64/hex blobs, `exec`/`eval` chains, `marshal`/`zlib`
  packing, unicode escapes, non-ASCII text, URLs, IPs, leaked tokens/keys
- 🛡️ **Bulletproof parsing** — AST on Python 3.12; automatic **regex/tokenize fallback**
  for Python-2-era and 3.8–3.11 sources that break `ast.parse`
- 📦 **Ecosystem mode** — point it at any PEP-503 index (PyPI or a mirror), pull dozens of
  packages, extract, and audit in one shot
- 🧩 **Subprocess-isolated runner** — a crash auditing one package never kills the sweep
- 🪶 **Zero dependencies** — pure stdlib, Python 3.8+

## Quickstart

```bash
# audit a local package
python auditor/audit_engine.py ./requests ./reports

# pull + audit a whole ecosystem from PyPI (subprocess-isolated)
python run_audit.py ./work requests httpx aiohttp urllib3

# use a mirror index instead
python run_audit.py ./work flask --index https://your-mirror/simple
```

## Output

```
work/
├── pkgs/               # downloaded wheels/sdists + extracted trees + manifest.json
├── reports/
│   ├── API_AUDIT.md    # human-readable: every class/method/comment/flag
│   ├── api_map.json    # machine-readable: the whole map
│   └── SRC_*.txt       # full untruncated source of every audited file
└── run_results.json    # per-stage rc/timing/logs
```

## How the fallback works

`ast.parse` on Python 3.12 rejects Python-2 syntax (`except A, B:`, `print x`) and the
occasional malformed file shipped in sdists. When a file fails to parse, the auditor
records an `AST_PARSE_FAIL` flag and continues with **regex + tokenize-based extraction**
— you still get comments, flags, and the full source dump for that file. That's the
3.8/3.11-era compatibility path: nothing is ever silently skipped.

## Real-world findings (from a 44-package, 963-file ecosystem sweep)

- **Zero heavy obfuscation** in mainstream packages — the flags that matter are benign
  (`exec` in setup.py, compression utils)
- Ancient sdists still ship py2-only code that crashes naive AST tooling
- Committed IDE history folders (`.history/`) leak developer machine paths in sdists
- Metadata fields (`Home-page`, git remotes) reveal more about package provenance
  than the code does

## Compatibility

| Python | Status |
|---|---|
| 3.12 | primary target, fully tested |
| 3.11 / 3.10 / 3.9 | supported (stdlib-only, no 3.12-only syntax in the tools) |
| 3.8 | supported fallback |
| **Audited sources** | any version — py2 sources audited via regex/tokenize fallback |

## License

MIT — see [LICENSE](LICENSE).
