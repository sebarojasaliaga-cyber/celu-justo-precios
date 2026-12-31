"""Base propia de precios de Celu Justo: lee Hites, ABC, Entel, MacOnline y WOM una vez al día. NO la usa celujusto.cl todavía.

Reglas de trato:
- Se identifica con nombre y dirección (UA), respeta robots.txt y espera PAUSA segundos entre consultas.
- Si una tienda bloquea (403 o 429), se deja de consultar ese día. No se intenta de otra forma.
- Si una tienda pide no ser leída, se saca de aquí.
Entel: solo el "Precio General" de versiones con stock; nunca la "Oferta Online", que es para quienes tienen plan.
MacOnline: precio de cada versión con stock, sin las de "Tránsito Internacional" (se entregan después).
WOM: solo el precio "Prepago, sin contrato" (standard) con stock; nunca el de plan, portabilidad ni renovación.
Su servidor store-srv.wom.cl prohíbe los programas: no se usa."""
import gzip, json, os, re, sys, time, urllib.error, urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import actualizar_precios as A

D = os.path.join(RAIZ, 'base')
UA = 'CeluJustoBot/0.1 (+https://celujusto.cl)'
PAUSA, MAX, GUARDA, DIAS = 3, 3, 2, 60
REF = {'s25': 899990, 'hx7ep': 399990}  # precios de referencia puestos al día
ACC = re.compile(r'carcasa|lamina|mica|funda|soporte|cargador|cable|vidrio|protector|correa|audifono|reloj|watch|buds|repuesto|pantalla-|bateria-|case|cover|'
                 r'reacondicionado|reac|usado|tablet|tab-|semi|open-box|adaptador|holder|kit|power-bank|stylus|lapiz|hidrogel|glass|monitor|notebook|pad-|'
                 r'smart-tv|perfume|rugged|rugerizad|ulefone|doogee|parlante|refurb')
ES = re.compile(r'celular|smartphone|iphone|galaxy|motorola|moto-|xiaomi|redmi|poco|honor|oppo|vivo|huawei|nubia|zte|nothing|tecno|infinix|pixel')
OFICIAL = {'', 'Hites', 'Samsung', 'Motorola', 'Vivo Smartphone', 'Honor', 'Xiaomi', 'Oppo', 'Huawei'}  # en Hites: Hites y marcas


class Bloqueo(Exception):
    pass


def pedir(url):
    time.sleep(PAUSA)
    r = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'es-CL'})
    try:
        with urllib.request.urlopen(r, timeout=45) as x:
            b = x.read()
            return x.status, (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429):
            raise Bloqueo(e.code)
        return e.code, ''
    except Exception as e:
        return type(e).__name__, ''


def reglas(txt):
    out, act, prev = [], False, False
    for l in txt.splitlines():
        l = l.split('#')[0].strip()
        if ':' not in l:
            continue
        k, v = (x.strip() for x in l.split(':', 1))
        k = k.lower()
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


# Nombres parecidos que son otro celular
OTRO = {'r15c': r'5g', 'nn5': r'motorola|edge', 'nn5gt': r'motorola|edge', 'oa5': r'a5\d', 'a17': r'oppo', 'a17l': r'oppo', 'rn14p': r'pro ?(plus|\+)'}


def modelos_de(slug):
    if ACC.search(slug):
        return []
    n = re.sub(r'[-/_]', ' ', slug)
    return [i for i, m in A.MODELOS.items() if A.nombre_ok(n, m) and not (i in OTRO and re.search(OTRO[i], n))]


def en_rango(p, i):
    m = A.MODELOS[i]
    return A.rango_ok(p, {**m, 'ref': REF[i]} if i in REF else m)


num = lambda s: int(re.sub(r'\D', '', s))
locs = lambda x: re.findall(r'<loc>\s*(?:<!\[CDATA\[)?([^<\]\s]+)', x)


def direcciones(base, es_mapa):
    """Direcciones del mapa del sitio que robots.txt deja leer."""
    s, rob = pedir(base + '/robots.txt')
    if s != 200:
        raise Bloqueo(s)
    regs, urls = reglas(rob), []
    for sm in re.findall(r'(?im)^sitemap:\s*(\S+)', rob):
        for u in locs(pedir(sm)[1]):
            if es_mapa(u) and permitido(u, regs):
                urls += locs(pedir(u)[1])
    return [u for u in dict.fromkeys(urls) if permitido(u, regs)]


def texto(h):
    v = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', v))


def retail(tienda, base, propio):
    hallo = {}
    for u in direcciones(base, lambda u: 'product' in u):
        l = u.lower()
        if ES.search(l) and re.search(propio, u):
            for i in modelos_de(re.sub(r'^https?://[^/]+/', '', l)):
                hallo.setdefault(i, []).append(u)
    res, fuera = {}, Counter()
    for i in sorted(hallo):
        for u in sorted(hallo[i], reverse=True)[:MAX]:
            s, h = pedir(u)
            if s != 200:
                fuera['error'] += 1
                continue
            vis = texto(h)
            ld = ' '.join(re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', h, re.S))
            p = re.search(r'"price"\s*:\s*"?(\d{5,8})', ld)
            n, c = int(p.group(1)) if p else 0, 0
            if 'InStock' not in h or 'OutOfStock' in ld:
                fuera['sin stock'] += 1
                continue
            if tienda == 'Hites':
                v = re.search(r'Vendido por:? ([A-Za-z0-9 .&]{2,25}?)(?= \d| \$| SKU|  |$)', vis)
                if (v.group(1).replace(' Price reduced from', '').strip() if v else '') not in OFICIAL:
                    fuera['otro vendedor'] += 1
                    continue
                m = re.search(r'\$([\d.]+) (?:\d+% )?\$([\d.]+) TODO MEDIO DE PAGO', vis)
                if m and 'Con tu Tarjeta Hites' in vis:
                    c, n = num(m.group(1)), num(m.group(2))
            else:
                m = re.search(r'Internet \$([\d.]+)', vis)
                n = num(m.group(1)) if m else n
            if not n or not en_rango(n, i):
                fuera['precio raro'] += 1
                print('   revisar', tienda, i, n, u)
                continue
            if i not in res or n < res[i]['price']:
                res[i] = {'store': tienda, 'price': n, 'url': u}
                if n * .5 <= c <= n * .99:
                    res[i].update(card=c, cardName='Tarjeta ' + tienda)
    return res, fuera


def entel():
    ids = {}
    for u in direcciones('https://miportal.entel.cl', lambda u: u.endswith('.xml')):
        if '/celulares/' in u:
            ids.setdefault(u.rsplit('/', 1)[-1], []).append(u)
    hallo = {}
    for us in ids.values():
        if not re.search('seminuevo|reacond|refurb', ' '.join(us)):
            for i in modelos_de(min((u.split('/')[-2] for u in us), key=len).lower()):
                hallo.setdefault(i, []).append(us[0])
    res, fuera = {}, Counter()
    for i in sorted(hallo):
        for u in hallo[i][:4]:
            s, h = pedir(u)
            g = lambda k: (re.findall(r'property="%s"\s*content="([^"]*)"' % k, h) or [''])[0]
            if s != 200 or re.search(r'(?i)seminuevo|reacond|\+ ?(tv|sound tower)', g('og:title')):
                fuera['error o pack'] += 1
                continue
            pr = [round(float(x)) for x in re.findall(r'"available"\s*:\s*true\s*,\s*"skuPrice"\s*:\s*"?([\d.]+)', h)]
            if 'in Stock' not in g('product:availability') or not pr:
                fuera['sin stock'] += 1
                continue
            if not en_rango(min(pr), i):
                fuera['precio raro'] += 1
                print('   revisar Entel', i, min(pr), u)
                continue
            if i not in res or min(pr) < res[i]['price']:
                res[i] = {'store': 'Entel', 'price': min(pr), 'url': u}
    return res, fuera


MAC = {'iphone-18-pro-max': 'i18pm', 'iphone-18-pro': 'i18p', 'iphone-duo': 'idu', 'iphone-17-pro-max': 'i17pm', 'iphone-17-pro': 'i17p',
       'iphone-air': 'iair', 'iphone-17': 'i17', 'iphone-17e': 'i17e', 'iphone-16': 'i16', 'iphone-16e': 'i16e', 'iphone-15': 'i15'}
MAC_V = re.compile(r'"sku":"([^"]+)","in_stock":(true|false),"name":"([^"]+)","raw_price":([\d.]+)')


def maconline():
    base = 'https://www.maconline.com'
    s, rob = pedir(base + '/robots.txt')
    if s != 200:
        raise Bloqueo(s)
    regs, res, fuera = reglas(rob), {}, Counter()
    for slug, i in MAC.items():
        u = f'{base}/products/{slug}'
        if i not in A.MODELOS or not permitido(u, regs):
            fuera['no permitido'] += 1
            continue
        s, h = pedir(u)
        vs = {v[0]: v for v in MAC_V.findall(h)}.values()
        if s != 200 or not vs:
            fuera['error o cambió la página'] += 1
            continue
        pr = [(round(float(p)), sku, n) for sku, st, n, p in vs if st == 'true' and not re.search(r'(?i)tr.{1,6}nsito|preventa', n)]
        if not pr:
            fuera['sin stock'] += 1
            continue
        p, sku, n = min(pr)
        if not en_rango(p, i):
            fuera['precio raro'] += 1
            print('   revisar MacOnline', i, p, u)
            continue
        gb = re.search(r'(\d+) ?(GB|TB)', n)
        res[i] = {'store': 'MacOnline', 'price': p, 'url': f'{u}#default_sku={sku}'}
        if gb:
            res[i]['gb'] = int(gb.group(1)) * (1024 if gb.group(2) == 'TB' else 1)
    return res, fuera


def wom():
    base = 'https://store.wom.cl'
    s, rob = pedir(base + '/robots.txt')
    if s != 200:
        raise Bloqueo(s)
    regs, fuera, res = reglas(rob), Counter(), {}
    dirs = {}
    for sm in re.findall(r'(?im)^sitemap:\s*(\S+)', rob):
        for u in locs(pedir(sm)[1]):
            m = re.match(re.escape(base) + r'/equipos/([^/]+)/[^/]+$', u)
            if m and m[1] != 'new':
                dirs.setdefault(m[1], u)
    lista = base + '/page-data/equipos/prepago/page-data.json'
    if not permitido(lista, regs) or not permitido(base + '/ss/1.json', regs):
        raise Bloqueo('robots.txt')
    s, t = pedir(lista)
    cand = {}
    for n in json.loads(t)['result']['data']['allContentfulPhone']['nodes'] if s == 200 else []:
        for i in modelos_de(n['name'].lower().replace(' ', '-')):
            for v in n['productVariations'] or []:
                try:
                    d = json.loads(json.loads(v['context']['context'])['graphql_data'])
                    o = d['productOfferingPrice']
                    o = o['standard'] if isinstance(o, dict) else next(x for x in o if x.get('salesScenario') == 'standard')
                    p = round(float(next(q['price']['value'] for q in o['relatedPrice'] if q['priceType'] == 'price')))
                    sku = d['offerCode']
                except (KeyError, TypeError, ValueError, StopIteration):
                    fuera['sin precio de prepago'] += 1
                    continue
                if n['referenceId'] in dirs:
                    cand.setdefault(i, []).append((p, ' con ' in n['name'].lower(), sku, dirs[n['referenceId']], n['name']))
    for i in sorted(cand):
        for p, _, sku, u, n in sorted(cand[i])[:8]:
            if not en_rango(p, i):
                fuera['precio raro'] += 1
                print('   revisar WOM', i, p, n)
                continue
            s, t = pedir(f"{base}/ss/{sku.replace('.', '_')}.json")
            try:
                d = json.loads(t)
            except ValueError:
                fuera['sin dato de stock'] += 1
                continue
            if os.environ.get('VER'):
                print('   ', i, p, n, json.dumps(d)[:300])
            inv = d.get('inventory') or {}
            if inv.get('isInStock') is True and d.get('isSellable') is not False:
                res[i] = {'store': 'WOM', 'price': p, 'url': u}
                gb = re.search(r'(\d+) ?(GB|TB)\b', n)
                if gb:
                    res[i]['gb'] = int(gb[1]) * (1024 if gb[2] == 'TB' else 1)
                break
            fuera['sin stock'] += 1
    return res, fuera


def cargar(f):
    try:
        return json.load(open(os.path.join(D, f), encoding='utf-8'))
    except FileNotFoundError:
        return {}


def guardar(f, d):
    json.dump(d, open(os.path.join(D, f), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)


def main():
    hoy = date.today().isoformat()
    LEE = {'Hites': lambda: retail('Hites', 'https://www.hites.com', r'-\d{6,}\.html$'),
           'ABC': lambda: retail('ABC', 'https://www.abc.cl', r'/\d{6,}\.html$'), 'Entel': entel, 'MacOnline': maconline, 'WOM': wom}
    leido, estado = {}, {}
    for t, f in LEE.items():
        t0 = time.time()
        try:
            res, fuera = f()
            if len(res) < (5 if t == 'MacOnline' else 10):  # cambió la página o falló a medias: no se borra lo anterior
                raise ValueError(f'solo {len(res)} modelos')
            leido[t], estado[t] = res, f'{len(res)} modelos'
            print(f'{t}: {len(res)} modelos, fuera {dict(fuera)}, {time.time() - t0:.0f} s')
        except Bloqueo as e:
            estado[t] = f'bloqueada ({e})'
            print(f'::warning::{t} no dejó leer ({e}). No se insiste.')
        except Exception as e:
            estado[t] = f'falló ({type(e).__name__}: {e})'
            print(f'::warning::{t} falló: {type(e).__name__}: {e}')
    if not leido:
        print('Ninguna tienda respondió: no se guarda nada.')
        sys.exit(1)
    antes = cargar('prices.json').get('phones', {})
    limite = (date.today() - timedelta(days=GUARDA)).isoformat()
    ph, H, HT, HC = {}, cargar('historial.json'), cargar('historial_tiendas.json'), cargar('historial_tarjeta.json')
    for i in A.MODELOS:
        of = [{**leido[t][i], 'date': hoy} for t in leido if i in leido[t]]
        of += [o for o in antes.get(i, {}).get('offers', []) if o['store'] not in leido and o['date'] >= limite]
        of.sort(key=lambda o: o['price'])
        ph[i] = {'stock': bool(of), 'revisado': hoy, 'offers': of}
        frescas = [o for o in of if o['date'] == hoy]
        if frescas:
            H.setdefault(i, {})[hoy] = frescas[0]['price']
            HT.setdefault(i, {})[hoy] = [frescas[0]['store'], frescas[0]['price']]
            tj = [o for o in frescas if o.get('card') and o['card'] < frescas[0]['price']]
            if tj:
                m = min(tj, key=lambda o: o['card'])
                HC.setdefault(i, {})[hoy] = [m['cardName'], m['card'], m['store']]
    corte = (date.today() - timedelta(days=DIAS)).isoformat()
    for d in (H, HT, HC):
        for i in list(d):
            d[i] = {k: v for k, v in d[i].items() if k > corte}
    guardar('prices.json', {'actualizado': hoy, 'hora': datetime.now().strftime('%Y-%m-%dT%H:%M'), 'tiendas': estado, 'phones': ph})
    guardar('historial.json', H)
    guardar('historial_tiendas.json', HT)
    guardar('historial_tarjeta.json', HC)
    print(f'Con precio: {sum(p["stock"] for p in ph.values())} de {len(ph)}')


if __name__ == '__main__':
    main()
