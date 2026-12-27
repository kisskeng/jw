"""Build ../poster.html: one self-contained file (photos, fonts, plan and QR code library inside)."""
import base64, json, pathlib, re
R = pathlib.Path(__file__).resolve().parent.parent
b = lambda p, t: f"data:{t};base64," + base64.b64encode((R / p).read_bytes()).decode()
N = dict(glass=('01-bedroom-glass-door', 'ห้องนอนมองผ่านประตูกระจก'), sofa=('02-living-sofa', 'โซฟา'), tv=('03-living-tv', 'มุมทีวี'), sofa2=('04-living-dining-table', 'โซฟาและโต๊ะ'), tvwide=('05-living-wide', 'ห้องนั่งเล่นมุมกว้าง'), bed=('06-bedroom-bed', 'เตียงนอน'), window=('07-bedroom-desk-window', 'โต๊ะทำงานริมหน้าต่าง'), wardrobe=('08-bedroom-wardrobe', 'ตู้เสื้อผ้า'), kitchen=('09-kitchen-counter', 'ครัว'), hall=('10-kitchen-entry', 'ทางเข้าครัว'), kitchen2=('11-kitchen-to-balcony', 'ครัวต่อระเบียง'), balcony=('12-balcony', 'ระเบียง'), basin=('13-bathroom-basin', 'อ่างล้างหน้า'), toilet=('14-bathroom-shower', 'ห้องน้ำ'))
h = (R / 'poster-src/poster.src.html').read_text()
css = (R / 'assets/base.css').read_text()
fonts = '\n'.join(re.sub(r'url\(([^)]+)\)', lambda m: f"url({b('assets/' + m[1], 'font/woff2')})", l) for l in css.splitlines() if l.startswith('@font-face'))
hot = re.search(r'<script type="module">.*?</script>', (R / 'index.html').read_text(), re.S)[0]
data = dict(photos={k: dict(n=n, src=b(f'photos/web/{f}.jpg', 'image/jpeg')) for k, (f, n) in N.items()}, plan=b('poster-src/plan.webp', 'image/webp'))
for k, v in {'/*FONTS*/': fonts, '/*QRLIB*/': (R / 'poster-src/qrcode.js').read_text().replace('</script', '<\\/script'), '/*DATA*/': json.dumps(data, ensure_ascii=False), '<!--HOT-->': hot}.items():
    h = h.replace(k, v, 1)
(R / 'poster.html').write_text(h)
print(len(h) // 1024, 'KB')
