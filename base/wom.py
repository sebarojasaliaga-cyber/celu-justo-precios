"""Prueba: cómo pide el stock la página de WOM. Solo lee robots.txt y el programa público de la página."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
print('robots inicio')
for h in ('store-srv.wom.cl', 'api-digital.wom.cl'):
    try: s, t = L.pedir(f'https://{h}/robots.txt'); print('ROB', h, s, t[:500].replace('\n', ' / '))
    except L.Bloqueo as e: print('ROB', h, 'BLOQUEO', e)
s, h = L.pedir('https://store.wom.cl/equipos/XT2621-1/Motorola-Moto-G67-5G-256GB')
u = next(x for x in re.findall(r'<script[^>]+src="([^"]+)"', h) if x.startswith('/app-'))
s, t = L.pedir('https://store.wom.cl' + u)
sec = lambda x: re.sub(r'(?i)((?:authorization|bearer|api-?key|x-api-key|token|secret)["\'`:\s=]+(?:Bearer )?)([A-Za-z0-9._-]{12,})', r'\1<OCULTO>', x)
for k in (r'content/getList', r'(?i)hasStock\s*[:=]', r'(?i)authorization', r'(?i)x-api-key', r'store-srv\.wom\.cl/rest/V2'):
    ms = list(re.finditer(k, t)); print('CLAVE', k, len(ms)); last = -9999; n = 0
    for m in ms:
        if m.start() - last < 700: continue
        last = m.start(); n += 1; print('  >>', sec(t[max(0, last - 450):last + 450]).replace('\n', ' '))
        if n == 5: break
