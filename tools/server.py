"""Mahalliy ko'rish serveri: sayt/ papkasi, gzip (matnli fayllar) va kesh sarlavhalari bilan —
haqiqiy hostingga yaqin o'lchash uchun. Ishlatish: python tools/server.py [port=4410]"""
import gzip
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SAYT = Path(__file__).resolve().parent.parent / 'sayt'
MATN = ('.html', '.css', '.js', '.svg', '.json', '.xml', '.txt')


class Ishlovchi(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      '.avif': 'image/avif', '.webp': 'image/webp', '.woff2': 'font/woff2',
                      '.glb': 'model/gltf-binary', '.js': 'text/javascript', '.svg': 'image/svg+xml'}

    def log_message(self, *a):
        pass

    def end_headers(self):
        yol = self.path.split('?')[0]
        if yol.endswith(('.avif', '.webp', '.woff2', '.glb', '.svg', '.js', '.png')):
            self.send_header('Cache-Control', 'public, max-age=31536000, immutable')
        else:
            self.send_header('Cache-Control', 'no-cache')
        self.send_header('X-Content-Type-Options', 'nosniff')
        super().end_headers()

    def do_GET(self):
        yol = self.path.split('?')[0]
        if yol.endswith('/'):
            yol += 'index.html'
        fayl = (SAYT / yol.lstrip('/')).resolve()
        if (fayl.suffix in MATN and fayl.is_file() and SAYT in fayl.parents
                and 'gzip' in self.headers.get('Accept-Encoding', '')):
            data = gzip.compress(fayl.read_bytes(), 6)
            self.send_response(200)
            self.send_header('Content-Type', self.guess_type(str(fayl)))
            self.send_header('Content-Encoding', 'gzip')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()


def ishga_tushir(port):
    srv = ThreadingHTTPServer(('127.0.0.1', port), partial(Ishlovchi, directory=str(SAYT)))
    return srv


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 4410
    print(f'http://127.0.0.1:{port}/')
    ishga_tushir(port).serve_forever()
