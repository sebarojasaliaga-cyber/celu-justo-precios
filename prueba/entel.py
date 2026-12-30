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
s, rob = pedir(B + '/robots.txt'); regs = reglas(rob)
s, x = pedir(re.findall(r'(?im)^sitemap:\s*(\S+)', rob)[0]); mapas = re.findall(r'<loc>\s*([^<\s]+)', x)
urls = []
for u in mapas:
    s, x = pedir(u); urls += re.findall(r'<loc>\s*([^<\s]+)', x)
prod = [u for u in dict.fromkeys(urls) if '/celulares/' in u and permitido(u, regs)]
ids = {}
for u in prod: ids.setdefault(u.rsplit('/', 1)[-1], []).append(u)
print('FICHAS', len(prod), 'PRODUCTOS', len(ids))

hallo = {}
for i, us in ids.items():
    if re.search('seminuevo|reacond|refurb', ' '.join(us)): continue
    slug = min((u.split('/')[-2] for u in us), key=len)
    for m in modelos_de('https://x/' + slug): hallo.setdefault(m, []).append(us[0])
print('MODELOS', len(hallo), {k: len(v) for k, v in hallo.items() if len(v) > 1})
res, sin = {}, []
muestra = 0
for m in sorted(hallo):
    for u in hallo[m][:4]:
        s, h = pedir(u)
        if s in (403, 429): print('BLOQUEA', s); raise SystemExit
        if s != 200: print('error', s, u); continue
        g = lambda k: (re.findall(r'property="%s"\s*content="([^"]*)"' % k, h) or [''])[0]
        tit, disp = g('og:title'), g('product:availability')
        sk = [round(float(x)) for x in re.findall(r'"available"\s*:\s*true\s*,\s*"skuPrice"\s*:\s*"?([\d.]+)', h)]
        ref = [round(float(x)) for x in re.findall(r'"(?:referencePrice|listPrice)"\s*:\s*"?([\d.]+)', h) if float(x) > 30000]
        if False:
            muestra += 1
            for k in [x.start() for x in re.finditer('"skuPrice"', h)][:2]: print('  MUESTRA', m, re.sub(r'\s+', ' ', h[max(0, k - 700):k + 500]))
        if re.search('(?i)seminuevo|reacond|\\+ ?(tv|sound tower)', tit): continue
        n = min(sk or [0])
        ok = 'in Stock' in disp and n and A.rango_ok(n, A.MODELOS[m])
        print('  E', m, '|', tit[:60], '|', disp, '|', sorted(set(sk)), sorted(set(ref))[:3], '' if ok else 'NO')
        if ok and (m not in res or n < res[m][0]): res[m] = (n, 0, 'Entel', u)
        elif not ok: sin.append(m)
print('** Entel:', len(res), 'modelos con precio general y stock')
print('JSON ' + json.dumps({'Entel': res}, ensure_ascii=False))
