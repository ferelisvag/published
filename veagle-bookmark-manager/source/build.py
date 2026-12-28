"""Χτίζει το site/app και το ZIP.  Χρήση: py build.py "2812 1530" """
import re, sys, pathlib, zipfile, hashlib
S = pathlib.Path(__file__).parent; SITE = S.parent / 'site' if (S.parent / 'site').exists() else S.parent; APP = SITE / 'app'; ver = sys.argv[1]
rd = lambda n: (S / n).read_text('utf-8')
js = rd('app.js')
for k in ('DISCLAIMER', 'BROWSERS', 'GUIDE'):
    js = js.replace(f'@@{k}@@', rd(f'text-{k.lower()}.js').rstrip('\n'))
h = rd('shell.html').replace('@@EN@@', rd('text-en.js'))
for k, v in {'ICONLINK': rd('icon.txt').strip(), 'CSS': rd('app.css'), 'JS': js, 'VER': ver}.items():
    h = h.replace(f'@@{k}@@', v)
assert '@@' not in h.replace('data:image', '')
(APP / 'index.html').write_text(h, 'utf-8', newline='\n')
for n in ('check-links.ps1', 'README.txt'):
    p = APP / n; p.write_bytes(re.sub(rb'(\xce\x88\xce\xba\xce\xb4\xce\xbf\xcf\x83\xce\xb7 )\d{4} \d{4}', lambda m: m[1] + ver.encode(), p.read_bytes()))
off = re.sub(r'<link rel="stylesheet"[^>]*>\n', '', h).replace("style-src 'self' ", 'style-src ').replace(" font-src 'self';", '')
z = SITE / 'download/VeagleBookmarkManager.zip'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    f.writestr('VeagleBookmarkManager/index.html', off)
    for n in ('Check-Links.bat', 'check-links.ps1', 'README.txt'): f.write(APP / n, 'VeagleBookmarkManager/' + n)
sha = hashlib.sha256(z.read_bytes()).hexdigest()
p = SITE / 'index.html'; t = p.read_text('utf-8')
t = re.sub(r'(SHA-256 \(ZIP\): <code>)[0-9a-f]{64}', r'\g<1>' + sha, t)
t = re.sub(r'(Έκδοση</span> )\d{4} \d{4}', r'\g<1>' + ver, t)
p.write_text(t, 'utf-8', newline='\n'); print('ok', len(h), sha)
