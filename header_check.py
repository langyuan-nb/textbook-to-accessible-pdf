#!/usr/bin/env python3
"""Look for table headers that were tagged as ordinary cells.

    pip install pikepdf
    python3 header_check.py file.pdf

Reports two things that a PDF/UA checker can let through:
  - a table without any header cell
  - a header that spans several columns, followed by a row without headers
    (often the second header row, which was forgotten)
It looks only at tags, so a report means "look here", not "this is wrong".
Exit code: 0 nothing found, 1 something to look at, 2 the file cannot be checked.
"""
import sys
import pikepdf
from pikepdf import Array, Dictionary

def kids(n):
    k = n.get("/K")
    return [] if k is None else list(k) if isinstance(k, Array) else [k]

def main(path):
    try:
        pdf = pikepdf.open(path)
    except Exception as e:
        print(f"cannot open {path}: {e}"); return 2
    root = pdf.Root.get("/StructTreeRoot")
    if root is None:
        print("this PDF has no tags"); return 2
    roles, classes = root.get("/RoleMap") or {}, root.get("/ClassMap") or {}
    pages = {p.objgen: i for i, p in enumerate(pdf.pages, 1)}

    def kind(n):
        s, seen = str(n.get("/S", "")), set()
        while s not in ("/Table", "/TR", "/TH", "/TD") and s in roles and s not in seen:
            seen.add(s); s = str(roles[s])
        return s

    def span(n):
        found = []
        for key in ("/A", "/C"):
            v = n.get(key)
            for x in ([] if v is None else list(v) if isinstance(v, Array) else [v]):
                if key == "/C":
                    x = classes.get(str(x)) if isinstance(x, pikepdf.Name) else None
                for d in (list(x) if isinstance(x, Array) else [x]):
                    if isinstance(d, Dictionary) and "/ColSpan" in d:
                        found.append(int(d["/ColSpan"]))
        return found[0] if found else 1

    def page(n):
        todo = [n]
        while todo:
            x = todo.pop(0)
            if isinstance(x, Dictionary):
                if "/Pg" in x: return pages.get(x["/Pg"].objgen, "?")
                todo += kids(x)
        return "?"

    def rows(n):
        out = []
        for k in kids(n):
            if isinstance(k, Dictionary) and "/S" in k:
                if kind(k) == "/TR":
                    out.append([c for c in kids(k) if isinstance(c, Dictionary) and kind(c) in ("/TH", "/TD")])
                elif kind(k) != "/Table":
                    out += rows(k)
        return out

    tables, todo = [], [root]
    while todo:
        n = todo.pop(0)
        if "/S" in n and kind(n) == "/Table": tables.append(n)
        todo = [k for k in kids(n) if isinstance(k, Dictionary)] + todo
    bad = 0
    for i, t in enumerate(tables, 1):
        rs = rows(t); head = [[kind(c) == "/TH" for c in r] for r in rs]; msg = []
        if not any(any(h) for h in head):
            msg.append("no header cells")
        for j in range(len(rs) - 1):
            wide = [span(c) for c in rs[j] if kind(c) == "/TH" and span(c) > 1]
            if wide and rs[j + 1] and not any(head[j + 1]):
                msg.append(f"row {j+1} has a header over {max(wide)} columns, but row {j+2} has no header cells")
        for m in msg: print(f"table {i}, page {page(t)}: {m}")
        bad += bool(msg)
    print(f"{len(tables)} tables checked, {bad} to look at")
    return 1 if bad else 0

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
