"""Prueba: qué muestran las páginas de equipos de WOM. No guarda ni publica nada."""
import os, re, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
B = 'https://store.wom.cl'
s, rob = L.pedir(B + '/robots.txt'); print('robots', s)
regs = L.reglas(rob); print(regs)
urls = []
for sm in re.findall(r'(?im)^sitemap:\s*(\S+)', rob):
    s, x = L.pedir(sm); l = L.locs(x); print('mapa', sm, s, len(l), l[:3]); urls += l
    for u in l:
        if u.endswith('.xml'):
            s, x = L.pedir(u); k = L.locs(x); print('  sub', u, s, len(k)); urls += k
eq = [u for u in dict.fromkeys(urls) if '/equipos/' in u and L.permitido(u, regs)]
print('equipos', len(eq))
for u in eq: print('  EQ', u.replace(B, ''), L.modelos_de(u.rsplit('/', 1)[-1].lower()))
c = [u for u in eq if L.modelos_de(u.rsplit('/', 1)[-1].lower())][:2]
for u in c:
    s, h = L.pedir(u); t = html.unescape(h); print('==', u, s, len(t))
    print('  VIS', L.texto(t)[:1500])
    for k in (r'"price', r'(?i)prepago', r'(?i)stock|availab', r'__NEXT_DATA__', r'\$\s?\d{2,3}\.\d{3}'):
        ms = list(re.finditer(k, t)); print('  CLAVE', k, len(ms)); last = -9999; n = 0
        for m in ms:
            if m.start() - last < 700: continue
            last = m.start(); n += 1; print('    >>', re.sub(r'\s+', ' ', t[max(0, last - 200):last + 450]))
            if n == 5: break
