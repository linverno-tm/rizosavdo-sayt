"""Sketchfab GLB modelidagi PNG teksturalarni JPEG ga o'giradi (shaffoflik yo'q bo'lsa) — hajm ~3-4 marta kamayadi.
glTF 2.0 yadrosi image/jpeg ni qo'llaydi, kengaytma kerak emas. CC BY: o'zgarish mazmun.json → model3d.ozgarish da yozilgan.

Ishlatish: python tools/glb.py <kirish.glb> <chiqish.glb> [sifat=82]
"""
import io
import json
import struct
import sys

from PIL import Image

kirish, chiqish = sys.argv[1], sys.argv[2]
sifat = int(sys.argv[3]) if len(sys.argv) > 3 else 82

d = open(kirish, 'rb').read()
assert d[:4] == b'glTF'
jl = struct.unpack('<I', d[12:16])[0]
j = json.loads(d[20:20 + jl])
b0 = 20 + jl
bl = struct.unpack('<I', d[b0:b0 + 4])[0]
bin_ = d[b0 + 8:b0 + 8 + bl]

almash = {}
for img in j.get('images', []):
    if img.get('mimeType') != 'image/png':
        continue
    bv = j['bufferViews'][img['bufferView']]
    o = bv.get('byteOffset', 0)
    im = Image.open(io.BytesIO(bin_[o:o + bv['byteLength']]))
    if im.mode in ('RGBA', 'LA') and im.getextrema()[-1][0] < 255:
        continue  # haqiqiy shaffoflik bor — tegmaymiz
    buf = io.BytesIO()
    im.convert('RGB').save(buf, 'JPEG', quality=sifat, optimize=True, progressive=False)
    almash[img['bufferView']] = buf.getvalue()
    img['mimeType'] = 'image/jpeg'

# bufferView'larni qaytadan joylash (4 baytga tekislangan)
yangi = bytearray()
for i, bv in enumerate(j['bufferViews']):
    o = bv.get('byteOffset', 0)
    malumot = almash.get(i, bin_[o:o + bv['byteLength']])
    while len(yangi) % 4:
        yangi.append(0)
    bv['byteOffset'] = len(yangi)
    bv['byteLength'] = len(malumot)
    yangi += malumot
while len(yangi) % 4:
    yangi.append(0)
j['buffers'][0]['byteLength'] = len(yangi)

js = json.dumps(j, separators=(',', ':')).encode()
while len(js) % 4:
    js += b' '
jami = 12 + 8 + len(js) + 8 + len(yangi)
out = (b'glTF' + struct.pack('<II', 2, jami) + struct.pack('<I', len(js)) + b'JSON' + js
       + struct.pack('<I', len(yangi)) + b'BIN\x00' + bytes(yangi))
open(chiqish, 'wb').write(out)
print(f'{kirish}: {len(d)} -> {len(out)} bayt, {len(almash)} tekstura JPEG')
