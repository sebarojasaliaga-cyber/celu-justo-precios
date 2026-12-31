"""Prueba única: qué muestran las páginas de iPhone de MacOnline. No guarda ni publica nada."""
import os, re, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
B = 'https://www.maconline.com'
os.makedirs('/tmp/mac', exist_ok=True)
s, rob = L.pedir(B + '/robots.txt'); print('robots', s)
if s != 200: sys.exit()
regs = L.reglas(rob); print(regs)
for m in 'iphone-18-pro-max iphone-18-pro iphone-duo iphone-17-pro-max iphone-17-pro iphone-air iphone-17 iphone-17e iphone-16 iphone-16e iphone-15'.split():
    u = f'{B}/products/{m}'
    if not L.permitido(u, regs): print('no permitido', u); continue
    try: s, h = L.pedir(u)
    except L.Bloqueo as e: print('BLOQUEO', e); break
    open(f'/tmp/mac/{m}.html', 'w').write(h)
    print(m, s, len(h), 'precios:', L.Counter(re.findall(r'\$\s?[\d.]{6,}', L.texto(h))).most_common(8))
