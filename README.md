# From a LaTeX textbook to an accessible PDF

A worked example. We took one section of a real, openly licensed analysis textbook and made a tagged PDF in which every equation is stored as MathML. It passes veraPDF for PDF/UA-2.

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

This is not a fault in veraPDF. It checks whether a file follows the standard, and it cannot know what your source contained.

`count_check.py` has limits too. It compares numbers, so it cannot tell whether an equation or a description is correct. It does not follow your own commands: if a macro hides an equation, a list item or a figure, the numbers will differ. A drawing made inside LaTeX, for example with TikZ, may be reported as a figure without an image. Always look at the pages as well.

## Table cells that swallow their neighbour

This one happens when you tag a PDF that already exists. Word sometimes draws a whole table row with one text instruction and jumps between the columns with a very wide word space. If that instruction ends up in one cell, the page still looks right, but a screen reader reads two cells as one.

`cells_good.pdf` and `cells_merged.pdf` look exactly the same, and both pass veraPDF for PDF/UA-1. In the second file, "NO" and "YES" share one cell:

```
$ python3 cell_check.py cells_merged.pdf
page 1: TD holds text with a 7.4 em jump: "NO YES"
9 cells checked, 1 suspicious
```

We met this in a real table while tagging an old report. The script looks for wide jumps inside a cell. It does not measure jumps in fonts with two-byte codes when they come from word spacing, and it cannot tell whether the headers are the right ones.

For a first look at a PDF you did not make, try our [quick PDF accessibility check](https://langyuan.pages.dev/pdf-check). It runs in your browser, does not upload the file, and lists common problems with page numbers. It does not replace veraPDF or these scripts.

## Problems we met

| Problem | What we did |
|---|---|
| The book's preamble loads dozens of packages for its print design | We did not try to tag them all. `example/macros.tex` defines only what this section uses |
| `\begin{enumerate}[a)]` stopped the run, because we did not load the book's list package | We set the labels with `\theenumi` and `\labelenumi`, so references to items still work |
| `\qedhere` inside `split` caused a Lua error | We removed it. The proof end mark falls on the next line |
| The figure's fonts had no map to Unicode, and PDF/UA-2 asks for one | We turned its letters into outlines: `gs -o figure.pdf -sDEVICE=pdfwrite -dNoOutputFonts boundedfunc.pdf` |
| Links to other sections had no target | We made them plain text |

The longer story is in [our article](https://langyuan.pages.dev/latex-to-accessible-pdf).

## Files

- `example/section.tex`: the section, with the small changes listed above
- `example/macros.tex`, `example/main.tex`: our short preamble
- `example/figure.pdf`: the book's figure, with outlined letters
- `count_check.py`: compares a PDF with its source
- `cell_check.py`: finds table cells that hold the text of two cells
- `cells_good.pdf`, `cells_merged.pdf`: the two test files, made by `make_cell_demo.py`

## Licences

Two licences apply:

- **`example/` and `accessible.pdf`: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).** Adapted from Jiří Lebl, *Basic Analysis I: Introduction to Real Analysis*, Section 1.3, https://www.jirka.org/ra/. We changed the layout and fonts, added tags and MathML, outlined the letters in the figure, and turned links to other sections into plain text. The numbering may differ from the book. The author has not reviewed or endorsed this version.
- **`count_check.py`, `cell_check.py`, `make_cell_demo.py`: MIT**, see `LICENSE`.
- The two test PDFs contain the Liberation Sans font (SIL Open Font License 1.1).

## Who made this

[Langyuan](https://langyuan.pages.dev/), a small technical team in China. We turn maths and science documents into accessible PDFs and web pages for publishers, universities and accessibility companies. We use AI tools in our work.

Do you have pages like this? Send two that are already public to contact@langyuan666.com. We will return them free of charge with the checker's report.
