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
prod = [u for u in dict.fromkeys(urls or mapas) if '/producto/' in u and '/catalogo/' not in u and permitido(u, regs)]
print('PRODUCTOS', len(prod), prod[:5])
for u in (['https://miportal.entel.cl/personas/producto/prod2510050'] + prod)[:4]:
    s, h = pedir(u); print('\nFICHA', s, len(h), u)
    print('  META', re.findall(r'<meta[^>]*(?:price|title|availab|condition)[^>]*>', h)[:12])
    print('  TITULO', re.findall(r'<title>(.*?)</title>', h, re.S)[:1])
    for k in [m.start() for m in re.finditer(r'(?i)price|precio', h)][:400:12]:
        print('   ..', re.sub(r'\s+', ' ', h[max(0, k - 60):k + 110]))
