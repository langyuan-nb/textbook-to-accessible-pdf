#!/usr/bin/env python3
"""Compare a tagged PDF or a web page with its LaTeX source: equations, list items, figures.

    python3 count_check.py output.pdf chapter.tex [more.tex ...]
        [--figure-command myincludegraphics]
    python3 count_check.py page.html chapter.tex

Pass the files that hold the text, not the ones that only define commands.
A PDF can pass a PDF/UA checker although a figure or an equation is missing.
This script catches that case. It compares numbers only. It cannot tell whether
an equation or a description is correct, so look at the pages as well.

Exit code: 0 = all counts agree, 1 = something differs, 2 = could not check.
Needs, for PDF files only: pip install pikepdf
"""
import argparse
import os
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import unquote

ENVS = r"equation|align|alignat|gather|multline|flalign|eqnarray|displaymath|math"
MATH = re.compile(
    r"\\begin\{((?:" + ENVS + r")\*?)\}.*?\\end\{\1\}"
    r"|\$\$.+?\$\$"
    r"|(?<!\\)\\\[.+?\\\]"
    r"|(?<!\\)\\\(.+?\\\)"
    r"|(?<!\\)\$(?:\\.|[^$\\])+\$",
    re.S,
)


def count_source(paths, figure_command):
    text = ""
    for path in paths:
        with open(path, encoding="utf-8") as f:
            text += f.read() + "\n"
    text = re.sub(r"(?<!\\)%.*", "", text)
    return {
        "equations": len(MATH.findall(text)),
        "list items": len(re.findall(r"\\item(?![A-Za-z])", text)),
        "figures": len(re.findall(r"\\" + re.escape(figure_command) + r"(?![A-Za-z])", text)),
    }


class Page(HTMLParser):
    """Counts MathML equations, list items and images in a web page."""

    def __init__(self, folder):
        super().__init__()
        self.folder, self.seen, self.problems = folder, Counter(), []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "math":
            self.seen["equations"] += 1
        elif tag == "li" and "footnote" not in (a.get("role") or "") and not (a.get("id") or "").startswith("fn"):
            self.seen["list items"] += 1
        elif tag == "img":
            self.seen["figures"] += 1
            n, src = self.seen["figures"], a.get("src") or ""
            if not (a.get("alt") or "").strip():
                self.problems.append(f"figure {n} has no description")
            if not re.match(r"(https?:)?//|data:", src) and not os.path.isfile(
                    os.path.join(self.folder, unquote(src.split("?")[0]))):
                self.problems.append(f"figure {n}: the file {src or '(none)'} is missing")


def count_html(path):
    page = Page(os.path.dirname(path) or ".")
    with open(path, encoding="utf-8") as f:
        page.feed(f.read())
    return page.seen, page.problems


def drawn_images(page):
    """Marked-content numbers (MCIDs) on a page that contain an image or imported graphic."""
    properties = page.get("/Resources", pikepdf.Dictionary()).get("/Properties", pikepdf.Dictionary())
    stack, found = [], set()
    for operands, operator in pikepdf.parse_content_stream(page):
        op = str(operator)
        if op == "BMC":
            stack.append(None)
        elif op == "BDC":
            p = operands[1]
            if isinstance(p, pikepdf.Name):
                p = properties.get(str(p), pikepdf.Dictionary())
            stack.append(int(p.MCID) if "/MCID" in p else None)
        elif op == "EMC" and stack:
            stack.pop()
        elif op in ("Do", "INLINE IMAGE"):
            found.update(n for n in stack if n is not None)
    return found


def count_pdf(path):
    global pikepdf
    import pikepdf

    with pikepdf.open(path) as pdf:
        if "/StructTreeRoot" not in pdf.Root:
            raise ValueError("this PDF has no tags")
        seen, problems = Counter(), []

        images = {}

        def has_image(node, page):
            """True if a tag, or a tag below it, contains an image or imported graphic."""
            if isinstance(node, pikepdf.Array):
                return any(has_image(child, page) for child in node)
            if isinstance(node, pikepdf.Dictionary):
                page = node.get("/Pg", page)
                if "/MCID" in node:
                    node = int(node.MCID)
                else:
                    return "/K" in node and has_image(node.K, page)
            if not isinstance(node, int) or page is None:
                return False
            if page.objgen not in images:
                images[page.objgen] = drawn_images(page)
            return node in images[page.objgen]

        def names(node, found):
            """All tag names below a node."""
            if isinstance(node, pikepdf.Array):
                for child in node:
                    names(child, found)
            elif isinstance(node, pikepdf.Dictionary):
                if "/S" in node:
                    found.add(str(node.S).lstrip("/"))
                if "/K" in node:
                    names(node.K, found)
            return found

        def walk(node):
            if isinstance(node, pikepdf.Array):
                for child in node:
                    walk(child)
                return
            if not isinstance(node, pikepdf.Dictionary):
                return
            tag = str(node.get("/S", "")).lstrip("/")
            if tag == "Formula":
                seen["equations"] += 1
                if "/AF" not in node and "math" not in names(node.get("/K", pikepdf.Array()), set()):
                    problems.append(f"equation {seen['equations']} has no MathML")
            elif tag in ("LI", "item"):  # LaTeX calls its list items "item"
                seen["list items"] += 1
            elif tag == "Figure":
                seen["figures"] += 1
                if not str(node.get("/Alt", "")).strip():
                    problems.append(f"figure {seen['figures']} has no description")
                if not has_image(node, None):
                    problems.append(f"figure {seen['figures']} has a tag but no image inside it "
                                    "(missing file? drawings made in LaTeX also show up here)")
            if "/K" in node:
                walk(node.K)

        walk(pdf.Root.StructTreeRoot.get("/K", pikepdf.Array()))
        return seen, problems


def main():
    p = argparse.ArgumentParser(description="Compare a tagged PDF or a web page with its LaTeX source.")
    p.add_argument("output", help="PDF or HTML file")
    p.add_argument("tex", nargs="+")
    p.add_argument("--figure-command", default="includegraphics",
                   help="command that inserts a figure (default: includegraphics)")
    a = p.parse_args()
    try:
        source = count_source(a.tex, a.figure_command.lstrip("\\"))
        is_html = a.output.lower().endswith((".html", ".htm", ".xhtml"))
        seen, problems = (count_html if is_html else count_pdf)(a.output)
    except ImportError:
        print("Could not check: run  pip install pikepdf  first", file=sys.stderr)
        return 2
    except Exception as e:  # unreadable, damaged or untagged file
        print("Could not check:", e, file=sys.stderr)
        return 2
    ok = not problems
    for what, n in source.items():
        same = n == seen[what]
        ok = ok and same
        print(f"{'ok ' if same else 'DIFFERENT'} {what}: {n} in the source, {seen[what]} in the {'page' if is_html else 'PDF'}")
    for line in problems:
        print("PROBLEM", line)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
