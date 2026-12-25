"""RIZO sayti: src/ → sayt/ (statik). Python 3.12 + Jinja2 + Pillow (AVIF/WebP).

  python tools/build.py            # to'liq yig'ish
  python -m http.server 4410 --directory sayt   # ko'rish: http://localhost:4410/

Og'ir qism — suratlarni AVIF/WebP ga o'girish; natija keshlanadi (manba o'zgarmasa qayta qilinmaydi).
"""
import base64
import datetime as dt
import hashlib
import html
import io
import json
import math
import re
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup
from PIL import Image, ImageDraw

ILDIZ = Path(__file__).resolve().parent.parent
SRC, MANBA, CHIQ = ILDIZ / 'src', ILDIZ / 'manba', ILDIZ / 'sayt'
KENGLIK = (360, 560, 800, 1200)          # srcset bosqichlari
sys.stdout.reconfigure(encoding='utf-8')


def oqi(yol):
    return json.loads(Path(yol).read_text(encoding='utf-8'))


S = oqi(ILDIZ / 'sozlama.json')
M = oqi(SRC / 'mazmun.json')
R = oqi(SRC / 'rasmlar.json')['rasmlar']
RN = {r['nom']: r for r in R}

# ---------- tekshiruv: Qurʼon bor to'plamga o'yinchoq qo'shilmaydi ----------
for kimga, voqealar in M['tanlov'].items():
    for voqea, ids in voqealar.items():
        turlar = {M['sovgalar'][i]['tur'] for i in ids}
        assert not ({'quron', 'oyinchoq'} <= turlar), f'tanlov {kimga}/{voqea}: Qurʼon va oʻyinchoq aralash'
        assert len(ids) == 3, f'tanlov {kimga}/{voqea}: 3 ta boʻlishi kerak'

CHIQ.mkdir(exist_ok=True)
for p in ('rasm', 'shrift', '3d'):
    (CHIQ / p).mkdir(exist_ok=True)


def xesh(b):
    return hashlib.sha256(b).hexdigest()[:10]


VERS = {}


def fayl(nom):
    """sayt/ ichidagi fayl yo'li + ?v=xesh (kesh uchun)."""
    if nom not in VERS:
        p = CHIQ / nom
        VERS[nom] = xesh(p.read_bytes()) if p.exists() else 'x'
    return f'{nom}?v={VERS[nom]}'


# ---------- suratlar ----------
RASM = {}


def rasm_tayyorla(nom):
    manba = MANBA / 'rasm' / f'{nom}.jpg'
    im = Image.open(manba).convert('RGB')
    w0, h0 = im.size
    kenglik = [w for w in KENGLIK if w <= w0]
    for w in kenglik:
        h = round(h0 * w / w0)
        for tur, saqla in (('avif', dict(quality=52, speed=6)), ('webp', dict(quality=74, method=6))):
            yol = CHIQ / 'rasm' / f'{nom}-{w}.{tur}'
            if yol.exists() and yol.stat().st_mtime >= manba.stat().st_mtime:
                continue
            im.resize((w, h), Image.LANCZOS).save(yol, tur.upper(), **saqla)
    # LQIP: 24 px, xira — rasm kelguncha fon
    k = im.resize((24, max(1, round(24 * h0 / w0))), Image.LANCZOS)
    b = io.BytesIO()
    k.save(b, 'WEBP', quality=40)
    RASM[nom] = {
        'w': w0, 'h': h0, 'k': kenglik,
        'lqip': 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(),
    }


for r in R:
    rasm_tayyorla(r['nom'])
    print('rasm', r['nom'], RASM[r['nom']]['k'])


def srcset(nom, tur):
    return ', '.join(f"{fayl(f'rasm/{nom}-{w}.{tur}')} {w}w" for w in RASM[nom]['k'])


def rasm_malumot(nom):
    x = RASM[nom]
    orta = x['k'][min(1, len(x['k']) - 1)]
    return {'avif': srcset(nom, 'avif'), 'webp': srcset(nom, 'webp'),
            'src': fayl(f'rasm/{nom}-{orta}.webp'), 'w': x['w'], 'h': x['h'], 'lqip': x['lqip']}


def rasm(nom, alt, sizes, yuqori=False):
    d = rasm_malumot(nom)
    yuk = 'fetchpriority="high" decoding="async"' if yuqori else 'loading="lazy" decoding="async"'
    return Markup(
        f'<picture><source type="image/avif" srcset="{d["avif"]}" sizes="{sizes}">'
        f'<img class="r" src="{d["src"]}" srcset="{d["webp"]}" sizes="{sizes}" width="{d["w"]}" height="{d["h"]}" '
        f'alt="{html.escape(alt)}" {yuk} style="background-image:url({d["lqip"]})"></picture>')


# ---------- logotip, belgi, ikonkalar ----------
def svg_kichrayt(matn):
    """Koordinatalarni 1 kasr xonagacha — ko'rinish o'zgarmaydi, hajm ~2 marta kichik."""
    return re.sub(r'(\d+\.\d)\d+', r'\1', matn)


LOGO = {}
for nom, fayl_nomi in (('belgi', 'rizo-belgi'), ('belgi-inversiya', 'rizo-belgi-inversiya'), ('asosiy', 'rizo-logo'),
                       ('oq', 'rizo-logo-oq'), ('inversiya', 'rizo-logo-inversiya'), ('qora', 'rizo-logo-qora')):
    t = svg_kichrayt((MANBA / 'logo' / f'{fayl_nomi}.svg').read_text(encoding='utf-8'))
    (CHIQ / f'{fayl_nomi}.svg').write_text(t, encoding='utf-8')
    vb = [float(x) for x in re.search(r'viewBox="([^"]+)"', t).group(1).split()]
    LOGO[nom] = (fayl_nomi, vb[2], vb[3])
shutil.copy(CHIQ / 'rizo-belgi.svg', CHIQ / 'belgi.svg')


def logo(nom):
    fayl_nomi, w, h = LOGO[nom]
    alt = 'RIZO' if nom.startswith('belgi') else 'RIZO Bolalar dunyosi — Roziligingiz sari'
    return Markup(f'<img class="logo logo-{nom}" src="{fayl(fayl_nomi + ".svg")}" width="{round(w)}" height="{round(h)}" alt="{alt}">')


IKON_ISHLATILGAN = set()


def ikon(nom):
    IKON_ISHLATILGAN.add(nom)
    return Markup(f'<svg class="ikon" aria-hidden="true" focusable="false"><use href="#i-{nom}"/></svg>')


def ikon_sprite():
    qism = []
    for nom in sorted(IKON_ISHLATILGAN):
        t = (MANBA / 'ikon' / f'{nom}.svg').read_text(encoding='utf-8')
        ichi = re.search(r'<svg[^>]*>(.*)</svg>', t, re.S).group(1)
        qism.append(f'<symbol id="i-{nom}" viewBox="0 0 256 256" fill="currentColor">{ichi}</symbol>')
    return '<svg width="0" height="0" style="position:absolute" aria-hidden="true">' + ''.join(qism) + '</svg>'


# ---------- buket (SVG): 25 ta gul, uch bosqich (7 / 15 / 25), ichkaridan tashqariga ----------
def buket_svg():
    oltin = math.radians(137.508)
    gullar = []
    for n in range(25):
        r = 20.5 * math.sqrt(n + 0.5)
        x = 200 + r * math.cos(n * oltin)
        y = 190 + r * math.sin(n * oltin) * 0.78
        bosq = 1 if n < 7 else 2 if n < 15 else 3
        burilish = (n * 47) % 360
        gullar.append((n, x, y, bosq, burilish))
    gul_yol = ('M-3-2A4 4 0 1 1 3 3M-9 0A9 9 0 0 1 6-8M9 2A11 11 0 0 1-6 10'
               'M-15-4A15 15 0 0 1 4-15M15-3A16 16 0 0 1-2 16')
    barg = []
    for bosq, rr in ((1, 66), (2, 92), (3, 118)):
        for k in range(7):
            a = math.radians(200 + k * 24 + bosq * 9)
            x, y = 200 + rr * math.cos(a), 190 + rr * math.sin(a) * 0.78
            barg.append(f'<ellipse class="barg b{bosq}" cx="{x:.1f}" cy="{y:.1f}" rx="9" ry="21" '
                        f'transform="rotate({math.degrees(a) + 90:.0f} {x:.1f} {y:.1f})"/>')
    poya = ''.join(f'<path d="M{200 + d:.0f} 250 L{200 + d / 3:.0f} 440"/>' for d in (-40, -20, 0, 20, 40))
    gul = []
    for n, x, y, bosq, b in reversed(gullar):
        gul.append(f'<g class="g t{bosq} c{n % 3}" transform="translate({x:.1f} {y:.1f})"><g class="gb" style="--i:{n}">'
                   f'<circle r="23"/><path d="{gul_yol}" transform="rotate({b})"/></g></g>')
    qogoz = ('<g class="qogoz"><path class="q-orqa" d="M95 250 Q150 226 200 238 Q250 226 305 250 L200 452Z"/>'
             '<path class="q-old" d="M95 250 L200 452 L305 250 Q250 266 200 258 Q150 266 95 250Z"/>'
             '<path class="q-burma" d="M95 250 L200 452 L160 262Z"/>'
             '<path class="q-lenta" d="M144 345 H256 L240 375 H160Z"/>'
             '<text x="200" y="366" text-anchor="middle">RIZO</text></g>')
    return Markup(f'<svg viewBox="0 0 400 460" aria-hidden="true"><g class="poya">{poya}</g>'
                  f'<g class="gullar">{"".join(barg)}{"".join(gul)}</g>{qogoz}</svg>')


# ---------- aloqa havolalari (yo'q bo'lsa — #aloqa, joy-tutqich ko'rinadi) ----------
def telefonlar():
    """Bitta raqam yoki ro'yxat: [(ko'rinishi, tel: havolasi)]. Birinchisi «Qo'ng'iroq» tugmalariga qo'yiladi."""
    t = S.get('telefon') or []
    return [(n, 'tel:' + re.sub(r'[^\d+]', '', n)) for n in ([t] if isinstance(t, str) else t)]


def havolalar():
    tel = telefonlar()
    return {
        'telegram': f"https://t.me/{S['telegram'].lstrip('@')}" if S.get('telegram') else '#aloqa',
        'instagram': f"https://instagram.com/{S['instagram'].lstrip('@')}" if S.get('instagram') else '#aloqa',
        'telefon': tel[0][1] if tel else '#aloqa',
        'telefonlar': tel,
        'xarita': S.get('xarita') or '#aloqa',
    }


# ---------- statik fayllar ----------
for f in (SRC / 'shrift').glob('*.woff2'):
    shutil.copy(f, CHIQ / 'shrift' / f.name)
for f in (SRC / '3d').iterdir():
    shutil.copy(f, CHIQ / '3d' / f.name)
for f in (MANBA / 'shrift').glob('OFL-*.txt'):
    shutil.copy(f, CHIQ / 'shrift' / f.name)
poster = SRC / '3d' / f"{M['model3d']['fayl']}.webp"
if not poster.exists():                       # model-viewer bilan olingan poster hali yo'q — Sketchfab muqovasidan vaqtincha
    im = Image.new('RGB', (800, 800), (246, 244, 242))
    im.save(CHIQ / '3d' / poster.name, 'WEBP', quality=70)

js = (SRC / 'asosiy.js').read_bytes()
(CHIQ / 'asosiy.js').write_bytes(js)

# favicon/apple-touch-icon va OG rasm — logotip SVG'dan (pymupdf rasterlaydi)
try:
    import pymupdf

    def raster(svg_yol, kenglik):
        p = pymupdf.open(svg_yol)[0]
        z = kenglik / p.rect.width
        pm = p.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=True)
        return Image.frombytes('RGBA', (pm.width, pm.height), pm.samples)

    ati = Image.new('RGBA', (180, 180), 'white')
    b = raster(CHIQ / 'rizo-belgi.svg', 150)
    ati.alpha_composite(b, ((180 - b.width) // 2, (180 - b.height) // 2))
    ati.convert('RGB').save(CHIQ / 'apple-touch-icon.png')

    og = Image.new('RGBA', (1200, 630), 'white')
    lg = raster(CHIQ / 'rizo-logo.svg', 560)
    og.alpha_composite(lg, (80, (630 - lg.height) // 2))
    d = ImageDraw.Draw(og)
    d.rounded_rectangle((760, -40, 1010, 560), 28, fill=(250, 0, 0))      # «R» qizil paneli
    d.arc((760 - 40, 70, 760 + 200, 310), 270, 360, fill='white', width=44)
    d.rectangle((938, 190, 982, 600), fill='white')
    d.rectangle((760, 70, 800, 114), fill='white')
    d.ellipse((1050, 150, 1150, 250), fill=(250, 0, 0))                    # «i» nuqtasi
    d.rounded_rectangle((1050, 280, 1150, 680), 16, fill=(0, 0, 0))
    og.convert('RGB').save(CHIQ / 'og.png', optimize=True)
except ImportError:
    print('ogohlantirish: pymupdf yoʻq — favicon/OG rasm yasalmadi')

# ---------- CSS ----------
css = (SRC / 'uslub.css').read_text(encoding='utf-8')
css = css.replace('url(shrift/rubik.woff2)', f"url({fayl('shrift/rubik.woff2')})")
css = css.replace('url(shrift/nunito.woff2)', f"url({fayl('shrift/nunito.woff2')})")
css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
css = re.sub(r'\s+', ' ', css)
css = re.sub(r'\s*([{};,>])\s*', r'\1', css)
css = re.sub(r':\s+', ':', css).replace(';}', '}')     # «:» oldidagi boʻshliq saqlanadi: «.a :is()» — avlod tanlovchisi

# ---------- JS uchun ma'lumot ----------
sovgalar_js = {i: {'nom': s['nom'], 'tur': s['tur'], 'rasm': rasm_malumot(s['rasm'])} for i, s in M['sovgalar'].items()}
js_malumot = json.dumps({
    'sovgalar': sovgalar_js, 'tanlov': M['tanlov'],
    'kimga': {k['id']: k['nom'] for k in M['kimga']},
    'voqea': {v['id']: v['ga'] for v in M['voqea']},
    'gul': {'kattalik': {k['id']: [k['nom'], k['soni']] for k in M['gul']['kattalik']},
            'rang': {g['id']: g['nom'] for g in M['gul']['rang']}},
    'telegram': havolalar()['telegram'],
}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

ld = {'@context': 'https://schema.org', '@type': 'Store', 'name': 'RIZO', 'url': S['domen'] + '/',
      'logo': S['domen'] + '/rizo-logo.svg', 'slogan': 'Roziligingiz sari',
      'description': 'Sovgʻa doʻkoni: oʻyinchoqlar, yumshoq oʻyinchoqlar, tabiiy gullar, qoʻl soatlar, atirlar, suvenirlar, Qurʼon kitoblar.'}
if S.get('telefon'):
    ld['telephone'] = [n for n, _ in telefonlar()]
if S.get('manzil'):
    ld['address'] = S['manzil']

CSP = ("default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "font-src 'self'; connect-src 'self' blob: data:; object-src 'none'; base-uri 'self'; form-action 'self'; "
       "upgrade-insecure-requests")

env = Environment(loader=FileSystemLoader(SRC), autoescape=True, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
env.filters['sovga_nom'] = lambda i: M['sovgalar'][i]['nom']
env.globals.update(fayl=fayl, rasm=rasm, logo=logo, ikon=ikon)
sahifa = env.get_template('sahifa.html').render(
    m=M, s=S, r=R, css=Markup(css), csp=CSP, havola=havolalar(), buket_svg=buket_svg(),
    js_malumot=Markup(js_malumot), ld_json=Markup(json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')),
    yil=dt.date.today().year)
sahifa = sahifa.replace('<body>', '<body>' + ikon_sprite(), 1)
(CHIQ / 'index.html').write_text(sahifa, encoding='utf-8')

(CHIQ / '404.html').write_text(
    '<!doctype html><html lang="uz"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    '<title>Sahifa topilmadi — RIZO</title><style>body{font:18px/1.5 system-ui,sans-serif;margin:0;display:grid;place-items:center;'
    'min-height:100vh;text-align:center;color:#141414}a{color:#D10000;font-weight:700}</style>'
    '<main><img src="/rizo-belgi.svg" width="160" alt="RIZO"><h1>Bu sahifa yoʻq</h1><p><a href="/">Bosh sahifaga qaytish</a></p></main>',
    encoding='utf-8')
(CHIQ / 'robots.txt').write_text(
    ('User-agent: *\nAllow: /\nSitemap: ' + S['domen'] + '/sitemap.xml\n') if S['index'] else 'User-agent: *\nDisallow: /\n',
    encoding='utf-8')
(CHIQ / 'sitemap.xml').write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    f'<url><loc>{S["domen"]}/</loc><lastmod>{dt.date.today()}</lastmod></url></urlset>\n', encoding='utf-8')

# ---------- manbalar ro'yxati ----------
qator = ['# Suratlar, 3D va shriftlar manbasi', '',
         'Avtomatik yasaladi (`tools/build.py`). Doʻkonning oʻz suratlari kelsa — `manba/rasm/<nom>.jpg` ni almashtiring.', '',
         '| Fayl | Muallif | Manba | Litsenziya |', '|---|---|---|---|']
for r in R:
    qator.append(f"| {r['nom']} | {r['muallif']} (@{r['profil']}) | https://unsplash.com/photos/{r['sahifa']} | Unsplash License |")
m3 = M['model3d']
qator += ['', f"3D: «{m3['nom']}» — {m3['muallif']} ({m3['muallif_havola']}), {m3['havola']}, {m3['litsenziya']}. Oʻzgarish: {m3['ozgarish']}.",
          'Ikonkalar: Phosphor Icons 2.1.1 (Bold), MIT. Shriftlar: Rubik, Nunito — SIL OFL 1.1 (Rubik’ka U+02BB qoʻshildi).',
          '3D koʻruvchi: Google model-viewer 4.1.1, Apache 2.0.', 'Logotip: RIZO brendbukidan (RIZO-Brendbuk.pdf, 1-versiya, 2026).']
(ILDIZ / 'MANBALAR.md').write_text('\n'.join(qator) + '\n', encoding='utf-8')

hajm = (CHIQ / 'index.html').stat().st_size
print(f'tayyor: sayt/index.html {hajm // 1024} KB, CSS {len(css) // 1024} KB, ikonkalar {len(IKON_ISHLATILGAN)}')
