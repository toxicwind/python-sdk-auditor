#!/usr/bin/env python3
"""Full API auditor: AST map + comment/TODO harvest + obfuscation scan. No truncation."""
import ast, io, os, re, sys, tokenize, json

def audit_file(path):
    src = open(path, encoding="utf-8", errors="replace").read()
    out = {"file": path, "lines": src.count("\n") + 1, "bytes": len(src.encode()),
           "imports": [], "classes": [], "functions": [], "comments": [], "flags": []}
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        out["flags"].append({"pattern": "AST_PARSE_FAIL", "count": 1,
                             "samples": [f"{e.msg} (line {e.lineno}) — likely py2 or invalid; regex audit only"]})
        tree = ast.Module(body=[], type_ignores=[])
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.Import):
                out["imports"] += [a.name for a in node.names]
            else:
                out["imports"].append(f"from {node.module} import {','.join(a.name for a in node.names)}")
        elif isinstance(node, ast.ClassDef):
            methods = []
            for b in node.body:
                if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    methods.append({"name": b.name, "args": ast.unparse(b.args),
                                    "doc": ast.get_docstring(b) or "", "lineno": b.lineno,
                                    "async": isinstance(b, ast.AsyncFunctionDef),
                                    "decorators": [ast.unparse(d) for d in b.decorator_list]})
            out["classes"].append({"name": node.name, "lineno": node.lineno,
                                   "bases": [ast.unparse(b) for b in node.bases],
                                   "doc": ast.get_docstring(node) or "", "methods": methods})
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out["functions"].append({"name": node.name, "args": ast.unparse(node.args),
                                     "doc": ast.get_docstring(node) or "", "lineno": node.lineno,
                                     "async": isinstance(node, ast.AsyncFunctionDef)})
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT:
                out["comments"].append({"line": tok.start[0], "text": tok.string})
    except (tokenize.TokenError, IndentationError, SyntaxError):
        out["comments"] = [{"line": m.start(), "text": m.group(0)} for m in re.finditer(r"#[^\n]*", src)]
    pats = {
        "base64_blob": r"[A-Za-z0-9+/]{200,}={0,2}",
        "hex_blob": r"\b[0-9a-fA-F]{128,}\b",
        "exec_eval": r"\b(exec|eval)\s*\(",
        "marshal_zlib": r"\b(marshal|zlib|bz2|lzma)\b",
        "unicode_escape": r"\\u[0-9a-fA-F]{4}",
        "chinese_text": r"[一-鿿]+",
        "url": r"https?://[^\s'\"]+",
        "ip_addr": r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
        "todo_fixme": r"(TODO|FIXME|XXX|HACK|WARN|DEPRECATED)",
        "token_key": r"(token|apikey|api_key|secret|password|bearer)",
    }
    for name, pat in pats.items():
        matches = re.findall(pat, src, re.IGNORECASE)
        if matches:
            uniq = sorted(set(m if isinstance(m, str) else m[0] for m in matches))[:50]
            out["flags"].append({"pattern": name, "count": len(matches), "samples": uniq})
    return out, src

def main(root, report_dir):
    os.makedirs(report_dir, exist_ok=True)
    full = {}
    for dirpath, _, files in os.walk(root):
        for f in sorted(files):
            if f.endswith(".py"):
                p = os.path.join(dirpath, f)
                a, src = audit_file(p)
                rel = os.path.relpath(p, root)
                full[rel] = a
                with open(os.path.join(report_dir, f"SRC_{rel.replace('/', '_')}.txt"), "w", encoding="utf-8") as fh:
                    fh.write(src)
    with open(os.path.join(report_dir, "api_map.json"), "w", encoding="utf-8") as fh:
        json.dump(full, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(report_dir, "API_AUDIT.md"), "w", encoding="utf-8") as fh:
        for rel, a in full.items():
            fh.write(f"# {rel} ({a['lines']} lines, {a['bytes']} bytes)\n\n")
            fh.write("## imports\n" + "\n".join(f"- {i}" for i in a["imports"]) + "\n\n")
            for c in a["classes"]:
                fh.write(f"## class {c['name']} (line {c['lineno']}) bases={c['bases']}\n{c['doc']}\n")
                for m in c["methods"]:
                    fh.write(f"### {'async ' if m['async'] else ''}def {m['name']}({m['args']}) line {m['lineno']} decorators={m['decorators']}\n{m['doc']}\n\n")
            for f_ in a["functions"]:
                fh.write(f"## {'async ' if f_['async'] else ''}def {f_['name']}({f_['args']}) line {f_['lineno']}\n{f_['doc']}\n\n")
            fh.write("## comments (all)\n")
            for c in a["comments"]:
                fh.write(f"- L{c['line']}: {c['text']}\n")
            fh.write("\n## flags\n")
            for fl in a["flags"]:
                fh.write(f"- **{fl['pattern']}** x{fl['count']}: {', '.join(str(s)[:120] for s in fl['samples'][:10])}\n")
            fh.write("\n---\n\n")
    print(f"audited {len(full)} py files -> {report_dir}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
