# From a LaTeX textbook to an accessible PDF and web page

A worked example. We took one section of a real, openly licensed analysis textbook and made a tagged PDF in which every equation is stored as MathML. It passes veraPDF for PDF/UA-2. A second script makes a web page from the same source, and axe reports no violations on it.

You can copy the settings, compile the example, and use `count_check.py` on your own files. The script finds missing equations and figures that a PDF/UA checker can let through.

See the result: [accessible.pdf](accessible.pdf), or the same section [as a web page](https://langyuan.pages.dev/real-section).

**Not tested yet:** we have not tried these files with screen reader users. If you use a screen reader and something reads badly, please open an issue.

## Compile the example

You need a recent TeX Live. We used TeX Live 2026 with the LaTeX release of 2026-11-01 and tagpdf 1.0k. Older versions may not accept these settings.

```
cd example
lualatex main
lualatex main
lualatex main
```

Then check it:

```
pip install pikepdf
python3 ../count_check.py main.pdf section.tex --figure-command myincludegraphics
verapdf -f ua2 --format text main.pdf
```

The first check should print:

```
ok  equations: 208 in the source, 208 in the PDF
ok  list items: 18 in the source, 18 in the PDF
ok  figures: 1 in the source, 1 in the PDF
```

## Make the web page

You also need [Pandoc](https://pandoc.org/) (we used 3.9). In the `example` folder, after compiling:

```
pdftocairo -svg figure.pdf figure.svg
python3 to_html.py
python3 ../count_check.py section.html section.tex --figure-command myincludegraphics
```

Pandoc turns the equations into MathML, but it drops some things. `to_html.py` puts them back:

- theorem and exercise numbers with the section number, and the equation numbers, which it reads from `main.aux`
- the words in links, such as "Proposition 1.3.1"
- the description of the figure

It stops if a link leads nowhere, an id is used twice or the figure has no description. While we wrote the script, these checks and `count_check.py` caught two of our own mistakes. The script is written for this section. For another text you will need to change the settings at the top.

## The settings that matter

These lines go before `\documentclass`:

```latex
\DocumentMetadata{
  lang          = en-US,
  pdfversion    = 2.0,
  pdfstandard   = ua-2,
  tagging       = on,
  tagging-setup = {math/setup=mathml-SE}
}
```

Load `unicode-math` and compile with LuaLaTeX. Give the PDF a title with `\hypersetup{pdftitle=..., pdfdisplaydoctitle=true}`. Give every figure a description with `\includegraphics[alt={...}]{file}`.

## Why a passing checker is not enough

We damaged the example on purpose and ran both checks:

| What we broke | veraPDF, PDF/UA-2 | `count_check.py` |
|---|---|---|
| The figure file is missing | passes | finds it |
| The figure is replaced by a word | passes | finds it |
| One equation is deleted | passes | finds it |

Three more cases, from small test files:

| What was wrong | veraPDF, PDF/UA-2 | `count_check.py` |
|---|---|---|
| A figure without `alt`: LaTeX uses the file name as its description | passes | finds it |
| A TikZ drawing without `alt`: it gets no figure tag. Equations used as labels stay behind as loose equations | passes | finds it |
| A table without header cells | passes | finds it |

This is not a fault in veraPDF. It checks whether a file follows the standard, and it cannot know what your source contained.

`count_check.py` has limits too. It compares numbers, so it cannot tell whether an equation or a description is correct. It does not follow your own commands: if a macro hides an equation, a list item or a figure, the numbers will differ. Always look at the pages as well.

## Problems we met

| Problem | What we did |
|---|---|
| The book's preamble loads dozens of packages for its print design | We did not try to tag them all. `example/macros.tex` defines only what this section uses |
| `\begin{enumerate}[a)]` causes an error, and the label is lost. In our tests this also happened with the `enumerate` package and with `enumitem` and its `shortlabels` option | We set `\theenumi` and `\labelenumi`. With `enumitem`, `[label=\alph*)]` works too |
| `\qedhere` inside `split` caused a Lua error | We removed it. The proof end mark falls on the next line |
| The figure's fonts had no map to Unicode, and PDF/UA-2 asks for one | We turned its letters into outlines: `gs -o figure.pdf -sDEVICE=pdfwrite -dNoOutputFonts boundedfunc.pdf` |
| Links to other sections had no target | We made them plain text |

More in our articles: [what broke on this section](https://langyuan.pages.dev/latex-to-accessible-pdf) and [errors and silent faults, with fixes](https://langyuan.pages.dev/latex-tagged-pdf-errors).

## Files

- `example/section.tex`: the section, with the small changes listed above
- `example/macros.tex`, `example/main.tex`: our short preamble
- `example/figure.pdf`: the book's figure, with outlined letters
- `example/to_html.py`: makes the web page
- `count_check.py`: compares a PDF or a web page with its source

## Licences

Two licences apply:

- **The rest of `example/`, and `accessible.pdf`: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).** Adapted from Jiří Lebl, *Basic Analysis I: Introduction to Real Analysis*, Section 1.3, https://www.jirka.org/ra/. We changed the layout and fonts, added tags and MathML, outlined the letters in the figure, and turned links to other sections into plain text. The numbering may differ from the book. The author has not reviewed or endorsed this version.
- **`count_check.py` and `example/to_html.py`: MIT**, see `LICENSE`.

## Who made this

[Langyuan](https://langyuan.pages.dev/), a small technical team in China. We turn maths and science documents into accessible PDFs and web pages for publishers, universities and accessibility companies. We use AI tools in our work.

Do you have pages like this? Send two that are already public to contact@langyuan666.com. We will return them free of charge with the checker's report.
