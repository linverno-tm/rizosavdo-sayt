"""Bitta navbat ishida hamma tekshiruv: 3D poster → qayta build → skrinshotlar (telefon/planshet/kompyuter)
→ gorizontal toshish, konsol xatolari, CLS/LCP → tanlagich sinovi → Lighthouse (telefon).

  python D:/Dasturlar/Navbat/navbat.py --kim "rizo-sayt" -- python tools/tekshir.py [--lh-yoq] [--poster]
"""
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8')
ILDIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ILDIZ / 'tools'))
from server import ishga_tushir  # noqa: E402

SKR = ILDIZ / 'skrinshot'
QISM = SKR / 'qism'
SKR.mkdir(exist_ok=True)
QISM.mkdir(exist_ok=True)
PORT = 4411
URL = f'http://127.0.0.1:{PORT}/'
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
LH = '--lh-yoq' not in sys.argv
POSTER = '--poster' in sys.argv or not (ILDIZ / 'src' / '3d' / 'sovga-quti.webp').exists()
natija = {'xatolar': [], 'toshish': {}, 'olchov': {}}

if not POSTER:  # poster bo'lsa build poster() ichida
    subprocess.run([sys.executable, str(ILDIZ / 'tools' / 'build.py')], check=True)
srv = ishga_tushir(PORT)
threading.Thread(target=srv.serve_forever, daemon=True).start()

OLCHOV_JS = """() => {
  window.__cls = 0; window.__lcp = null;
  new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) window.__cls += e.value; }))
    .observe({type: 'layout-shift', buffered: true});
  new PerformanceObserver(l => { const e = l.getEntries().at(-1);
    window.__lcp = {t: Math.round(e.startTime), el: e.element ? (e.element.tagName + '.' + e.element.className).slice(0, 60) : '?'}; })
    .observe({type: 'largest-contentful-paint', buffered: true});
}"""


def aylantir(page):
    """Sekin pastga tushib, kech yuklanadigan suratlar va 3D ni uyg'otadi, keyin tepaga qaytadi."""
    bal = page.evaluate('document.documentElement.scrollHeight')
    y = 0
    while y < bal:
        page.evaluate(f'window.scrollTo(0, {y})')
        page.wait_for_timeout(180)
        y += 500
        bal = page.evaluate('document.documentElement.scrollHeight')
    try:  # gorizontal javondagi lazy suratlar ekranga kirmaguncha yuklanmaydi — bu xato emas
        page.wait_for_function("""() => [...document.images].filter(i => i.getBoundingClientRect().width && i.loading !== 'lazy').every(i => i.complete)""", timeout=15000)
    except Exception:
        pass
    page.wait_for_timeout(1500)
    try:
        page.wait_for_selector('.m3d.tayyor', timeout=20000)
    except Exception:
        natija['xatolar'].append('3D model 20 s ichida yuklanmadi')
    page.evaluate('window.scrollTo(0, 0)')
    page.wait_for_timeout(600)


def poster(br):
    """model-viewer bilan 3D quti posteri (shaffof fon) → src/3d/sovga-quti.webp"""
    html = ('<!doctype html><meta charset="utf-8"><body style="margin:0;background:transparent">'
            '<script type="module" src="3d/model-viewer.min.js"></script>'
            '<model-viewer id="mv" src="3d/sovga-quti.glb" camera-orbit="30deg 70deg 105%" environment-image="neutral" '
            'exposure="1.05" shadow-intensity="0" interaction-prompt="none" '
            'style="width:800px;height:800px;background:transparent;--poster-color:transparent"></model-viewer>')
    (ILDIZ / 'sayt' / '_poster.html').write_text(html, encoding='utf-8')
    p = br.new_page(viewport={'width': 800, 'height': 800})
    p.goto(URL + '_poster.html')
    p.wait_for_function("() => document.querySelector('#mv')?.loaded === true", timeout=60000)
    p.wait_for_timeout(800)
    data = p.evaluate("""async () => { const b = await document.querySelector('#mv').toBlob({mimeType: 'image/png'});
      const r = new FileReader(); return await new Promise(ok => { r.onload = () => ok(r.result); r.readAsDataURL(b); }); }""")
    p.close()
    (ILDIZ / 'sayt' / '_poster.html').unlink()
    import base64
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(base64.b64decode(data.split(',', 1)[1]))).convert('RGBA')
    bbox = im.getbbox()
    if bbox:  # chetlardan bir xil bo'shliq qoldirib markazlash
        q = im.crop(bbox)
        k = max(q.size)
        kv = Image.new('RGBA', (int(k * 1.18), int(k * 1.18)), (0, 0, 0, 0))
        kv.alpha_composite(q, ((kv.width - q.width) // 2, (kv.height - q.height) // 2))
        im = kv.resize((800, 800), Image.LANCZOS)
    im.save(ILDIZ / 'src' / '3d' / 'sovga-quti.webp', 'WEBP', quality=82)
    print('poster: src/3d/sovga-quti.webp')
    subprocess.run([sys.executable, str(ILDIZ / 'tools' / 'build.py')], check=True)


def ekran(br, nom, w, h, dpr=1, mobil=False, toliq=True):
    ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr, is_mobile=mobil, has_touch=mobil)
    p = ctx.new_page()
    p.on('console', lambda m: m.type == 'error' and natija['xatolar'].append(f'{nom}: {m.text[:160]}'))
    p.on('pageerror', lambda e: natija['xatolar'].append(f'{nom}: {str(e)[:160]}'))
    p.add_init_script(f'({OLCHOV_JS})()')
    p.goto(URL, wait_until='load')
    p.wait_for_timeout(1800)                       # hero yoy va nuqta harakati tugaydi
    natija['olchov'][nom] = p.evaluate('({cls: +window.__cls.toFixed(4), lcp: window.__lcp})')
    p.screenshot(path=str(SKR / f'{nom}.png'))
    sw = p.evaluate('[document.documentElement.scrollWidth, document.documentElement.clientWidth]')
    natija['toshish'][nom] = sw
    if sw[0] > sw[1]:
        kengi = p.evaluate("""() => [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1)
           .slice(0, 6).map(e => e.tagName + '.' + e.className)""")
        natija['xatolar'].append(f'{nom}: gorizontal toshish {sw} {kengi}')
    if toliq:
        aylantir(p)
        natija['olchov'][nom]['cls_aylantirib'] = p.evaluate('+window.__cls.toFixed(4)')
        p.screenshot(path=str(SKR / f'{nom}-toliq.png'), full_page=True)
    return ctx, p


with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=CHROME, headless=True, args=ARGS)
    try:
        if POSTER:
            poster(br)
        ctx, p = ekran(br, 'telefon-390', 390, 844, dpr=2, mobil=True)
        # bo'limlar (telefon) — alohida ko'rish uchun
        for sel, nom in (('.hero', 'hero'), ('#toifalar', 'toifalar'), ('#kimga', 'kimga'), ('#namunalar', 'namunalar'),
                         ('#gullar', 'gullar'), ('#quron', 'quron'), ('#nega', 'nega'), ('#aloqa', 'aloqa')):
            p.locator(sel).screenshot(path=str(QISM / f'telefon-{nom}.png'))
        # tanlagich sinovi: ayolga + ziyorat → Qurʼon bor, o'yinchoq yo'q
        p.locator('#kimga').scroll_into_view_if_needed()
        p.click('label:has(input[value="ayol"])')
        p.click('label:has(input[value="ziyorat"])')
        p.wait_for_timeout(700)
        nomlar = p.locator('#paket-sovgalar .paket-s span').all_inner_texts()
        natija['tanlagich_ayol_ziyorat'] = nomlar
        natija['tanlagich_holat'] = p.locator('#paket-holat').inner_text()
        p.locator('.paket-joy').screenshot(path=str(QISM / 'telefon-paket-ayol-ziyorat.png'))
        p.click('label:has(input[value="bola"])')
        p.click('label:has(input[value="bayram"])')
        p.wait_for_timeout(350)
        p.locator('.paket-joy').screenshot(path=str(QISM / 'telefon-paket-harakat.png'))
        # buket: katta + aralash
        p.locator('#gullar').scroll_into_view_if_needed()
        p.click('label:has(input[value="katta"])')
        p.click('label:has(input[value="aralash"])')
        p.wait_for_timeout(1200)
        natija['buket'] = p.locator('#buket').get_attribute('aria-label')
        p.locator('#gullar').screenshot(path=str(QISM / 'telefon-gullar-katta-aralash.png'))
        p.click('label:has(input[value="kichik"])')
        p.click('label:has(input[value="oq"])')
        p.wait_for_timeout(900)
        p.locator('.gul-ong').screenshot(path=str(QISM / 'telefon-buket-kichik-oq.png'))
        ctx.close()

        for nom, w, h, dpr, mob, tol in (('kompyuter-1536', 1536, 864, 1, False, True),
                                         ('planshet-768', 768, 1024, 1, True, True),
                                         ('telefon-yotiq-844', 844, 390, 2, True, False),
                                         ('telefon-360', 360, 740, 2, True, False)):
            c, _ = ekran(br, nom, w, h, dpr, mob, tol)
            c.close()
        # kamaytirilgan harakat: hero darhol to'liq
        c = br.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce', device_scale_factor=2)
        q = c.new_page()
        q.goto(URL)
        q.wait_for_timeout(300)
        q.screenshot(path=str(QISM / 'telefon-kam-harakat.png'))
        c.close()
    finally:
        br.close()

if LH:
    lh_json = SKR / 'lighthouse-telefon.json'
    cmd = (f'npx -y lighthouse@12.8.2 {URL} --quiet --output=json --output-path="{lh_json}" '
           f'--chrome-flags="--headless=new" --only-categories=performance,accessibility,best-practices,seo')
    subprocess.run(cmd, shell=True, cwd=str(ILDIZ), env={**__import__('os').environ, 'CHROME_PATH': CHROME})
    if lh_json.exists():
        d = json.loads(lh_json.read_text(encoding='utf-8'))
        a = d['audits']
        natija['lighthouse_telefon'] = {
            **{k: round(v['score'] * 100) for k, v in d['categories'].items()},
            'LCP_s': round(a['largest-contentful-paint']['numericValue'] / 1000, 2),
            'FCP_s': round(a['first-contentful-paint']['numericValue'] / 1000, 2),
            'CLS': round(a['cumulative-layout-shift']['numericValue'], 3),
            'TBT_ms': round(a['total-blocking-time']['numericValue']),
            'LCP_element': (a.get('largest-contentful-paint-element', {}).get('details', {}).get('items') or [{}])[0]
            .get('items', [{}])[0].get('node', {}).get('snippet', '')[:120],
            'muammolar': [k for k, v in a.items() if v.get('score') is not None and v['score'] < 0.9
                          and v.get('scoreDisplayMode') in ('binary', 'numeric', 'metricSavings')][:25],
        }
        for k in ('layout-shifts', 'uses-responsive-images', 'label-content-name-mismatch'):
            items = (a.get(k, {}).get('details') or {}).get('items') or []
            natija['lighthouse_telefon'][k] = [
                {kk: (vv.get('snippet', '')[:140] if isinstance(vv, dict) else vv) for kk, vv in i.items()
                 if kk in ('node', 'url', 'score', 'wastedBytes', 'totalBytes')} for i in items[:6]]
        lh_json.unlink()

srv.shutdown()
(SKR / 'natija.json').write_text(json.dumps(natija, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(natija, ensure_ascii=False, indent=1))
