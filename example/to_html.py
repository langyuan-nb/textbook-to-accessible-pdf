#!/usr/bin/env python3
"""Turn section.tex into an accessible web page, section.html, with Pandoc.

Run it in this folder after compiling main.tex, because the numbers come from
main.aux:

    pdftocairo -svg figure.pdf figure.svg
    python3 to_html.py

Needs Pandoc (we used 3.9). It is written for this section. For another text,
change the settings below and the list of link commands, then read the result.
"""
import html
import re
import subprocess
import sys

SECTION = "1.3"
TITLE = "Absolute value and bounded functions"
FIGURE_NUMBER = "1.1"
LINKS = {  # link commands in the source -> word shown before the number
    "propref": "Proposition", "thmref": "Theorem", "corref": "Corollary",
    "defnref": "Definition", "exampleref": "Example",
    "exerciseref": "Exercise", "figureref": "Figure",
}
CSS = """
body{margin:0;background:#fff;color:#10223a;font:19px/1.65 Georgia,"Times New Roman",serif}
main,footer{max-width:44rem;margin:auto;padding:24px 18px}
h1,h2{font-family:Arial,sans-serif;line-height:1.2}
a{color:#0c5a8a}
.scroll{display:block;overflow-x:auto;overflow-y:hidden;padding:4px 0}
.numbered{display:flex;align-items:center;gap:12px}
.numbered .scroll{flex:1;min-width:0}
.prop,.cor,.defn{background:#e4f3fc;padding:10px 20px;border-radius:8px;margin:1.3em 0}
figure{margin:2em 0}
figure img{width:100%;max-width:520px;display:block;margin:auto}
ol[type=i]>li::marker{content:"(" counter(list-item,lower-roman) ") "}
ol[type=a]>li::marker{content:counter(list-item,lower-alpha) ") "}
:focus-visible{outline:3px solid #b04a00;outline-offset:2px}
footer{border-top:1px solid #9db0c2;font-size:16px}
"""
CREDIT = """Adapted from Jiří Lebl, <cite>Basic Analysis I: Introduction to Real Analysis</cite>,
Section 1.3, <a href="https://www.jirka.org/ra/">jirka.org/ra</a>. The original is licensed under
<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>, and this version is shared
under the same licence. Langyuan changed the layout, converted the equations to MathML, turned links to
other sections into plain text, and may have changed the numbering. The author has not reviewed or
endorsed this version."""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def labels(aux):
    """Label -> printed number, as LaTeX wrote it."""
    found = {}
    for name, number in re.findall(r"\\newlabel\{([^@}]*)\}\{\{(.*?)\}\{", aux):
        found[name] = re.sub(r"[{}]|\\[a-z]+ ?", "", number)
    return found


def prepare(tex, number):
    """Rewrite what Pandoc would drop: link text, list labels, equation numbers."""
    def link(word):
        return lambda m: rf"\href{{#{m[1]}}}{{{word.format(number[m[1]])}}}"

    for command, word in LINKS.items():
        tex = re.sub(rf"\\{command}\{{([^}}]*)\}}", link(word + " {}"), tex)
    tex = re.sub(r"\\eqref\{([^}]*)\}", link("({})"), tex)
    tex = re.sub(r"\\ref\{([^}]*)\}", link("{}"), tex)
    tex = tex.replace(r"\setenum{(\roman{enumi})}\begin{enumerate}", r"\begin{enumerate}[(i)]")
    tex = tex.replace(r"\setenum{\alph{enumi})}\begin{enumerate}", r"\begin{enumerate}[a)]")

    def equation(m):
        label = re.search(r"\\label\{([^}]*)\}", m[1])
        if not label:
            sys.exit("A numbered equation has no label, so its number cannot be looked up.")
        body = m[1].replace(label[0], "")
        return (f"\n\nEQSTART{label[1]}EQMID{number[label[1]]}EQEND\n\n"
                rf"\begin{{equation*}}{body}\end{{equation*}}")

    return re.sub(r"\\begin\{equation\}(.*?)\\end\{equation\}", equation, tex, flags=re.S)


def tidy(page, alt):
    """Put back numbers and the figure description, and make long equations scroll."""
    page = re.sub(r"<strong>([A-Z][a-z]+) (\d+)</strong>", rf"<strong>\1 {SECTION}.\2</strong>", page)
    page = re.sub(
        r"<p>(?:<em>)?EQSTART(.*?)EQMID(.*?)EQEND(?:</em>)?</p>\s*<p>(?:<em>)?(<math.*?</math>)(?:</em>)?",
        r'<p class="numbered" id="\1">\3<span>(\2)</span></p><p>', page, flags=re.S)
    page = re.sub(r"<p>\s*(?:</em>)?\s*</p>", "", page).replace("<em></em>", "")
    # Pandoc has no description for the figure, so write the author's text here
    page = re.sub(r'<img src="figure.svg"[^>]*>',
                  lambda m: f'<img src="figure.svg" alt="{html.escape(alt, quote=True)}">', page)
    # Pandoc writes the figure's id twice: on the figure and in its caption
    page = re.sub(r'<span id="([^"]*)"\s*data-label="\1"></span>(?=</figcaption>)', "", page)
    page = page.replace("<figcaption>", f"<figcaption>Figure {FIGURE_NUMBER}: ", 1)
    page = page.replace(f">{TITLE}</h1>", f">{SECTION} {TITLE}</h1>")
    page = page.replace(">Exercises</h2>", f">{SECTION}.1 Exercises</h2>")
    return re.sub(r'<math display="block".*?</math>',
                  lambda m: f'<span class="scroll" tabindex="0">{m[0]}</span>', page, flags=re.S)


def check(page):
    """Stop if a link, an id, a figure description or a leftover marker is wrong."""
    ids = re.findall(r'\sid="([^"]*)"', page)
    problems = [f"id used twice: {i}" for i in sorted(set(ids)) if ids.count(i) > 1]
    problems += [f"link without target: {h}" for h in re.findall(r'href="#([^"]*)"', page) if h not in ids]
    problems += ["image without a description" for i in re.findall(r"<img[^>]*>", page) if not re.search(r'alt="[^"]', i)]
    problems += [f"marker left in the page: {w}" for w in re.findall(r"EQSTART|EQMID|EQEND", page)]
    if problems:
        sys.exit("\n".join(problems))


def main():
    tex = re.sub(r"(?<!\\)%.*", "", read("section.tex"))
    figure = re.search(r"\\myincludegraphics\{[^}]*\}\{\s*(.*?)\}\s*\\caption", tex, re.S)
    alt = re.sub(r"\s+", " ", figure[1])
    tex = tex.replace(figure[0], r"\includegraphics{figure.svg}\caption")
    # Pandoc needs the maths and theorem commands, but not the ones replaced here
    skip = r"\\newcommand\{\\(?:\w+ref|linkto|setenum|myincludegraphics)\}"
    macros = "".join(line for line in read("macros.tex").splitlines(True) if not re.match(skip, line))
    source = ("\\documentclass{book}\n\\usepackage{amsthm}\n" + macros
              + "\\begin{document}\n" + prepare(tex, labels(read("main.aux"))) + "\\end{document}\n")
    pandoc = subprocess.run(["pandoc", "-f", "latex", "-t", "html5", "--mathml"],
                            input=source, capture_output=True, text=True, encoding="utf-8")
    if pandoc.returncode or pandoc.stderr:
        print(pandoc.stderr, file=sys.stderr)
    if pandoc.returncode:
        sys.exit(1)
    page = tidy(pandoc.stdout, alt)
    check(page)
    with open("section.html", "w", encoding="utf-8") as f:
        f.write(f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                f'<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                f"<title>{SECTION} {TITLE}</title>\n<style>{CSS}</style>\n</head>\n<body>\n<main>\n"
                f"{page}</main>\n<footer>{CREDIT}</footer>\n</body>\n</html>\n")
    print("Wrote section.html")


if __name__ == "__main__":
    main()
