"""Find table cells that swallowed their neighbour in a tagged PDF.

Word and some print drivers draw a whole table row with one text instruction and
jump between columns with a very wide word space. If a tagger puts that one
instruction into one cell, the page looks right and PDF/UA validators pass, but a
screen reader reads two cells as one ("NO YES").

Usage: python cell_check.py file.pdf        exit code 1 if something is found
"""
import sys
import pikepdf

GAP = 1.5  # a jump wider than this many ems inside one cell is reported


def text_runs(page):
    """MCID -> list of (text, widest jump in em) for simple fonts."""
    fonts = page.Resources.get('/Font', {}) or {}
    stack, mcid, size, tw, simple, runs = [], None, 1.0, 0.0, True, {}
    for args, op in pikepdf.parse_content_stream(page):
        op = str(op)
        if op == 'BDC':
            stack.append(mcid)
            if isinstance(args[1], pikepdf.Dictionary) and '/MCID' in args[1]:
                mcid = int(args[1].MCID)
        elif op == 'BMC':
            stack.append(mcid)
        elif op == 'EMC' and stack:
            mcid = stack.pop()
        elif op == 'Tf':
            size = abs(float(args[1])) or 1.0
            simple = str(fonts[str(args[0])].get('/Subtype')) != '/Type0'
        elif op == 'Tw':
            tw = float(args[0])
        elif op in ('Tj', 'TJ') and mcid is not None:
            parts = args[0] if op == 'TJ' else [args[0]]
            text, jump = b'', 0.0
            for i, p in enumerate(parts):
                if isinstance(p, pikepdf.String):
                    b = bytes(p)
                    more = any(isinstance(q, pikepdf.String) and bytes(q).strip() for q in list(parts)[i + 1:])
                    inner = b.strip(b' ')
                    if simple and (b' ' in inner or (more and b.endswith(b' '))) and (text + inner).strip():
                        jump = max(jump, tw / size)
                    text += b
                elif text.strip() and any(isinstance(q, pikepdf.String) and bytes(q).strip() for q in list(parts)[i + 1:]):
                    jump = max(jump, -float(p) / 1000)
            runs.setdefault(mcid, []).append((text, jump))
    return runs


def cells(elem, page=None, role=None):
    """Yield (cell, page objgen, [mcids]) for every TH and TD."""
    page = elem.get('/Pg', page)
    s = str(elem.get('/S', ''))
    s = '/' + str(role.get(s, s)).lstrip('/') if role else s
    kids = elem.get('/K', [])
    kids = list(kids) if isinstance(kids, pikepdf.Array) else [kids]
    if s in ('/TD', '/TH'):
        out = []

        def collect(ks, pg):
            for k in ks:
                if isinstance(k, pikepdf.Dictionary):
                    if '/MCID' in k:
                        out.append((k.get('/Pg', pg).objgen, int(k.MCID)))
                    elif '/K' in k:
                        kk = k.K
                        collect(list(kk) if isinstance(kk, pikepdf.Array) else [kk], k.get('/Pg', pg))
                elif pg is not None:
                    out.append((pg.objgen, int(k)))
        collect(kids, page)
        yield s[1:], out
        return
    for k in kids:
        if isinstance(k, pikepdf.Dictionary) and '/S' in k:
            yield from cells(k, page, role)


def check(path):
    pdf = pikepdf.open(path)
    if '/StructTreeRoot' not in pdf.Root:
        raise SystemExit('no structure tree: this file is not tagged')
    root = pdf.Root.StructTreeRoot
    pages = {p.obj.objgen: (i + 1, text_runs(p)) for i, p in enumerate(pdf.pages)}
    found, total = [], 0
    for tag, refs in cells(pikepdf.Dictionary(S=pikepdf.Name.Document, K=root.K), None, root.get('/RoleMap')):
        total += 1
        for pg, m in refs:
            no, runs = pages[pg]
            for text, jump in runs.get(m, []):
                if jump > GAP:
                    found.append((no, tag, text.decode('cp1252', 'replace').strip(), round(jump, 1)))
    return total, found


if __name__ == '__main__':
    n, bad = check(sys.argv[1])
    for no, tag, text, jump in bad:
        print(f'page {no}: {tag} holds text with a {jump} em jump: "{text}"')
    print(f'{n} cells checked, {len(bad)} suspicious')
    sys.exit(bool(bad))
