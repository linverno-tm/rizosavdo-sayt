"""src/rasmlar.json dagi Unsplash suratlarini manba/rasm/ ga yuklaydi (2000 px, JPEG).
images.unsplash.com CDN ishlatiladi. Ishlatish: python tools/rasm_yukla.py"""
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ILDIZ = Path(__file__).resolve().parent.parent
royxat = json.loads((ILDIZ / 'src' / 'rasmlar.json').read_text(encoding='utf-8'))['rasmlar']
CHIQ = ILDIZ / 'manba' / 'rasm'
CHIQ.mkdir(parents=True, exist_ok=True)


def ol(r):
    yol = CHIQ / f"{r['nom']}.jpg"
    if yol.exists():
        return r['nom'], 'bor'
    u = f"https://images.unsplash.com/photo-{r['id']}?w=2000&q=90&fm=jpg"
    yol.write_bytes(urllib.request.urlopen(u, timeout=60).read())
    return r['nom'], yol.stat().st_size


with ThreadPoolExecutor(6) as ex:
    for nom, h in ex.map(ol, royxat):
        print(nom, h)
