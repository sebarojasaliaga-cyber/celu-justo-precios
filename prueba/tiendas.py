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


ES = re.compile(r'celular|smartphone|iphone|galaxy|motorola|moto-|xiaomi|redmi|poco|honor|oppo|vivo|huawei|nubia|zte|nothing|tecno|infinix|pixel')
OFICIAL = {'', 'Hites', 'Samsung', 'Motorola', 'Vivo Smartphone', 'Honor', 'Xiaomi', 'Oppo', 'Huawei'}  # en Hites, solo Hites y marcas
MAX = 3  # publicaciones por modelo y tienda, para no cargar los sitios
AB = [0]
num = lambda s: int(re.sub(r'\D', '', s))


def precio(t, h):
    """(precio normal, con tarjeta, hay stock, vendedor) desde la ficha."""
    vis = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S)
    vis = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', vis))
    ld = ' '.join(d for d in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', h, re.S))
    P = re.search(r'"price"\s*:\s*"?(\d{5,8})', ld)
    v = re.search(r'Vendido por:? ([A-Za-z0-9 .&]{2,25}?)(?= \d| \$| SKU|  |$)', vis)
    st = 'InStock' in h and 'OutOfStock' not in ld
    n = int(P.group(1)) if P else 0
    c = 0
    if t == 'Hites':
        m = re.search(r'\$([\d.]+) (?:\d+% )?\$([\d.]+) TODO MEDIO DE PAGO', vis)
        if m and 'Con tu Tarjeta Hites' in vis: c, n = num(m.group(1)), num(m.group(2))
    if t == 'ABC':
        m = re.search(r'Internet \$([\d.]+)', vis); n = num(m.group(1)) if m else n
        m = re.search(r'\$([\d.]+)[^$]{0,40}(?:Tarjeta abc|TARJETA ABC)|(?:Tarjeta abc|TARJETA ABC)[^$]{0,25}\$([\d.]+)', vis); c = num(m.group(1) or m.group(2)) if m else 0
    if t == 'Paris':
        m = re.search(r'\$ ?([\d.]+)[^$]{0,60}(?:Tarjeta Cencosud)', vis); c = num(m.group(1)) if m else 0
    if t == 'ABC' and AB[0] < 3:
        AB[0] += 1
        for k in [x.start() for x in re.finditer(r'(?i)tarjeta', vis)][:6]: print('   ABC-TXT', vis[max(0, k - 90):k + 90])
        for k in [x.start() for x in re.finditer(r'(?i)(tarjeta|card|abcvisa)[^<>]{0,60}price|price[^<>]{0,60}(tarjeta|card)', h)][:5]: print('   ABC-HTML', re.sub(r'\s+', ' ', h[max(0, k - 60):k + 260]))
    return n, (c if n * .5 <= c <= n * .99 else 0), st, (v.group(1).strip() if v else '')


todo = {}
for t, base in TIENDAS.items():
    t0 = time.time()
    s, rob = pedir(base + '/robots.txt')
    regs = reglas(rob)
    mapas = []
    for sm in re.findall(r'(?im)^sitemap:\s*(\S+)', rob):
        s2, x = pedir(sm)
        l = re.findall(r'<loc>\s*(?:<!\[CDATA\[)?([^<\]]+)', x)
        mapas += [u for u in l if 'product' in u]
        print(f'\n{t}: robots {s}, mapa {s2}, {len(x)} letras, {len(l)} direcciones')
    urls = set()
    for u in mapas:
        if permitido(u, regs):
            s, x = pedir(u)
            if s != 200:
                print(t, 'mapa', s); break
            urls.update(re.findall(r'<loc>\s*(?:<!\[CDATA\[)?([^<\]]+)', x))
    hallo = {}
    for u in urls:
        if ES.search(u.lower()) and re.search(PROPIO[t], u) and permitido(u, regs):
            for i in modelos_de(u):
                hallo.setdefault(i, []).append(u)
    print(f'== {t}: {len(mapas)} mapas, {len(urls)} paginas, {len(hallo)} modelos nuestros, {sum(map(len, hallo.values()))} publicaciones')
    res, fuera, mal = {}, Counter(), 0
    for i in sorted(hallo):
        for u in sorted(hallo[i], reverse=True)[:MAX]:
            s, h = pedir(u)
            if s in (403, 429):
                mal += 1
                if mal > 2: print(t, 'bloquea', s); break
                continue
            if s != 200: fuera[f'error {s}'] += 1; continue
            n, c, st, v = precio(t, h)
            if not n: fuera['sin precio'] += 1; continue
            v = v.replace(' Price reduced from', '')
            if t == 'Hites' and v not in OFICIAL: fuera['otro vendedor'] += 1; continue
            if not st: fuera['sin stock'] += 1; continue
            if not A.rango_ok(n, A.MODELOS[i]): fuera['precio raro'] += 1; print('   raro', i, n, u); continue
            if i not in res or n < res[i][0]: res[i] = (n, c, v, u)
        if mal > 2: break
    todo[t] = res
    print(f'** {t}: {len(res)} modelos con precio y stock, {sum(1 for r in res.values() if r[1])} con precio de tarjeta, quedaron fuera {dict(fuera)}, {time.time() - t0:.0f} s')
    print('JSON ' + json.dumps({t: res}, ensure_ascii=False))
J = set().union(*[set(h) for h in todo.values()])
print('\nMODELOS CON PRECIO:', len(J), 'de', len(A.MODELOS), Counter(sum(i in h for h in todo.values()) for i in J))
