"""PRUEBA, no publica nada. Paso 1: ver si cada tienda responde a un programa que se identifica con su nombre,
respetando su robots.txt y con una pausa entre consultas. Si una tienda bloquea, no se insiste."""
import gzip, json, re, time, urllib.request, urllib.error
UA = 'CeluJustoBot/0.1 (+https://celujusto.cl)'
TIENDAS = {'Hites': 'https://www.hites.com', 'ABC': 'https://www.abc.cl'}


def pedir(url):
    time.sleep(3)
    r = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'es-CL'})
    try:
        with urllib.request.urlopen(r, timeout=40) as x:
            b = x.read()
            return x.status, (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, ''
    except Exception as e:
        return type(e).__name__, ''


def reglas(txt):
    """Prohibiciones del grupo '*' (y de nuestro nombre, si lo hubiera)."""
    out, act, prev = [], False, False
    for l in txt.splitlines():
        l = l.split('#')[0].strip()
        if ':' not in l:
            continue
        k, v = (x.strip() for x in l.split(':', 1)); k = k.lower()
        if k == 'user-agent':
            hit = v == '*' or 'celujusto' in v.lower()
            act = (act or hit) if prev else hit
            prev = True
        else:
            prev = False
            if k == 'disallow' and act and v:
                out.append(v)
    return out


def permitido(url, regs):
    p = re.sub(r'^https?://[^/]+', '', url) or '/'
    return not any(re.match(re.escape(r).replace(r'\*', '.*').replace(r'\$', '$'), p) for r in regs)


import sys
from collections import Counter
sys.path.insert(0, '.')
import actualizar_precios as A

ACC = re.compile(r'carcasa|lamina|mica|funda|soporte|cargador|cable|vidrio|protector|correa|audifono|reloj|watch|buds|repuesto|pantalla-|bateria-|case|cover|reacondicionado|reac|usado|tablet|tab-|semi|open-box|seminuevo|adaptador|holder|kit|power-bank|stylus|lapiz|hidrogel|glass|monitor|notebook|pad-|smart-tv|perfume|rugged|rugerizad|ulefone|doogee|parlante')
PROPIO = {'Paris': r'-\d{6,}\.html$', 'Hites': r'-\d{6,}\.html$', 'ABC': r'/\d{6,}\.html$'}  # en Paris, MK… es un vendedor externo


def modelos_de(url):
    slug = re.sub(r'^https?://[^/]+/', '', url).lower()
    if ACC.search(slug):
        return []
    n = re.sub(r'[-/_]', ' ', slug)
    return [i for i, m in A.MODELOS.items() if A.nombre_ok(n, m)]


B = 'https://miportal.entel.cl'
s, rob = pedir(B + '/robots.txt'); regs = reglas(rob); print('robots', s)
s, x = pedir(re.findall(r'(?im)^sitemap:\s*(\S+)', rob)[0]); mapas = re.findall(r'<loc>\s*([^<\s]+)', x); print('mapa', s, mapas[:12])
urls = []
for u in (mapas if mapas and mapas[0].endswith('.xml') else []):
    s, x = pedir(u); l = re.findall(r'<loc>\s*([^<\s]+)', x); print(' ', u, s, len(l), l[:3]); urls += l
prod = [u for u in dict.fromkeys(urls) if '/celulares/' in u and permitido(u, regs)]
ids = {}
for u in prod: ids.setdefault(u.rsplit('/', 1)[-1], u)
print('FICHAS', len(prod), 'PRODUCTOS DISTINTOS', len(ids))
from collections import Counter
for u in ['https://miportal.entel.cl/personas/producto/prod2510050'] + list(ids.values())[:1] + [x for x in ids.values() if re.search('a57|s26-|redmi|poco|honor', x)][:3]:
    s, h = pedir(u); print('\nFICHA', s, len(h), u)
    print('  META', re.findall(r'property="(?:og:title|product:price:amount|product:availability)"\s*content="([^"]*)"', h))
    C = Counter()
    for m in re.finditer(r'\{[^{}]*"priceIVA":([\d.]+)[^{}]*\}', h):
        o = m.group(0); g = lambda k: (re.search(r'"%s"\s*:\s*"?([^",}]*)' % k, o) or [0, '-'])[1]
        C[(g('equipmentId'), g('planDisplayName')[:28], g('orderArea'), g('orderSubArea') if 'orderSubArea' in o else re.sub(r'.*"orderS\w*":"([^"]*).*', r'\1', o)[:30], g('discount'), m.group(1))] += 1
    for k, n in list(C.items())[:26]: print('   ', *k, n)
    sin = [m.group(0)[:500] for m in re.finditer(r'\{[^{}]*"priceIVA"[^{}]*\}', h) if 'planDisplayName' not in m.group(0) or 'planId":""' in m.group(0)]
    print('  SIN PLAN', len(sin), sin[:2])
    print('  CLAVES', re.findall(r'"(\w*[pP]rice\w*)"\s*:\s*"?([\d.]+)', re.sub(r'\{[^{}]*"planId"[^{}]*\}', '', h))[:20])
    vis = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S)))
    print('  TEXTO', [vis[max(0, k.start() - 80):k.start() + 60] for k in re.finditer(r'\$ ?\d{2,3}\.\d{3}', vis)][:6])
