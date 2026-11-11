"""Brendbukdan (RIZO-Brendbuk.pdf) logotipni toza vektor SVG qilib chiqaradi.

PDF Chrome'da HTML'dan bosilgan: belgi, lenta va shior vektor yo'llar sifatida turibdi,
lekin lentadagi «BOLALAR DUNYOSI» harflari Chrome tomonidan niqob-rasmga (1750x1082) aylantirilgan.
Shuning uchun: yo'llar get_drawings() dan to'g'ridan-to'g'ri olinadi, harflar esa niqobdan
potrace bilan vektorga o'giriladi va lentada teshik (evenodd) bo'lib qoladi — PDF'dagidek.
Ranglar brendbukdan, o'zgartirilmaydi. Variantlar 6-sahifadagi jadvalga mos.

Ishlatish: python tools/logo_chiqar.py <brendbuk.pdf> <chiqish_papka>
"""
import base64
import io
import re
import sys

import numpy as np
import potrace
import pymupdf
from PIL import Image

PDF, CHIQ = sys.argv[1], sys.argv[2]
SAHIFA = 4                      # 5-sahifa: katta asosiy logotip
BELGI = [2, 3, 4, 5, 6, 7]      # qizil yoy, R qorasi, i nuqtasi, i tanasi, Z, O
QIZIL_QISM = {2, 4}             # yoy va nuqta — doim qizil
LENTA = 9
SHIOR = 11
KLIP = pymupdf.Rect(54, 135, 474, 395)   # logotip maydoni (niqob rasmi shu joyni qoplaydi)

QIZIL, QORA, OQ = '#FA0000', '#000000', '#FFFFFF'
SHIOR_QIZIL, SHIOR_INV = '#E01B2C', '#FF4D4D'


def yol(items):
    d, oxirgi = [], None
    for it in items:
        k = it[0]
        if k in ('l', 'c'):
            a = it[1]
            if oxirgi is None or abs(oxirgi.x - a.x) > 1e-3 or abs(oxirgi.y - a.y) > 1e-3:
                d.append(f'M{a.x:.2f} {a.y:.2f}')
            if k == 'l':
                b = it[2]
                d.append(f'L{b.x:.2f} {b.y:.2f}')
            else:
                c1, c2, b = it[2], it[3], it[4]
                d.append(f'C{c1.x:.2f} {c1.y:.2f} {c2.x:.2f} {c2.y:.2f} {b.x:.2f} {b.y:.2f}')
            oxirgi = b
        elif k == 're':
            r = it[1]
            d.append(f'M{r.x0:.2f} {r.y0:.2f}H{r.x1:.2f}V{r.y1:.2f}H{r.x0:.2f}Z')
            oxirgi = None
    return ''.join(d)


def harflar():
    """Lenta harflari: niqob rasmidan potrace bilan vektor (sahifa koordinatalarida)."""
    src = pymupdf.open(PDF)
    d = pymupdf.open()
    p = d.new_page(width=KLIP.width, height=KLIP.height)
    p.show_pdf_page(p.rect, src, SAHIFA, clip=KLIP)
    svg = p.get_svg_image()
    niqob = None
    for m in re.finditer(r'href="data:image/png;base64,([^"]+)"', svg):
        im = Image.open(io.BytesIO(base64.b64decode(m.group(1))))
        if im.mode == 'L':
            niqob = im
    assert niqob is not None, 'niqob rasmi topilmadi'
    olcham = KLIP.width / niqob.width            # 0.24
    # potracer: qiymati yorug'lik (1 = oq fon); qora harflar (0) chiziladi
    bit = np.array(niqob) >= 128
    trace = potrace.Bitmap(bit).trace(turdsize=4, alphamax=1.0, opticurve=True, opttolerance=0.2)

    def P(pt):
        return f'{KLIP.x0 + pt.x * olcham:.2f} {KLIP.y0 - 0.12 + pt.y * olcham:.2f}'

    qism = []
    for egri in trace:
        qism.append('M' + P(egri.start_point))
        for s in egri.segments:
            if s.is_corner:
                qism.append('L' + P(s.c) + 'L' + P(s.end_point))
            else:
                qism.append('C' + P(s.c1) + ' ' + P(s.c2) + ' ' + P(s.end_point))
        qism.append('Z')
    return ''.join(qism)


doc = pymupdf.open(PDF)
dr = doc[SAHIFA].get_drawings()
HARF = harflar()


def svg(nom, belgi_qora, yoy, lenta, shior, faqat_belgi=False):
    qism = []
    for i in BELGI:
        t = dr[i]
        rang = yoy if i in QIZIL_QISM else belgi_qora
        qoida = ' fill-rule="evenodd"' if t.get('even_odd') else ''
        qism.append(f'<path fill="{rang}"{qoida} d="{yol(t["items"])}"/>')
    r = pymupdf.Rect(dr[BELGI[0]]['rect'])
    for i in BELGI[1:]:
        r |= dr[i]['rect']
    if not faqat_belgi:
        qism.append(f'<path fill="{lenta}" fill-rule="evenodd" d="{yol(dr[LENTA]["items"])}{HARF}"/>')
        qism.append(f'<path fill="{shior}" stroke="{shior}" stroke-width="0.3" d="{yol(dr[SHIOR]["items"])}"/>')
        for i in (LENTA, SHIOR):
            r |= dr[i]['rect']
    r = pymupdf.Rect(r.x0 - 0.5, r.y0 - 0.5, r.x1 + 0.5, r.y1 + 0.5)
    matn = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{r.x0:.1f} {r.y0:.1f} {r.width:.1f} {r.height:.1f}" '
            f'role="img" aria-label="RIZO Bolalar dunyosi"><title>RIZO</title>' + ''.join(qism) + '</svg>\n')
    open(f'{CHIQ}/{nom}.svg', 'w', encoding='utf-8').write(matn)
    print(nom, f'{r.width:.1f}x{r.height:.1f}', len(matn), 'bayt')


svg('rizo-logo', QORA, QIZIL, QORA, SHIOR_QIZIL)                 # asosiy, oq fon
svg('rizo-logo-inversiya', OQ, QIZIL, OQ, SHIOR_INV)             # qora fon
svg('rizo-logo-oq', OQ, OQ, OQ, OQ)                              # qizil fon
svg('rizo-logo-qora', QORA, QORA, QORA, QORA)                    # bir rangli bosma
svg('rizo-belgi', QORA, QIZIL, None, None, faqat_belgi=True)     # kichik joy, oq fon
svg('rizo-belgi-inversiya', OQ, QIZIL, None, None, faqat_belgi=True)
