"""Crea una página por celular con los precios del momento, la lista completa, sitemap.xml y robots.txt.
Uso: python3 paginas/generar.py SALIDA [--base https://celujusto.cl]
Lee paginas/fichas.json (datos fijos), prices.json e historial.json (precios)."""
import json, os, re, shutil, sys
from html import escape as e
from datetime import date
from urllib.parse import quote
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://celujusto.cl'
MES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()
SIN_TARJETA = {'Entel', 'Movistar', 'Claro', 'WOM'}
LOGO = ('<svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0A84FF"/><stop offset="1" stop-color="#6B3BFF"/></linearGradient></defs>'
        '<rect width="32" height="32" rx="9" fill="url(#g)"/><rect x="10" y="6" width="12" height="20" rx="3" fill="none" stroke="#fff" stroke-width="2"/><path d="m12.6 16.2 2.3 2.3 4.6-4.8" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def cargar(n):
    return json.load(open(os.path.join(R, n), encoding='utf-8'))


ICO = cargar('paginas/iconos.json')


def pesos(n):
    return '$' + f'{int(n):,}'.replace(',', '.')


def num(v):
    return f'{v:.1f}'.replace('.', ',')


def fecha(d):
    a, m, x = d.split('-')
    return f'{int(x)} de {MES[int(m) - 1]}'


def tienda(s):
    return 'Mercado Libre' if s == 'MercadoLibre' else s


def corta(t, n=190):
    """Deja frases completas hasta unos n caracteres."""
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) <= n:
        return t
    out = ''
    for f in re.split(r'(?<=[.;]) (?=[A-ZÁÉÍÓÚÑ0-9])', t):
        if out and len(out) + len(f) > n:
            break
        out += (' ' if out else '') + f
    return out.rstrip(';')


def url_ok(u):
    return u if re.match(r'https?://', u or '') else ''


SOL = '<svg class="sol" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.5 1.5M17.2 17.2l1.5 1.5M18.7 5.3l-1.5 1.5M6.8 17.2l-1.5 1.5"/></svg>'
LUNA = '<svg class="luna" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>'
LUPA = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
# Mismo modo claro u oscuro que se eligió en la app (se guarda en el navegador); va arriba para que no parpadee
TEMA = "<script>(function(d,t){try{t=localStorage.getItem('celujusto.tema')}catch(e){}if(t!=='light'&&t!=='dark')t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';d.dataset.theme=t})(document.documentElement)</script>"


def marco(titulo, desc, ruta, cuerpo, og='og.jpg', extra=''):
    url = f'{BASE}/{ruta}'
    on = lambda x: ' class="on"' if x else ''
    vs = ruta == 'comparaciones' or '-vs-' in ruta
    return f'''<!doctype html>
<html lang="es-CL"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titulo)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Celu Justo"><meta property="og:locale" content="es_CL"><meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}/{og}">
<meta name="theme-color" content="#F5F5F7" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#000" media="(prefers-color-scheme: dark)">
{TEMA}<link rel="stylesheet" href="paginas/estilo.css"><script src="paginas/pagina.js" defer></script>{extra}</head><body>
<header><a class="logo" href="./" aria-label="Ir al inicio">{LOGO}<span>Celu<em>Justo</em></span></a><nav><a class="cta" href="./#preguntas">Encontrar mi celular</a><a href="comparaciones.html"{on(vs)}>Comparar</a><a href="./#ofertas">Ofertas</a><a href="celulares.html"{on(not vs)}>Celulares</a></nav><a class="bus" href="./#buscar" aria-label="Buscar celular">{LUPA}<span>Buscar celular</span></a><button class="tem" type="button" aria-label="Cambiar entre modo claro y oscuro" title="Modo claro u oscuro">{SOL}{LUNA}</button></header>
<main>{cuerpo}</main>
<footer><div class="fa"><div class="fb"><a class="logo" href="./">{LOGO}<span>Celu <em>Justo</em></span></a><p>El celular justo para ti, con reseñas reales y precios de hoy en tiendas chilenas.</p></div>
<div class="fc"><h4>Explorar</h4><a href="./#preguntas">Encontrar mi celular</a><a href="comparaciones.html">Comparar celulares</a><a href="./#ofertas">Ofertas de hoy</a><a href="celulares.html">Todos los celulares</a></div>
<div class="fc"><h4>Celu Justo</h4><a href="privacidad.html">Privacidad y contacto</a></div></div>
<div class="fz"><p>Precios de tiendas chilenas vía SoloTodo. Confirma precio, stock y garantía en la tienda antes de comprar.</p><p>© 2026 Celu Justo · Hecho en Chile</p></div></footer>
</body></html>'''


def curva(h):
    """Línea con el precio más bajo de cada día."""
    d = sorted(h.items())[-30:]
    if len(d) < 5:
        return ''
    v = [x[1] for x in d]
    lo, hi = min(v), max(v)
    if hi == lo:
        return f'<p>El precio más bajo no ha cambiado desde el {fecha(d[0][0])}: <b>{pesos(lo)}</b>.</p>'
    W, H = 600, 120
    X = lambda i: round(8 + i * (W - 16) / (len(v) - 1), 1)
    Y = lambda p: round(12 + (hi - p) * (H - 24) / (hi - lo), 1)
    pts = f'M{X(0)} {Y(v[0])}' + ''.join(f'H{X(i)}V{Y(v[i])}' for i in range(1, len(v)))
    dl = [x for x in d if x[1] == lo][-1][0]
    est = f'Hoy está en su precio más bajo desde el {fecha(d[0][0])}.' if v[-1] == lo else f'Llegó a {pesos(lo)} el {fecha(dl)}. Hoy está {pesos(v[-1] - lo)} más caro.'
    return (f'<p>{est}</p><svg class="cur" viewBox="0 0 {W} {H}" role="img" aria-label="Precio más bajo de cada día"><path d="{pts}"/><circle cx="{X(len(v) - 1)}" cy="{Y(v[-1])}" r="6"/></svg>'
            f'<dl class="mm"><div><dt>Más bajo</dt><dd>{pesos(lo)}<small>{fecha(dl)}</small></dd></div><div><dt>Más alto</dt><dd>{pesos(hi)}</dd></div><div><dt>Hoy</dt><dd>{pesos(v[-1])}</dd></div></dl>')


def corto(c):
    return c['nombre'] if c['marca'] == 'Motorola' else c['corto']


def donde(s):
    m = re.search(r'\(([^)]+)\)', s)
    return m.group(1) if m else s


def tarjeta(x, pie=''):
    return (f'<article><a class="rf" href="{x["slug"]}.html"><img src="img/{x["id"]}.webp" alt="" loading="lazy" width="72" height="88">'
            f'<span><b>{e(corto(x))}</b>{pesos(x["p"])} · nota {num(x["nota"])}</span></a>{pie}</article>')


def dir_vs(a, b):
    return f'{a["slug"]}-vs-{b["slug"]}'


ORD_V = [('barato', 'price'), ('foto|zoom|tele', 'cam'), ('pantalla|brillo', 'pan'), ('potente', 'rend'), ('bater|dura', 'bat'), ('carga', 'bat'), ('agua', 'res'), ('liviano', 'peso'), ('delgado', 'peso'), ('software', 'act'), ('actualiz', 'act')]
VISTO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>'
FLECHA = '<svg class="ptv" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>'
WSP = '<svg width="18" height="18" viewBox="0 0 24 24" fill="#25D366" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2c-1.5 0-3-.4-4.3-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.2.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.4.1-.6.3-.2.2-.8.8-.8 2s.8 2.3.9 2.5c.1.2 1.6 2.5 4 3.5 1.5.6 2 .7 2.8.6.4-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3z"/></svg>'
CADENA = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>'


def lugar(t):
    return next((i for i, (r, _) in enumerate(ORD_V) if re.search(r, t, re.I)), 99)


def juntar(v, ra, rb, f):
    """Lo que va junto se dice una sola vez, igual que en la app."""
    x = next((z for z in v if re.search(ra, z[0], re.I)), None)
    y = next((z for z in v if re.search(rb, z[0], re.I)), None)
    return [f(x, y) if z is x else z for z in v if z is not y] if x and y and x is not y else v


def comparacion(q, a, b, vs, hoy):
    """Página "A vs B" con la misma vista de comparación de la app. a y b traen 'p' (precio) o None si hoy no están a la venta."""
    ico, ka, kb = ICO['ic'], corto(a), corto(b)
    hay = a.get('p') and b.get('p')
    dn = round(a['nota'] - b['nota'], 1)
    g, o = (a, b) if dn >= 0 else (b, a)  # mejor nota y el otro
    kg, ko = corto(g), corto(o)
    par = abs(dn) < .2
    nv = {x['k']: x['v'] for x in o['notas']}
    gana = [x['n'].lower() for x in sorted(g['notas'], key=lambda x: nv[x['k']] - x['v']) if x['v'] - nv[x['k']] >= .5][:3]
    en = f' Se nota sobre todo en {" y ".join([", ".join(gana[:-1]), gana[-1]] if len(gana) > 1 else gana)}.' if gana else ''
    if hay:
        d = g['p'] - o['p']
        if par and d:
            ba, ca = (g, o) if d < 0 else (o, g)
            v = f'El {corto(ba)} cuesta {pesos(abs(d))} menos, así que conviene ese, a menos que te importe algo puntual del {corto(ca)}.'
        elif par:
            v = 'También en precio. Elige por lo que más uses.'
        elif d <= 0:
            v = 'Tiene mejor nota ' + (f'y además cuesta {pesos(-d)} menos: es la compra más clara.' if d else 'y cuesta lo mismo: es la compra más clara.') + en
        else:
            v = f'Tiene mejor nota, pero cuesta {pesos(d)} más ({round(100 * d / o["p"])}%).{en} Si eso no te importa tanto, el {ko} te ahorra esa plata.'
    else:
        v = ('Elige según lo que más te importa.' if par else f'Tiene mejor nota.{en}') + ' Hoy al menos uno no está a la venta en las tiendas que revisamos.'

    def lado(c):
        cl = ' par' if par else ' gana' if c is g else ''
        pr = f'<small>desde</small> {pesos(c["p"])}' if c.get('p') else 'Sin stock hoy'
        return (f'<div class="vmc{cl}"><a class="vmp" href="{c["slug"]}.html"><img src="img/{c["id"]}.webp" alt="{e(c["nombre"])}"></a><div class="vmt">'
                + ('<span class="vmb">Mejor<i> en general</i></span>' if c is g and not par else '')
                + f'<a class="vmn" href="{c["slug"]}.html">{e(corto(c))}</a><span class="vmo"><b>{num(c["nota"])}</b><small>/10</small></span><span class="vmr">{pr}</span></div></div>')

    def razones(c, l, otro, k):
        l = juntar([list(x) for x in l], 'dura más', '^Batería .*más grande', lambda x, y: [x[0], x[1].replace(' de uso activo (GSMArena)', '') + ' · ' + y[1]])
        l = juntar(l, 'más liviano', 'más delgado', lambda x, y: [x[0] + ' y más delgado', x[1] + ' · ' + y[1]])
        if hay and c['p'] < otro['p']:
            l = l[:k - 1] + [[f'{pesos(otro["p"] - c["p"])} más barato', f'{pesos(c["p"])} vs {pesos(otro["p"])} hoy']]
        l = sorted(l[:k], key=lambda x: lugar(x[0]))
        return '<ul>' + ''.join(f'<li>{ico[ORD_V[lugar(x)][1]] if lugar(x) < 99 else VISTO}<span><b>{e(x)}</b><small>{e(y)}</small></span></li>' for x, y in l) + '</ul>' if l else ''
    if par:
        lad = lambda c, l, x: f'<div class="vmd"><h3>A favor del {e(corto(c))}</h3>{razones(c, l, x, 5) or "<p>Sin ventajas claras.</p>"}</div>'
        rz = f'<h2>Están muy parejos</h2><p class="vmi">{e(v)}</p><div class="vmds">{lad(a, q["va"], b)}{lad(b, q["vb"], a)}</div>'
    else:
        lg, lo = (q['va'], q['vb']) if g is a else (q['vb'], q['va'])
        ro = razones(o, lo, g, 3)
        rz = (f'<h2>Por qué gana el {e(kg)}</h2><p class="vmi">{e(v)}</p>{razones(g, lg, o, 6)}<div class="vmd">'
              + (f'<h3>A favor del {e(ko)}</h3>{ro}' if ro else f'<p>El {e(ko)} no tiene ventajas claras frente al {e(kg)}.</p>') + '</div>')

    def fila(k, n, va, vb, w, sub, pre, det):
        cel = lambda x, y: f'<span class="ptn{" pr" if pre else ""}{" w" if y else ""}">{x}</span>'
        return (f'<details class="ptf"><summary class="ptr"><span class="ptc">{ico[k]}<span><b>{n}</b><small>{e(sub)}</small></span></span>{cel(va, w == 0)}{cel(vb, w == 1)}{FLECHA}</summary><div class="xp">'
                + ''.join(f'<p><b>{e(x)}</b>{e(y)}</p>' for x, y in zip((ka, kb), det)) + '</div></details>')
    fl = ''
    if hay:
        dp = b['p'] - a['p']
        def dt(c):
            m = len(c['of'])
            return f'Mejor precio en {tienda(c["of"][0]["store"])}.' + (f' Hay {m} tiendas, hasta {pesos(c["of"][-1]["price"])}.' if m > 1 else '')
        fl = fila('price', 'Precio', pesos(a['p']), pesos(b['p']), -1 if not dp else int(dp < 0), f'{pesos(abs(dp))} de diferencia' if dp else 'Cuestan lo mismo', 1, (dt(a), dt(b)))
    na, nb = [{x['k']: x for x in c['notas']} for c in (a, b)]
    cat = []
    for k in ('cam', 'bat', 'rend', 'pan', 'act', 'res'):
        x, y = na[k], nb[k]
        df = round(x['v'] - y['v'], 1)
        w = -1 if abs(df) < .3 else int(df < 0)
        cat.append((w < 0, fila(k, x['n'], num(x['v']), num(y['v']), w, 'Parejos' if w < 0 else f'Gana el {(ka, kb)[w]}', 0, [corta(z['t'], 260) or 'Nota según su ficha técnica.' for z in (x, y)])))
    fl += ''.join(z for _, z in sorted(cat, key=lambda z: z[0]))

    def tiendas(c, i):
        of = c.get('of') or []
        li = ''
        for j, x in enumerate(of[:4]):
            u, cl = url_ok(x.get('url')), 'vspo vsbar' if j == 0 else 'vspo'
            ab, ci = (f'<a class="{cl}" href="{e(u)}" target="_blank" rel="noopener nofollow">', '</a>') if u else (f'<div class="{cl}">', '</div>')
            s = tienda(x['store'])
            lg = ICO['tiendas'].get(x['store']) or f'<span class="tbad" style="--tb:#5F6068;--tf:#fff" aria-hidden="true"><b>{e(s[0])}</b></span>'
            li += f'{ab}<span class="tst">{lg}<span>{e(s)}</span></span><b>{pesos(x["price"])}</b>{ci}'
        mas = f'<a class="vsmore" href="{c["slug"]}.html">Ver las {len(of)} tiendas ›</a>' if len(of) > 4 else ''
        return f'<div class="vspc"><h3>{ICO["mk"][i]}<span>{e(corto(c))}</span></h3>{li or "<p>Sin precios hoy</p>"}{mas}</div>'
    cab = lambda c, i: f'<div class="vshd"><img src="img/{c["id"]}.webp" alt="" loading="lazy">{ICO["mk"][i]}<span>{e(corto(c))}</span></div>'
    otras = [(x, y) for x, y in vs if (x['id'], y['id']) != (a['id'], b['id']) and {x['id'], y['id']} & {a['id'], b['id']}][:6]
    ot = ''.join(f'<a href="{dir_vs(x, y)}.html">{e(corto(x))} vs {e(corto(y))}</a>' for x, y in otras)
    link = f'{BASE}/{dir_vs(a, b)}'
    mini = lambda c: f'<b><i><img src="img/{c["id"]}.webp" alt="" loading="lazy"></i>{e(corto(c))}</b>'
    cu = f'''<div class="sub"><a class="vol" href="comparaciones.html">‹ Comparaciones</a><h1>{e(ka)} vs {e(kb)}</h1></div>
<section class="vm"><div class="vmg">{lado(a)}<span class="vmx" aria-hidden="true">VS</span>{lado(b)}</div><div class="vmw">{rz}<p class="vsq">¿Y para ti? <a href="./#preguntas">Responde 6 preguntas y te decimos&nbsp;›</a></p></div></section>
<div class="vsshare"><a class="btn vsnew" href="./#comparar">Nueva comparación</a><a class="btn" href="https://wa.me/?text={quote(f"{ka} vs {kb}: mira la comparación en Celu Justo {link}")}" target="_blank" rel="noopener">{WSP}Compartir</a><button class="btn" type="button" data-copiar="{link}">{CADENA}<span>Copiar link</span></button></div>
<section class="ptx"><div class="pth"><h2>Puntajes por categoría</h2>{mini(a)}{mini(b)}<span></span></div>{fl}<p class="ptz">Puntajes de 0 a 10 según reseñas y pruebas. En azul, el que gana. Con menos de 0,3 de diferencia los damos por parejos. Toca una fila para ver el detalle.</p></section>
<section class="vsps"><h2>Precios de hoy</h2><div class="vsp">{tiendas(a, 0)}{tiendas(b, 1)}</div></section>
<section class="vsspec"><div class="sxbar" role="group" aria-label="Qué datos mostrar" hidden><button type="button" class="on" aria-pressed="true">Todo <small>{q["datos"]}</small></button><button type="button" aria-pressed="false">Solo diferencias <small>{q["dif"]}</small></button></div><div class="vshead"><h2>Especificaciones</h2><div class="vshg">{cab(a, 0)}{cab(b, 1)}</div></div>{q["ficha"].replace("<h4>", "<h3>").replace("</h4>", "</h3>")}</section>
<p class="tres"><a href="./#vs/{a["id"]}-{b["id"]}">Agregar un tercer celular ›</a></p>
{f'<section class="otr"><h2>Otras comparaciones</h2><p class="ind">{ot}</p></section>' if ot else ''}'''
    des = f'{ka} o {kb}: notas {num(a["nota"])} y {num(b["nota"])}' + (f', precios desde {pesos(a["p"])} y {pesos(b["p"])}' if hay else '') + ', en qué gana cada uno y cuál conviene.'
    return marco(f'{ka} vs {kb}: cuál conviene | Celu Justo', des, dir_vs(a, b), cu, f'img/{g["id"]}.png', '' if hay else '<meta name="robots" content="noindex">')


def pagina(c, of, hist, todos, hoy, vs=()):
    n, k, p = c['nombre'], corto(c), of[0]['price']
    ns = sorted(c['notas'], key=lambda x: -x['v'])
    alto, bajo, ts = ns[0], ns[-1], len(of)
    res = (f'En Chile, el {k} cuesta desde {pesos(p)} en {tienda(of[0]["store"])}'
           + (f', y lo comparamos en {ts} tiendas' if ts > 1 else ', la única tienda donde lo encontramos hoy') + '. '
           f'En Celu Justo tiene un {num(c["nota"])} de 10. Lo mejor es {alto["n"].lower()} ({num(alto["v"])}) y lo más débil, {bajo["n"].lower()} ({num(bajo["v"])}).')
    filas = ''
    for i, o in enumerate(of):
        u, t = url_ok(o.get('url')), e(tienda(o['store']))
        tar = ''
        if o.get('card') and o['store'] not in SIN_TARJETA and o['card'] >= o['price'] * .5:
            tar = f'<small>{pesos(o["card"])} {"pagando con transferencia" if o.get("cardName") == "transferencia" else "con " + e(o.get("cardName") or "tarjeta")}</small>'
        nom = f'<a href="{e(u)}" target="_blank" rel="noopener nofollow">{t}</a>' if u else t
        filas += f'<li><span>{nom}{"<i>Más barato</i>" if i == 0 and ts > 1 else ""}</span><b>{pesos(o["price"])}{tar}</b></li>'
    notas = ''.join(f'<div class="nota"><h3>{x["n"]}</h3><b>{num(x["v"])}</b><div class="bar"><i style="width:{x["v"] * 10:.0f}%"></i></div>'
                    + (f'<p>{e(corta(x["t"]))}</p>' if x['t'] else '') + '</div>' for x in c['notas'])
    col = lambda cl, ti, l: f'<div class="{cl}"><h3>{ti}</h3><ul>{"".join(f"<li>{e(x)}</li>" for x in l)}</ul></div>' if l else ''
    pc = f'<section><h2>Lo bueno y lo malo</h2><div class="pc">{col("si", "Lo bueno", c["mas"])}{col("no", "Lo malo", c["menos"])}</div></section>' if c['mas'] or c['menos'] else ''
    specs = ''.join(f'<h3>{g}</h3><dl>{"".join(f"<div><dt>{a}</dt><dd>{e(b)}</dd></div>" for a, b in l)}</dl>' for g, l in c['specs'])
    # rivales: precio parecido, mejor nota primero, y como máximo uno de su misma marca
    cand = sorted((x for x in todos if x['id'] != c['id'] and .75 * p <= x['p'] <= 1.25 * p), key=lambda x: (-x['nota'], abs(x['p'] - p)))
    riv, propia = [], 0
    for x in cand:
        if x['marca'] == c['marca']:
            if propia:
                continue
            propia = 1
        riv.append(x)
        if len(riv) == 3:
            break
    hechas = {frozenset((x['id'], y['id'])): dir_vs(x, y) + '.html' for x, y in vs}
    rv = ''.join(tarjeta(x, f'<a class="rc" href="{hechas.get(frozenset((c["id"], x["id"])), "./#vs/" + c["id"] + "-" + x["id"])}">Comparar con el {e(k)}</a>') for x in riv)
    mias = ''.join(f'<a href="{dir_vs(x, y)}.html">{e(corto(x))} vs {e(corto(y))}</a>' for x, y in vs if c['id'] in (x['id'], y['id']))
    ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': n, 'brand': {'@type': 'Brand', 'name': c['marca']},
          'image': f'{BASE}/img/{c["id"]}.png', 'description': res,
          'offers': {'@type': 'AggregateOffer', 'priceCurrency': 'CLP', 'lowPrice': p, 'highPrice': of[-1]['price'], 'offerCount': ts}}
    fu = []
    for x in c['fuentes']:
        if x['n'] not in [y['n'] for y in fu]:
            fu.append(x)
    u0, t0 = url_ok(of[0].get('url')), tienda(of[0]['store'])
    ver = f'<a class="cta" href="{e(u0)}" target="_blank" rel="noopener nofollow">Ver en {e(donde(t0))}</a>' if u0 else ''
    cuerpo = f'''<p class="mig"><a href="./">Inicio</a> › <a href="celulares.html">Celulares</a> › <a href="celulares.html#{c["marca"].lower()}">{e(c["marca"])}</a></p>
<section class="top"><div class="foto"><img src="img/{c["id"]}.webp" alt="{e(n)}"></div><div class="dat">
<h1>{e(n)}</h1><p class="res">{e(res)}</p>
<p class="pre"><small>Desde</small><b>{pesos(p)}</b><span>en {e(t0)}, revisado el {fecha(hoy)}</span></p>
<p class="bot">{ver}{'<a class="sec" href="#comparar">Comparar</a>' if rv else ''}</p></div>
<div class="gen"><b>{num(c["nota"])}</b><span>Nota general,<br> de 0 a 10</span></div></section>
<section><h2>Dónde comprarlo</h2><ul class="tie">{filas}</ul></section>
{f'<section><h2>Cómo se ha movido el precio</h2>{hist}</section>' if hist else ''}
<section><h2>Notas del {e(k)}</h2><div class="notas">{notas}</div><p class="pie">{'Este modelo tiene pocas pruebas publicadas: varias notas son estimadas según su ficha técnica.' if c['est'] else 'Las notas salen de reseñas y pruebas de expertos. Donde dice “Estimado” todavía no hay una prueba.'}</p></section>
{pc}<section><h2>Ficha técnica</h2><div class="esp">{specs}</div></section>
{f'<section id="comparar"><h2>Otros por un precio parecido</h2><div class="riv">{rv}</div></section>' if rv else ''}
{f'<section><h2>El {e(k)} frente a otros</h2><p class="ind">{mias}</p></section>' if mias else ''}
<section class="fin"><h2>¿Es para ti?</h2><p>Responde 6 preguntas y te decimos si te conviene este u otro.</p><a class="cta" href="./#preguntas">Encontrar mi celular</a></section>
{('<p class="pie">Fuentes: ' + ', '.join(f'<a href="{e(x["u"])}" target="_blank" rel="noopener">{e(x["n"])}</a>' for x in fu) + '.</p>') if fu else ''}'''
    tit = f'{n}: precio en Chile y notas | Celu Justo'
    des = f'{k} desde {pesos(p)} en {t0}. ' + (f'Compara {ts} tiendas' if ts > 1 else 'Revisa su precio') + f', su nota ({num(c["nota"])} de 10), lo bueno, lo malo y su ficha.'
    return marco(tit, des, c['slug'], cuerpo, f'img/{c["id"]}.png', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>')


def agotado(c, hoy):
    """Página para un modelo sin stock hoy: conserva la dirección, pero no se muestra en Google ni en las listas."""
    k = corto(c)
    notas = ''.join(f'<div class="nota"><h3>{x["n"]}</h3><b>{num(x["v"])}</b><div class="bar"><i style="width:{x["v"] * 10:.0f}%"></i></div></div>' for x in c['notas'])
    cu = (f'<p class="mig"><a href="./">Inicio</a> › <a href="celulares.html">Celulares</a></p><h1>{e(c["nombre"])}</h1><p class="res">Hoy no lo encontramos en las tiendas chilenas que revisamos. Los precios se revisan cada hora.</p>'
          f'<p class="bot"><a class="cta" href="celulares.html">Ver los que sí están</a></p><section><h2>Notas del {e(k)}</h2><div class="notas">{notas}</div></section>')
    return marco(f'{c["nombre"]}: sin stock hoy | Celu Justo', f'{k}: hoy sin stock en las tiendas chilenas que revisamos.', c['slug'], cu, extra='<meta name="robots" content="noindex">')


def main():
    global BASE
    a = sys.argv[1:]
    if '--base' in a:
        i = a.index('--base')
        BASE = a[i + 1].rstrip('/')
        del a[i:i + 2]
    S = a[0]
    os.makedirs(S + '/paginas', exist_ok=True)
    pr, hi = cargar('prices.json'), cargar('historial.json')
    hi = hi.get('phones', hi)
    hoy = (pr.get('actualizado') or date.today().isoformat())[:10]
    todos, sin = [], []
    for c in cargar('paginas/fichas.json'):
        q = pr['phones'].get(c['id']) or {}
        of = sorted((o for o in q.get('offers', []) if o.get('price')), key=lambda o: o['price'])
        if of and q.get('stock') is not False and not c['imp']:
            todos.append({**c, 'p': of[0]['price'], 'of': of})
        else:
            sin.append(c)
    por = {c['id']: c for c in sin + todos}
    pares = [(q, por[q['a']], por[q['b']]) for q in cargar('paginas/parejas.json') if q['a'] in por and q['b'] in por]
    vs = [(a, b) for _, a, b in pares if a.get('p') and b.get('p')]
    for q, a, b in pares:
        open(f'{S}/{dir_vs(a, b)}.html', 'w', encoding='utf-8').write(comparacion(q, a, b, vs, hoy))
    open(S + '/_redirects', 'w').write(''.join(f'/{dir_vs(b, a)} /{dir_vs(a, b)} 301\n' for _, a, b in pares))
    li = ''.join(f'<a class="cv" href="{dir_vs(a, b)}.html"><span><img src="img/{a["id"]}.webp" alt="" loading="lazy"><img src="img/{b["id"]}.webp" alt="" loading="lazy"></span><b>{e(corto(a))} vs {e(corto(b))}</b></a>' for a, b in vs)
    open(S + '/comparaciones.html', 'w', encoding='utf-8').write(marco('Comparaciones de celulares en Chile | Celu Justo', f'{len(vs)} comparaciones de celulares, con notas, precios de hoy en Chile y cuál conviene.', 'comparaciones', f'<p class="mig"><a href="./">Inicio</a> › Comparaciones</p><h1>Comparaciones</h1><p class="res">Dos celulares frente a frente, con sus notas, sus precios de hoy y cuál conviene. ¿No está la tuya? Compara dos o tres celulares en <a href="./">Celu Justo</a>.</p><section class="cvs">{li}</section>'))
    for c in todos:
        open(f'{S}/{c["slug"]}.html', 'w', encoding='utf-8').write(pagina(c, c['of'], curva(hi.get(c['id']) or {}), todos, hoy, vs))
    for c in sin:
        open(f'{S}/{c["slug"]}.html', 'w', encoding='utf-8').write(agotado(c, hoy))
    open(S + '/404.html', 'w', encoding='utf-8').write(marco('Página no encontrada | Celu Justo', 'Esta página no existe.', '404', '<h1>Esta página no existe</h1><p class="res">Puede que el link esté mal escrito o que haya cambiado.</p><p class="bot"><a class="cta" href="./">Ir al inicio</a><a class="sec" href="celulares.html">Todos los celulares</a></p>', extra='<meta name="robots" content="noindex"><base href="/">'))
    mar = {}
    for c in todos:
        mar.setdefault(c['marca'], []).append(c)
    orden = sorted(mar, key=lambda m: -len(mar[m]))
    cu = (f'<p class="mig"><a href="./">Inicio</a> › Celulares</p><h1>Todos los celulares</h1><p class="res">{len(todos)} modelos a la venta en Chile, con su precio más bajo de hoy y su nota.</p><p class="ind">'
          + ''.join(f'<a href="#{m.lower()}">{e(m)} <small>{len(mar[m])}</small></a>' for m in orden) + '</p>')
    for m in orden:
        cu += f'<section id="{m.lower()}"><h2>{e(m)}</h2><div class="riv">' + ''.join(tarjeta(x) for x in sorted(mar[m], key=lambda x: -x['nota'])) + '</div></section>'
    open(S + '/celulares.html', 'w', encoding='utf-8').write(marco('Celulares en Chile: precios y notas | Celu Justo', f'{len(todos)} celulares a la venta en Chile, por marca, con su precio más bajo de hoy y su nota de 0 a 10.', 'celulares', cu))
    if os.path.abspath(S) != R:
        for f in ('estilo.css', 'pagina.js', 'inter.woff2'):
            shutil.copy(R + '/paginas/' + f, S + '/paginas/' + f)
    urls = ['', 'celulares', 'comparaciones'] + [c['slug'] for c in todos] + [dir_vs(a, b) for a, b in vs]
    open(S + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                        + ''.join(f'<url><loc>{BASE}/{u}</loc><lastmod>{hoy}</lastmod></url>\n' for u in urls) + '</urlset>\n')
    open(S + '/robots.txt', 'w').write(f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')
    print(len(todos), 'páginas con precio y', len(sin), 'sin stock;', len(vs), 'comparaciones')


if __name__ == '__main__':
    main()
