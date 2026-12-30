"""Make two one-page tagged PDFs with the same picture: one good, one with merged cells."""
import io
import sys
import pikepdf
from fontTools.ttLib import TTFont
from pikepdf import Array, Dictionary, Name, String

FONT = sys.argv[1]  # path to LiberationSans-Regular.ttf


def make(path, merged):
    pdf = pikepdf.new()
    page = pdf.add_blank_page(page_size=(400, 200))
    tt = TTFont(FONT); k = 1000 / tt['head'].unitsPerEm; cm = tt.getBestCmap()
    w = [int(round(tt['hmtx'][cm[c]][0] * k)) if c in cm else 0 for c in range(32, 127)]
    ff = pdf.make_stream(open(FONT, 'rb').read()); ff.Length1 = len(open(FONT, 'rb').read())
    h = tt['head']
    page.obj.Resources = Dictionary(Font=Dictionary(F1=Dictionary(
        Type=Name.Font, Subtype=Name.TrueType, BaseFont=Name.LiberationSans, FirstChar=32, LastChar=126, Widths=w,
        Encoding=Name.WinAnsiEncoding, FontDescriptor=pdf.make_indirect(Dictionary(
            Type=Name.FontDescriptor, FontName=Name.LiberationSans, Flags=32, ItalicAngle=0, StemV=80, CapHeight=716,
            Ascent=905, Descent=-212, FontBBox=[int(v * k) for v in (h.xMin, h.yMin, h.xMax, h.yMax)], FontFile2=ff)))))
    root = pdf.make_indirect(Dictionary(Type=Name.StructTreeRoot))
    doc = pdf.make_indirect(Dictionary(Type=Name.StructElem, S=Name.Document, P=root, K=Array()))
    table = pdf.make_indirect(Dictionary(Type=Name.StructElem, S=Name.Table, P=doc, K=Array()))
    doc.K.append(table); root.K = doc
    parents, body = Array(), []
    rows = [('Method', 'Small job', 'Large job'), ('Table', 'NO', 'YES'), ('Model', 'YES', 'NO')]
    adv = lambda s: sum(w[ord(c) - 32] for c in s) * 12 / 1000
    for r, row in enumerate(rows):
        tr = pdf.make_indirect(Dictionary(Type=Name.StructElem, S=Name.TR, P=table, K=Array())); table.K.append(tr)
        for c, text in enumerate(row):
            head = r == 0 or c == 0
            e = pdf.make_indirect(Dictionary(Type=Name.StructElem, S=Name.TH if head else Name.TD, P=tr, Pg=page.obj, K=Array()))
            if head:
                e.A = Dictionary(O=Name.Table, Scope=Name.Column if r == 0 else Name.Row)
            tr.K.append(e)
            x, y = 40 + 110 * c, 150 - 30 * r
            if merged and r == 1 and c == 2:
                continue  # its text was drawn by the cell before it
            m = len(parents); parents.append(e); e.K.append(m)
            tag = 'TH' if head else 'TD'
            if merged and r == 1 and c == 1:
                tw = 110 - adv(text + ' ')
                body.append(f'/{tag} <</MCID {m}>> BDC BT /F1 12 Tf {tw:.3f} Tw {x} {y} Td ({text} {row[2]}) Tj ET EMC')
            else:
                body.append(f'/{tag} <</MCID {m}>> BDC BT /F1 12 Tf 0 Tw {x} {y} Td ({text}) Tj ET EMC')
    page.obj.Contents = pdf.make_stream('\n'.join(body).encode())
    page.obj.StructParents = 0; page.obj.Tabs = Name.S
    root.ParentTree = Dictionary(Nums=Array([0, pdf.make_indirect(parents)]))
    pdf.Root.StructTreeRoot = root; pdf.Root.MarkInfo = Dictionary(Marked=True); pdf.Root.Lang = String('en')
    pdf.Root.ViewerPreferences = Dictionary(DisplayDocTitle=True)
    with pdf.open_metadata() as meta:
        meta['dc:title'] = 'Cell check demo'; meta['pdfuaid:part'] = '1'
    pdf.save(path, min_version='1.7')


make('cells_good.pdf', False)
make('cells_merged.pdf', True)
