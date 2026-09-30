<div align="right">

[![CI](https://github.com/toxicwind/python-sdk-auditor/actions/workflows/self-test.yml/badge.svg?style=for-the-badge)](https://github.com/toxicwind/python-sdk-auditor/actions/workflows/self-test.yml)
[![python](https://img.shields.io/badge/python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![stdlib-only](https://img.shields.io/badge/deps-stdlib_only-4CAF50?style=for-the-badge)](https://docs.python.org/3/library/)
[![license](https://img.shields.io/badge/license-MIT-212121?style=for-the-badge)](LICENSE)

</div>

# python-sdk-auditor

**Supply-chain transparency for Python packages.** Know what you're importing before you `pip install` it into production.

> **License:** MIT — see [LICENSE](LICENSE). **Security:** the auditor reads source, never runs it — target code is parsed, never imported or executed.

---

## ✨ Why care

| You get | Because |
|---|---|
| 🗺️ **API cartography** | every module, class, method, and signature mapped to Markdown + JSON — the full API surface in one read |
| 📝 **Comment harvest** | tokenizer-level comment & docstring extraction (AST drops comments; this doesn't) — TODOs, FIXMEs, HACKs included |
| 🕵️ **Obfuscation radar** | pattern scan flags base64/hex blobs, `exec`/`eval`, `marshal`/`zlib` packing, secret-shaped tokens, hard-coded IPs and URLs |
| 🛡️ **Legacy-proof parsing** | AST first, automatic tokenizer/regex fallback — py2-era and malformed sources still get audited, flagged `AST_PARSE_FAIL` |
| 🌐 **Ecosystem mode** | sweep whole PyPI mirrors or internal indexes in one run, from any PEP-503 simple index |
| 💥 **Crash isolation** | fetch and audit run as isolated subprocesses — one bad package never kills the batch |

---

## 🧭 How it works

```mermaid
flowchart LR
    I[PEP-503 simple index] --> F["fetch_pkgs.py<br/>pull wheels/sdists<br/>extract archives"]
    F --> P["pkgs/<br/>extracted trees"]
    P --> A["audit_engine.py<br/>AST + tokenizer<br/>pattern scan"]
    A --> R["reports/<br/>API_AUDIT.md<br/>api_map.json<br/>SRC_*.txt"]
    O["run_audit.py<br/>orchestrator"] -.->|"subprocess-isolated"| F
    O -.-> A
    O --> J["run_results.json<br/>per-stage timing & logs"]
```

Two entry points, one pipeline: `fetch_pkgs.py` pulls from any PEP-503 simple index (PyPI by default, private mirror via `--index`); `audit_engine.py` walks the extracted trees. `run_audit.py` runs both stages as isolated subprocesses and records per-stage timing and logs in `run_results.json`.

---

## 🚀 Quick start

```bash
# audit a local package tree → reports/
python auditor/audit_engine.py ./my-package ./reports

# fetch from PyPI + audit, subprocess-isolated → ./work
python run_audit.py ./work requests httpx aiohttp

# use a private mirror index
python run_audit.py ./work flask --index https://your-mirror/simple
```

Output layout:

```
work/
├── pkgs/               # downloaded wheels/sdists + extracted trees
├── reports/
│   ├── API_AUDIT.md    # human-readable reference
│   ├── api_map.json    # machine-readable map
│   └── SRC_*.txt       # full source of every audited file
└── run_results.json    # per-stage timing & logs
```

---

## 🏗️ Architecture

```
auditor/
├── audit_engine.py     # AST map + tokenizer comment harvest + pattern scan
├── fetch_pkgs.py       # PEP-503 simple-index fetch + archive extraction
run_audit.py            # orchestrator: fetch → audit, isolated subprocesses
targets.example.txt     # one package per line (batch input)
.github/workflows/
└── self-test.yml       # CI: the auditor audits itself on 3.8–3.12
```

`audit_engine.py` never imports or executes the audited code. It parses source with `ast`, harvests comments with `tokenize`, and falls back to regex on malformed input. Findings land in per-file `flags`: parse failures, suspicious blobs, packers, secret-shaped tokens, network indicators.

## ⚙️ Configuration

No config file. Everything is flags and files:

| Input | Purpose |
|---|---|
| `python run_audit.py WORK_DIR NAME [NAME ...] [--index URL]` | orchestrated sweep |
| `python fetch_pkgs.py OUT_DIR --targets targets.txt [--index URL]` | batch fetch from a package list |
| `--index URL` | PEP-503 simple index (default `https://pypi.org/simple`) |

## 🛠️ Dev & contributing

The repo dogfoods: CI runs the auditor on its own tree and fails unless `API_AUDIT.md` is produced.

```bash
python auditor/audit_engine.py auditor /tmp/selftest   # the same command CI runs
test -s /tmp/selftest/API_AUDIT.md && echo SELF-TEST-OK
```

- Python 3.8+ (stdlib only) — CI matrix covers 3.8, 3.10, 3.11, 3.12
- Audited sources can be any version — legacy sources take the regex fallback path
- PRs against `main`; the self-test must stay green

## ⚖️ License & security

- **License:** MIT — see [LICENSE](LICENSE). Copyright (c) 2026 toxicwind.
- **Security:** read-only analysis by construction — audited code is parsed, never imported or executed. Network calls only to the configured simple index for package fetches. Nothing here reads or writes credentials.
