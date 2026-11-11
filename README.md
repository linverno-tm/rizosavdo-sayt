# RIZO — sovgʻa doʻkoni sayti (rizosavdo.uz)

Statik sayt: `src/` → `sayt/` (Python + Jinja2 + Pillow). Brendbuk: `RIZO-Brendbuk.pdf` (1-versiya, 2026).
Hali **joylanmagan** (deploy yoʻq), `sozlama.json` → `"index": false` (noindex).

## Koʻrish

```bash
python tools/server.py 4410          # http://127.0.0.1:4410/  (sayt/ tayyor holda repoda)
```

## Yigʻish

```bash
python tools/rasm_yukla.py           # bir marta: Unsplash suratlari manba/rasm/ ga
python tools/build.py                # src/ → sayt/  (ogʻir: navbat orqali)
python D:/Dasturlar/Navbat/navbat.py --kim "rizo-sayt" -- python tools/build.py
python D:/Dasturlar/Navbat/navbat.py --kim "rizo-sayt" -- python tools/tekshir.py   # skrinshot + Lighthouse
```

## Tuzilish

- `sozlama.json` — telefon, Telegram, Instagram, manzil, ish vaqti. `null` boʻlsa saytda joy-tutqich chiqadi.
- `src/mazmun.json` — toifalar, sovgʻalar, «Kimga sovgʻa» jadvali, gul tanlovi, 3D model maʼlumoti.
- `src/rasmlar.json` — suratlar roʻyxati va mualliflari (`MANBALAR.md` shundan yasaladi).
- `src/sahifa.html`, `src/uslub.css`, `src/asosiy.js` — sahifa, uslub, harakat.
- `manba/logo/` — brendbukdan chiqarilgan vektor logotiplar (`tools/logo_chiqar.py`).
- `tools/shrift.py` — Rubik/Nunito lotin subseti (ʻ va ʼ belgilari tuzatilgan).
- `tools/glb.py` — 3D model teksturasini siqish.

## Doʻkon suratlari kelganda

`manba/rasm/<nom>.jpg` ni almashtiring (nomlar `src/rasmlar.json` da), `muallif` ni `RIZO` qiling, `python tools/build.py`.
