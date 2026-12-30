"""PRUEBA, no publica nada. Paso 1: ver si cada tienda responde a un programa que se identifica con su nombre,
respetando su robots.txt y con una pausa entre consultas. Si una tienda bloquea, no se insiste."""
import gzip, json, re, time, urllib.request, urllib.error
UA = 'CeluJustoBot/0.1 (+https://celujusto.cl)'
TIENDAS = {'Paris': 'https://www.paris.cl', 'Hites': 'https://www.hites.com', 'ABC': 'https://www.abc.cl'}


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

ACC = re.compile(r'carcasa|lamina|mica|funda|soporte|cargador|cable|vidrio|protector|correa|audifono|reloj|watch|buds|repuesto|pantalla-|bateria-|case|cover|reacondicionado|reac|usado|tablet|tab-|semi|open-box|seminuevo|adaptador|holder|kit|power-bank|stylus|lapiz|hidrogel|glass')
PROPIO = {'Paris': r'-\d{6,}\.html$', 'Hites': r'-\d{6,}\.html$', 'ABC': r'/\d{6,}\.html$'}  # en Paris, MK… es un vendedor externo


def modelos_de(url):
    slug = re.sub(r'^https?://[^/]+/', '', url).lower()
    if ACC.search(slug):
        return []
    n = re.sub(r'[-/_]', ' ', slug)
    return [i for i, m in A.MODELOS.items() if A.nombre_ok(n, m)]


todo = {}
for t, base in TIENDAS.items():
    s, rob = pedir(base + '/robots.txt')
    regs = reglas(rob)
    mapas = []
    for sm in re.findall(r'(?im)^sitemap:\s*(\S+)', rob):
        s, x = pedir(sm)
        mapas += [u for u in re.findall(r'<loc>\s*(?:<!\[CDATA\[)?([^<\]]+)', x) if 'product' in u]
    urls = set()
    for u in mapas:
        if permitido(u, regs):
            s, x = pedir(u)
            if s != 200:
                print(t, 'mapa', s); break
            urls.update(re.findall(r'<loc>\s*(?:<!\[CDATA\[)?([^<\]]+)', x))
    hallo = {}
    for u in urls:
        if re.search(PROPIO[t], u) and permitido(u, regs):
            for i in modelos_de(u):
                hallo.setdefault(i, []).append(u)
    todo[t] = hallo
    print(f'\n== {t}: {len(mapas)} mapas, {len(urls)} paginas, {len(hallo)} modelos nuestros, {sum(map(len, hallo.values()))} publicaciones')
    for i in list(hallo)[:6]:
        print('  ', i, hallo[i][:2])
    # Cómo viene escrito el precio en la ficha
    n = 0
    for i in ('i17', 'a57', 's26', 'e60', 'a37'):
        if i in hallo and n < 2:
            n += 1
            s, h = pedir(hallo[i][0])
            print('  FICHA', i, s, hallo[i][0])
            for d in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', h, re.S):
                if '"offers"' in d or '"price"' in d:
                    k = d.find('"offers"'); print('   LD', re.sub(r'\s+', ' ', d[max(0, k - 20):k + 500]))
            vis = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S)
            vis = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', vis))
            for k in [x.start() for x in re.finditer(r'\$ ?\d{3}\.\d{3}', vis)][:5]:
                print('   TXT', vis[max(0, k - 70):k + 60])
            print('   STOCK', re.findall(r'(?i)agotado|sin stock|no disponible|InStock|OutOfStock|"available"\s*:\s*\w+|"orderable"\s*:\s*\w+', h)[:8])
J = set().union(*[set(h) for h in todo.values()])
print('\nMODELOS EN AL MENOS UNA TIENDA:', len(J), 'de', len(A.MODELOS))
print(Counter(sum(i in h for h in todo.values()) for i in J))
