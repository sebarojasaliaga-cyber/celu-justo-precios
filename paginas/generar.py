"""Crea una página por celular con los precios del momento, la lista completa, sitemap.xml y robots.txt.
Uso: python3 paginas/generar.py SALIDA [--base https://celujusto.cl]
Lee paginas/fichas.json (datos fijos) y los precios propios de web-datos/ (ver propios.py)."""
import json, os, re, shutil, sys, unicodedata
from html import escape as e
from datetime import date, timedelta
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
VIS = cargar('paginas/vistas.json')
WOM = cargar('paginas/wom.json')
COLOR = {'WOM': '#7A1FA2', 'MacOnline': '#1D1D1F'}


def pesos(n):
    return '$' + f'{int(n):,}'.replace(',', '.')


def num(v):
    return f'{v:.1f}'.replace('.', ',')


def fecha(d):
    a, m, x = d.split('-')
    return f'{int(x)} de {MES[int(m) - 1]}'


def tienda(s):
    return 'Mercado Libre' if s == 'MercadoLibre' else re.sub(r' \(vendido por .*\)$', '', s)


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
<meta name="theme-color" content="#CBD8FC" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#0B1638" media="(prefers-color-scheme: dark)">
{TEMA}<link rel="icon" type="image/png" sizes="192x192" href="/icono.png"><link rel="apple-touch-icon" href="/icono.png"><link rel="stylesheet" href="paginas/estilo.css"><script src="paginas/pagina.js" defer></script>{extra}</head><body>
<header><a class="logo" href="./" aria-label="Ir al inicio">{LOGO}<span>Celu<em>Justo</em></span></a><nav><a class="cta" href="./#preguntas">Encontrar mi celular</a><a href="comparaciones.html"{on(vs)}>Comparar</a><a href="./#ofertas">Ofertas</a><a href="celulares.html"{on(not vs)}>Celulares</a></nav><a class="bus" href="./#buscar" aria-label="Buscar celular">{LUPA}<span>Buscar celular</span></a><button class="tem" type="button" aria-label="Cambiar entre modo claro y oscuro" title="Modo claro u oscuro">{SOL}{LUNA}</button></header>
<main>{cuerpo}</main>
<footer><div class="fa"><div class="fb"><a class="logo" href="./">{LOGO}<span>Celu <em>Justo</em></span></a><p>El celular justo para ti, con reseñas reales y precios de hoy en tiendas chilenas.</p></div>
<div class="fc"><h4>Explorar</h4><a href="./#preguntas">Encontrar mi celular</a><a href="comparaciones.html">Comparar celulares</a><a href="./#ofertas">Ofertas de hoy</a><a href="celulares.html">Todos los celulares</a><a href="mejores-celulares.html">Mejores por precio</a></div>
<div class="fc"><h4>Celu Justo</h4><a href="privacidad.html">Privacidad y contacto</a></div></div>
<div class="fz"><p>Precios de Hites, ABC, Entel y MacOnline. Confirma precio, stock y garantía en la tienda antes de comprar.</p><p>© 2026 Celu Justo · Hecho en Chile</p></div></footer>
</body></html>'''


def dm(d, anio=True):
    a, m, x = d.split('-')
    return f'{int(x)} {MES[int(m) - 1][:3]}' + (f' {a}' if anio else '')


def logo(s):
    n = tienda(s)
    return ICO['tiendas'].get(s) or f'<span class="tbad" style="--tb:{COLOR.get(n, "#5F6068")};--tf:#fff" aria-hidden="true"><b>{e(n[0])}</b></span>'


def juicio(h, p, hoy):
    """Si el precio de hoy es bueno, normal o conviene esperar, con la misma regla de la app (30 días)."""
    des = (date.fromisoformat(hoy) - timedelta(days=30)).isoformat()
    ant = sorted((d, v) for d, v in h.items() if des <= d < hoy and v)
    if len(ant) < 6:
        return ''
    v = sorted(x[1] for x in ant)
    lo, hi, d0 = min(p, v[0]), max(p, v[-1]), ant[0][0]
    if hi <= lo * 1.01:
        return f'<p class="pj"><b>Precio normal</b> · Casi igual desde el {dm(d0, False)}</p>'
    if p <= v[0] * 1.01:
        mes = (date.fromisoformat(hoy) - date.fromisoformat(d0)).days >= 28
        return '<p class="pj"><b>Buen precio</b> · El más bajo ' + ('de los últimos 30 días' if mes else f'desde el {dm(d0, False)}') + '</p>'
    if p >= v[len(v) // 2] * 1.05:
        return f'<p class="pj warn"><b>Esperar</b> · Estuvo a {pesos(v[0])} el {dm(max(d for d, x in ant if x == v[0]))}</p>'
    return f'<p class="pj"><b>Precio normal</b> · Entre {pesos(lo)} y {pesos(hi)} este mes</p>'


def mejor_tienda(pts, mn, T):
    """Dónde y cuándo se vio el precio más bajo."""
    G = []
    for i, (d, v) in enumerate(pts):
        if v != mn:
            continue
        x = T[d][0] if d in T and T[d][1] == mn else None
        if G and G[-1]['i'] == i - 1 and G[-1]['t'] == x:
            G[-1].update(b=d, i=i)
        else:
            G.append({'t': x, 'a': d, 'b': d, 'i': i})
    G = [g for g in G if g['t']]
    if not G:
        return ''
    g = G[-1]
    a, b = g['a'], g['b']
    cu = f'el {dm(a, 0)}' if a == b else f'del {int(a[8:]) if a[:7] == b[:7] else dm(a, 0)} al {dm(b, 0)}'
    return f'<div class="phb">{logo(g["t"])}<span><small>Mejor precio registrado</small><b>{pesos(mn)} en {e(tienda(g["t"]))}</b><em>{cu}</em></span></div>'


def historial(h, hoy, T, con_imp=False, C=None):
    """Gráfico del precio más bajo de cada día, igual al de la app. hoy es None si no está a la venta."""
    pts = sorted((d, v) for d, v in h.items() if v)
    if len(pts) < 3:
        return ''
    v = [x[1] for x in pts]
    mn, mx, W, H, u = min(v), max(v), 600, 170, len(v) - 1
    ct = [(C or {}).get(d) for d, _ in pts]
    piso = min([mn] + [x[1] for x in ct if x])
    sp = max(mx - piso, mx * .04)
    lo, hi = piso - sp * .18, mx + sp * .18
    X, Y = lambda i: i / u * W, lambda p: H - (p - lo) / (hi - lo) * H
    ln = ' '.join(f'{"L" if i else "M"}{X(i):.1f} {Y(p):.1f}' for i, p in enumerate(v))
    lt = ' '.join(f'{"L" if i and ct[i - 1] else "M"}{X(i):.1f} {Y(x[1]):.1f}{"" if (i and ct[i - 1]) or (i < u and ct[i + 1]) else "h.01"}' for i, x in enumerate(ct) if x)
    th = ct[u] if hoy else None
    # La baja con tarjeta: franja entre los dos precios y una flecha con lo que se ahorra
    tr = []
    for i, x in enumerate(ct):
        if x and tr and tr[-1][1] == i - 1:
            tr[-1][1] = i
        elif x:
            tr.append([i, i])
    fr = ''.join('M' + 'L'.join([f'{X(i):.1f} {Y(v[i]):.1f}' for i in range(a, b + 1)] + [f'{X(i):.1f} {Y(ct[i][1]):.1f}' for i in range(b, a - 1, -1)]) + 'Z' for a, b in tr if b > a)
    ba = ''
    if th:
        ah, k = v[u] - th[1], (tr[-1][0] + u) // 2
        pc = int((1 - th[1] / v[u]) * 100 + .5)
        ya, yb, fx = Y(v[k]), Y(ct[k][1]), X(k) / W
        if yb - ya > 40 and tr[-1][0] < u:
            ba = f'<span class="phba{" der" if fx > .74 else " izq" if fx < .26 else ""}" style="left:{fx * 100:.2f}%;top:{ya / H * 100:.2f}%;height:{(yb - ya) / H * 100:.2f}%"><i></i><em>Baja {pesos(ah)} <b>−{pc}%</b></em></span>'
        nor = f'sigue igual desde el {dm(pts[0][0], 0)}' if hoy <= mn * 1.01 and mx <= mn * 1.01 else f'está en su punto más bajo desde el {dm(pts[0][0], 0)}' if hoy <= mn * 1.01 else f'está {pesos(hoy - mn)} sobre su mínimo'
        vt = f'<p class="phv tj"><b>Baja a {pesos(th[1])} {con_tarjeta(th[0])}</b>: {pesos(ah)} menos (−{pc}%). El precio normal {nor}.</p>'
    ar = f'<path d="{fr}" class="phfr"/>' if lt else f'<path d="{ln} L{W} {H} L0 {H} Z" fill="url(#phg)"/>'
    ley = '<p class="phle"><span><i></i>Precio normal</span><span class="t"><i></i>Con tarjeta de la tienda</span></p>' if lt else ''
    im = u - v[::-1].index(mn)
    pos = lambda i: f'left:{X(i) / W * 100:.2f}%;top:{Y(v[i]) / H * 100:.2f}%'
    if hoy is None:
        ve = ''
    elif hoy <= mn * 1.01 and mx <= mn * 1.01:
        ve = f'<p class="phv"><b>Sin cambios</b> desde el {dm(pts[0][0], 0)}.</p>'
    elif hoy <= mn * 1.01:
        ve = f'<p class="phv ok"><b>Está en su precio más bajo</b> desde el {dm(pts[0][0], 0)}.</p>'
    else:
        ve = f'<p class="phv{" warn" if (hoy - mn) / mn > .05 else ""}"><b>Está {pesos(hoy - mn)} sobre su mínimo</b> ({pesos(mn)} el {dm(pts[im][0])}).{" Sin contar el importado." if con_imp else ""}</p>'
    if th:
        ve = vt
    f = X(im) / W
    td = lambda i: tienda(T[pts[i][0]][0]) if pts[i][0] in T and T[pts[i][0]][1] == v[i] else ''
    em = lambda i: f'<em>{e(td(i))}</em>' if td(i) else ''
    mi = f'<span class="phdot mn{" izq" if f < .22 else " der" if f > .78 else ""}" style="{pos(im)}"><i></i><em>Mínimo {pesos(mn)}<span>{" en " + e(td(im)) if td(im) else " · " + dm(pts[im][0])}</span></em></span><span class="phvl" style="{pos(im)}"></span>' if im != u else ''
    return (f'<section class="dc phist"><div class="phh"><h2>Historial de precio</h2><span>Desde el {dm(pts[0][0], 0)}</span></div>{ve}{mejor_tienda(pts, mn, T)}'
            f'{ley}<div class="phc"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" role="img" aria-label="Precio más bajo de cada día"><defs><linearGradient id="phg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0A84FF" stop-opacity=".28"/><stop offset="1" stop-color="#0A84FF" stop-opacity="0"/></linearGradient></defs>'
            f'<line x1="0" x2="{W}" y1="{Y(mn):.1f}" y2="{Y(mn):.1f}" class="phmin"/>{ar}<path d="{ln}" class="phl"/>' + (f'<path d="{lt}" class="phl t"/>' if lt else '') + f'</svg>{mi}<span class="phdot hoy" style="{pos(u)}"><i></i><em>{"Hoy" if hoy else "Último"} {pesos(v[u])}</em></span>'
            + (f'<span class="phdot hoy tj ab" style="left:100%;top:{Y(th[1]) / H * 100:.2f}%"><i></i><em>{con_tarjeta(th[0])[:1].upper() + con_tarjeta(th[0])[1:]} {pesos(th[1])}</em></span>' if th else '') + ba + '</div>'
            f'<div class="phax"><span>{dm(pts[0][0])}</span><span>{dm(pts[u][0])}</span></div><div class="phst"><div><small>{"Hoy" if hoy else "Último"}</small><b>{pesos(hoy or v[u])}</b>{em(u)}</div><div><small>Mínimo · {dm(pts[im][0], 0)}</small><b class="g">{pesos(mn)}</b>{em(im)}</div><div><small>Máximo</small><b>{pesos(mx)}</b>{em(u - v[::-1].index(mx))}</div>' + '</div></section>')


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


ORD_V = [('barato', 'price'), ('foto|video|cámara|zoom|tele', 'cam'), ('pantalla|brillo', 'pan'), ('potente', 'rend'), ('bater|dura', 'bat'), ('carga', 'bat'), ('agua', 'res'), ('liviano', 'peso'), ('delgado', 'peso'), ('software', 'act'), ('actualiz', 'act')]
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


def llana(x):
    """Nombre de la categoría dentro de una frase."""
    return 'cámara' if x['k'] == 'cam' else x['n'].lower()


def comparacion(q, a, b, vs, hoy):
    """Página "A vs B" con la misma vista de comparación de la app. a y b traen 'p' (precio) o None si hoy no están a la venta."""
    ico, ka, kb = ICO['ic'], corto(a), corto(b)
    hay = a.get('p') and b.get('p')
    dn = round(a['nota'] - b['nota'], 1)
    g, o = (a, b) if dn >= 0 else (b, a)  # mejor nota y el otro
    kg, ko = corto(g), corto(o)
    par = abs(dn) < .2
    nv = {x['k']: x['v'] for x in o['notas']}
    gana = [llana(x) for x in sorted(g['notas'], key=lambda x: nv[x['k']] - x['v']) if x['v'] - nv[x['k']] >= .5][:3]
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

    for x, y in ((a, b), (b, a)):  # uno sin 5G frente a otro que sí tiene
        if x['s4g'] and y['c5g']:
            if x is g:
                v = v.replace(': es la compra más clara.', ': conviene si no necesitas 5G.')
            v += f' Ojo: el {corto(x)} no tiene 5G.'

    def lado(c):
        cl = ' par' if par else ' gana' if c is g else ''
        pr = f'<small>desde</small> {pesos(c["p"])}' if c.get('p') else 'Sin precio por ahora'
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

    # quién graba mejor, si DXOMARK midió a los dos
    va_, vb_ = VIS[a['id']]['fv'], VIS[b['id']]['fv']
    dv = round(va_[1] - vb_[1], 1) if va_ and vb_ else 0
    vid = f'<small>Mejor video: {e(ka if dv > 0 else kb)}</small>' if abs(dv) >= .3 else ''

    def fila(k, n, va, vb, w, sub, pre, det):
        cel = lambda x, y: f'<span class="ptn{" pr" if pre else ""}{" w" if y else ""}">{x}</span>'
        return (f'<details class="ptf"><summary class="ptr"><span class="ptc">{ico[k]}<span><b>{n}</b><small>{e(sub)}</small>{vid if k == "cam" else ""}</span></span>{cel(va, w == 0)}{cel(vb, w == 1)}{FLECHA}</summary><div class="xp">'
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
            li += f'{ab}<span class="tst">{logo(x["store"])}<span>{e(s)}</span></span><b>{pesos(x["price"])}</b>{ci}'
        mas = f'<a class="vsmore" href="{c["slug"]}.html">Ver las {len(of)} tiendas ›</a>' if len(of) > 4 else ''
        return f'<div class="vspc"><h3>{ICO["mk"][i]}<span>{e(corto(c))}</span></h3>{li or "<p>Sin precios hoy</p>"}{mas}</div>'
    cab = lambda c, i: f'<div class="vshd"><img src="img/{c["id"]}.webp" alt="" loading="lazy">{ICO["mk"][i]}<span>{e(corto(c))}</span></div>'
    otras = [(x, y) for x, y in vs if (x['id'], y['id']) != (a['id'], b['id']) and {x['id'], y['id']} & {a['id'], b['id']}][:6]
    ot = ''.join(f'<a href="{dir_vs(x, y)}.html">{e(corto(x))} vs {e(corto(y))}</a>' for x, y in otras)
    link = f'{BASE}/{dir_vs(a, b)}'
    mini = lambda c: f'<b><i><img src="img/{c["id"]}.webp" alt="" loading="lazy"></i>{e(corto(c))}</b>'
    cu = f'''<div class="sub"><a class="vol" href="comparaciones.html">‹ Comparaciones</a><h1>{e(ka)} vs {e(kb)}</h1></div>
<section class="vm"><div class="vmg">{lado(a)}<span class="vmx" aria-hidden="true">VS</span>{lado(b)}</div><div class="vmw">{rz}<p class="vsq">¿Y para ti? <a href="./#preguntas">Responde 6 preguntas y te decimos&nbsp;›</a></p></div></section>
<div class="vsshare"><a class="btn vsnew" href="./#nueva">Nueva comparación</a><a class="btn" href="https://wa.me/?text={quote(f"{ka} vs {kb}: mira la comparación en Celu Justo {link}")}" target="_blank" rel="noopener">{WSP}Compartir</a><button class="btn" type="button" data-copiar="{link}">{CADENA}<span>Copiar link</span></button></div>
<section class="ptx"><div class="pth"><h2>Puntajes por categoría</h2>{mini(a)}{mini(b)}<span></span></div>{fl}<p class="ptz">Puntajes de 0 a 10 según reseñas y pruebas. En azul, el que gana. Con menos de 0,3 de diferencia los damos por parejos. Toca una fila para ver el detalle.</p></section>
<section class="vsps"><h2>Precios de hoy</h2><div class="vsp">{tiendas(a, 0)}{tiendas(b, 1)}</div></section>
<section class="vsspec"><div class="sxbar" role="group" aria-label="Qué datos mostrar" hidden><button type="button" class="on" aria-pressed="true">Todo <small>{q["datos"]}</small></button><button type="button" aria-pressed="false">Solo diferencias <small>{q["dif"]}</small></button></div><div class="vshead"><h2>Especificaciones</h2><div class="vshg">{cab(a, 0)}{cab(b, 1)}</div></div>{q["ficha"].replace("<h4>", "<h3>").replace("</h4>", "</h3>")}</section>
<p class="tres"><a href="./#vs/{a["id"]}-{b["id"]}">Agregar un tercer celular ›</a></p>
{f'<section class="otr"><h2>Otras comparaciones</h2><p class="ind">{ot}</p></section>' if ot else ''}'''
    des = f'{ka} o {kb}: notas {num(a["nota"])} y {num(b["nota"])}' + (f', precios desde {pesos(a["p"])} y {pesos(b["p"])}' if hay else '') + ', en qué gana cada uno y cuál conviene.'
    return marco(f'{ka} vs {kb}: cuál conviene | Celu Justo', des, dir_vs(a, b), cu, f'img/{g["id"]}.png', '<meta name="robots" content="noindex">' if a['imp'] or b['imp'] else '')


CAMP = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.9 1.9 0 0 0 3.4 0"/></svg>'
BAND = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 21V4M5 4.5c5-3 9 3 14 0v9.5c-5 3-9-3-14 0"/></svg>'
TARJ = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M2.5 10h19"/></svg>'


def con_tarjeta(n):
    return 'pagando con transferencia' if n == 'transferencia' else 'con ' + e(n or 'tarjeta')


def tarjeta_ok(o):
    return o.get('card') and o['store'] not in SIN_TARJETA and o['card'] >= o['price'] * .5


def HOY():
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) - timedelta(hours=3)).date().isoformat()


def es_imp(o):
    """Oferta importada (MSF Sale) de un modelo que también venden tiendas chilenas."""
    return 'MSF' in (o.get('store') or '')


def compartir(c):
    of = c.get('of') or []
    t = f'Mira el {c["nombre"]}' + (f': está desde {pesos(of[0]["price"])} en {tienda(of[0]["store"])}' if of else '') + f' {BASE}/{c["slug"]}'
    return f'<a class="dxsh" href="https://wa.me/?text={quote(t)}" target="_blank" rel="noopener" title="Compartir por WhatsApp" aria-label="Compartir por WhatsApp">{WSP}</a>'


def cabeza(c, medio, botones, pie=''):
    """La tarjeta de la izquierda: foto, nombre, precio y botones."""
    n, m = c['nombre'], c['marca']
    n = n[len(m) + 1:] if n.lower().startswith(m.lower() + ' ') else n
    pv = c.get('prev') if c.get('prev') and HOY() <= c['prev']['hasta'] else None
    av = ''.join(f'<span class="chip{k}">{x}</span>' for x, k in [('En preventa', '')] * bool(pv) + [('Sin Google: sin Play Store', ' warn')] * bool(c.get('nogms')) + [('Importado · garantía 6 meses', ' warn')] * bool(c.get('of') and es_imp(c['of'][0])) + [(c['estChip'], '')] * bool(c['estChip']))
    return (f'<div class="dxcol"><section class="dx"><div class="dxph"><img src="img/{c["id"]}.webp" alt="{e(c["nombre"])}">{compartir(c)}</div><div class="dxin"><h1><span>{e(m)}</span> {e(n)}</h1>{medio}'
            + (f'<p class="dxchips">{av}</p>' if av else '') + (f'<p class="sub sconf">{pv["t"]}</p>' if pv else '') + f'<div class="dxact">{botones}</div>{pie}</div></section></div>')


def cuerpo_fijo(c, col):
    """Datos clave, colores, lo bueno y lo malo, puntajes: lo mismo que muestra la ficha de la app."""
    vi, cs = VIS[c['id']], {}
    for x in col or []:
        es, hx = ICO['colores'].get(x) or (x[:1].upper() + x[1:], '#c7c7cc')
        cs[es.lower()] = f'<span class="col"><i style="background:{hx}"></i>{e(es)}</span>'
    filas = ''.join(f'<div class="srow"><h3><span class="ic">{ICO["ic"][x["k"]]}</span>{x["n"]}<b>{num(x["v"])}<small>/10</small></b></h3><div class="meter"><i style="width:{x["v"] * 10:.0f}%;background:{ICO["aco"][x["k"]]}"></i></div><p>{vi["cortos"][x["k"]]}</p></div>' for x in c['notas'])
    pru = ''.join(f'<p><b>{x["n"]}</b>{e(corta(x["t"], 260))}</p>' for x in c['notas'] if x['t'])
    fu = {}
    for x in c['fuentes']:
        fu.setdefault(x['n'], x['u'])
    fus = '<p class="fue">Fuentes: ' + ', '.join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(n)}</a>' for n, u in fu.items()) + '.</p>' if fu else ''
    det = f'<details class="pru"><summary>Qué dicen las pruebas{FLECHA}</summary><div class="xp">{pru}</div>{fus}</details>' if pru else fus
    h = lambda x: x.replace('<h4>', '<h3>').replace('</h4>', '</h3>')
    return (f'<section class="dc"><h2>Datos clave</h2>{vi["datos"]}</section>'
            + (f'<section class="dc"><h2>Colores disponibles</h2><div class="cols">{"".join(cs.values())}</div></section>' if cs else '')
            + (f'<section class="dc"><h2>Lo bueno y lo malo</h2>{h(vi["pc"])}</section>' if '<li>' in vi['pc'] else '')
            + f'<section class="dc"><h2>Puntajes</h2>{filas}<p class="cap">Puntajes de 0 a 10 según reseñas de expertos y pruebas.{" " + c["estTxt"] if c["estTxt"] else ""}</p>{det}</section>'
            + f'<details class="dc sxd" open><summary><h2>Especificaciones completas</h2>{FLECHA}</summary>{h(vi["ficha"])}</details>')


def pagina(c, of, h, T, todos, hoy, vs=(), C=None):
    n, k, p = c['nombre'], corto(c), of[0]['price']
    ns = sorted(c['notas'], key=lambda x: -x['v'])
    alto, bajo, ts = ns[0], ns[-1], len(of)
    t0 = tienda(of[0]['store'])
    res = (f'En Chile, el {k} cuesta desde {pesos(p)} en {t0}{" (importado, vendido por MSF Sale)" if es_imp(of[0]) else ""}'
           + (f', y lo comparamos en {ts} tiendas' if ts > 1 else ', la única tienda donde lo encontramos hoy') + '. '
           f'En Celu Justo tiene un {num(c["nota"])} de 10. Lo mejor es {llana(alto)} ({num(alto["v"])}) y lo más débil, {llana(bajo)} ({num(bajo["v"])}).')
    filas = ''
    for i, o in enumerate(of):
        u, s = url_ok(o.get('url')), e(tienda(o['store']))
        nom = f'<a href="{e(u)}" target="_blank" rel="noopener nofollow">{s}</a>' if u else f'<b>{s}</b>'
        tar = f'<small>{pesos(o["card"])} {con_tarjeta(o.get("cardName"))}</small>' if tarjeta_ok(o) else ''
        filas += f'<li><span class="tst">{logo(o["store"])}<span>{nom}{"<i>Más barato</i>" if i == 0 and ts > 1 else ""}</span></span><b class="price">{pesos(o["price"])}{tar}</b><small class="fe">{dm(o.get("date") or hoy)}{" · Vendido por MSF Sale, importado, garantía 6 meses" if es_imp(o) else ""}</small></li>'
    # mejor precio con tarjeta, solo si baja del precio normal
    mt = min((o for o in of if tarjeta_ok(o) and o['card'] < p), key=lambda o: o['card'], default=None)
    dc = ''
    if mt:
        pc = round((1 - mt['card'] / p) * 100)
        dc = f'<p class="dxcard">{TARJ}<b>{pesos(mt["card"])}</b><span>{con_tarjeta(mt.get("cardName"))}{"" if mt["store"] == of[0]["store"] else " en " + e(tienda(mt["store"]))}</span>{f"<em>−{pc}%</em>" if pc >= 1 else ""}</p>'
    u0 = url_ok(of[0].get('url'))
    ab, ci = (f'<a class="dxwhere" href="{e(u0)}" target="_blank" rel="noopener nofollow">', '</a>') if u0 else ('<p class="dxwhere">', '</p>')
    cab = cabeza(c, f'{ab}<i></i>Mejor precio hoy en <b>{e(t0)}{"&nbsp;<em>›</em>" if u0 else ""}</b>{ci}<p class="dxpr"><small>desde</small>{pesos(p)}</p>{dc}{"" if es_imp(of[0]) else juicio(h, p, hoy)}',
                 f'<a class="btn vsnew" href="#tiendas">Ver precios</a><a class="btn avi" href="./#avisar/{c["id"]}">{CAMP}Seguir precio</a>', f'<p class="dxres">{e(res)}</p>')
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
    cuerpo = f'''<div class="sub"><a class="vol" href="celulares.html#{c["marca"].lower()}">‹ Celulares</a></div>
<div class="ficha">{cab}<div class="dxder">
<details class="dc pr" id="tiendas" open><summary><h2>Dónde comprar{f" · {ts} tiendas" if ts > 1 else ""}</h2>{FLECHA}</summary><ul>{filas}</ul><a class="rpb" href="./#error/{c["id"]}">{BAND}<span>¿Ves un error? <b>Avísanos</b></span></a></details>
{buscalo(c, of)}{historial(h, min((o["price"] for o in of if not es_imp(o)), default=p), T, any(es_imp(o) for o in of), C)}{cuerpo_fijo(c, c.get("colores"))}
{f'<section class="dc"><h2>Otros por un precio parecido</h2><div class="riv">{rv}</div></section>' if rv else ''}
{f'<section class="dc"><h2>El {e(k)} frente a otros</h2><p class="ind">{mias}</p></section>' if mias else ''}
</div></div><div class="dock"><span>Compáralo con otros</span><a class="btn vsnew" href="./#agregar/{c["id"]}">Agregar a comparar</a></div>'''
    tit = f'{n}: precio en Chile y notas | Celu Justo'
    des = f'{k} desde {pesos(p)} en {t0}. ' + (f'Compara {ts} tiendas' if ts > 1 else 'Revisa su precio') + f', su nota ({num(c["nota"])} de 10), lo bueno, lo malo y su ficha.'
    return marco(tit, des, c['slug'], cuerpo, f'img/{c["id"]}.png', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>')


def llano(s):
    return ''.join(x for x in unicodedata.normalize('NFD', s.lower()) if x.isalnum() and x.isascii())


def buscalo(c, of=()):
    """Links a la búsqueda de cada tienda, sin repetir las que ya salen con precio."""
    ya = [llano(o['store']) for o in of]
    l = [(t, u) for t, u in (VIS[c['id']].get('bus') or []) + ([['WOM', WOM[c['id']]]] if c['id'] in WOM else []) if not any(llano(t) in y for y in ya)]
    if not l:
        return ''
    return ('<section class="dc busen"><h2>' + ('Búscalo también en' if of else 'Búscalo en') + '</h2><p>Se abre la tienda con este celular ya buscado. El precio y el stock los ves ahí.</p>'
            f'<div class="bug n{len(l)}">' + ''.join(f'<a href="{e(u)}" target="_blank" rel="noopener nofollow">{logo(t)}<span>{e(t)}</span></a>' for t, u in l) + '</div></section>')


def agotado(c, h, T, hoy, C=None):
    """Página para un modelo sin stock hoy: sigue en Google con su ficha y sus notas, y lo dice claro.
    Los que solo llegan importados no se muestran en Google."""
    k = corto(c)
    ult = max(((d, v) for d, v in h.items() if v), default=None)
    ns = sorted(c['notas'], key=lambda x: -x['v'])
    res = (f'Hoy no encontramos el {k} en Hites, ABC, Entel ni MacOnline.' + (f' El último precio que vimos fue {pesos(ult[1])}, el {dm(ult[0])}.' if ult else '')
           + f' En Celu Justo tiene un {num(c["nota"])} de 10. Lo mejor es {llana(ns[0])} ({num(ns[0]["v"])}) y lo más débil, {llana(ns[-1])} ({num(ns[-1]["v"])}).')
    cab = cabeza(c, '<p class="dxno"><b>Sin precio por ahora</b>Los precios se revisan una vez al día.</p>',
                 f'<a class="btn vsnew" href="celulares.html">Ver los que sí hay</a><a class="btn avi" href="./#ficha/{c["id"]}">Ver en la app</a>', f'<p class="dxres">{e(res)}</p>')
    cu = f'<div class="sub"><a class="vol" href="celulares.html">‹ Celulares</a></div><div class="ficha">{cab}<div class="dxder">{buscalo(c)}{historial(h, None, T, C=C)}{cuerpo_fijo(c, None)}</div></div>'
    return marco(f'{c["nombre"]}: notas, ficha y dónde buscarlo | Celu Justo', f'{k}: su nota ({num(c["nota"])} de 10), lo bueno, lo malo y su ficha. Hoy sin precio en las tiendas que revisamos.', c['slug'], cu, f'img/{c["id"]}.png', '<meta name="robots" content="noindex">' if c['imp'] else '')


# Listas para lo que la gente busca en Google. (dirección, título, tope de precio, categoría, '5g' (solo con 5G) o None = nota general, texto propio)
LISTAS = [
    ('mejores-celulares-hasta-150000', 'Mejores celulares hasta $150.000', 150000, None, 'Sirven para WhatsApp, redes y llamadas. En este precio conviene fijarse en la memoria y en los años de actualizaciones, y no esperar buenas fotos de noche.'),
    ('mejores-celulares-hasta-200000', 'Mejores celulares hasta $200.000', 200000, None, 'Acá ya hay varios con 5G. La cámara y la velocidad siguen siendo lo más débil.'),
    ('mejores-celulares-hasta-300000', 'Mejores celulares hasta $300.000', 300000, None, 'Por esta plata ya se consiguen mejores pantallas y baterías más grandes que en los económicos.'),
    ('mejores-celulares-hasta-400000', 'Mejores celulares hasta $400.000', 400000, None, 'Es la gama media: buena pantalla y buena batería sin pagar lo que cuesta un modelo tope.'),
    ('mejores-celulares-hasta-600000', 'Mejores celulares hasta $600.000', 600000, None, 'Con este presupuesto ya alcanza para modelos rápidos y con cámaras bastante mejores que las de gama media.'),
    ('celulares-5g-hasta-200000', 'Celulares 5G hasta $200.000', 200000, '5g', 'Todos funcionan en 5G, que da internet más rápido donde hay cobertura.'),
    ('celulares-con-mejor-camara', 'Celulares con mejor cámara', None, 'cam', 'Ordenados por cómo salen sus fotos y videos en pruebas y reseñas, no por megapíxeles. DXOMARK es la fuente principal.'),
    ('celulares-con-mejor-camara-hasta-400000', 'Celulares con mejor cámara hasta $400.000', 400000, 'cam', 'Ordenados por cómo salen sus fotos y videos en pruebas y reseñas, no por megapíxeles.'),
    ('celulares-con-mejor-bateria', 'Celulares con mejor batería', None, 'bat', 'Ordenados por cuánto duran en pruebas y reseñas. Hay económicos que duran más que otros de un millón.'),
]


def de_fiar(c, h, hoy):
    """Precio en el que se puede confiar para recomendar, o None. Usa la misma regla de la app (una sola tienda y sin
    cambios en una semana = stock por confirmar) y salta los precios sueltos muy por debajo del resto."""
    of = [o for o in c['of'] if not es_imp(o)]
    v = [h[d] for d in sorted(h)[-7:]]
    fijo = len(v) == 7 and len(set(v)) == 1
    if len(of) > 1 and of[0]['price'] < .65 * of[1]['price'] and (fijo or of[0]['store'] == 'MercadoLibre'):
        of = of[1:]
        fijo = False
    if not of or (len({tienda(o['store']) for o in c['of']}) == 1 and fijo and not re.match(r'(Xiaomi|Huawei|Samsung|Motorola|Honor|Apple|Oppo|Vivo)\b', of[0]['store'], re.I)):
        return None
    return of[0]


def elegir(todos, hi, hoy, tope, cat):
    """Los 10 mejores de una lista, con el precio de fiar en 'q'."""
    L, solo5, cat = [], cat == '5g', None if cat == '5g' else cat
    for c in todos:
        if solo5 and not c['c5g']:
            continue
        o = de_fiar(c, hi.get(c['id']) or {}, hoy)
        n = {x['k']: x for x in c['notas']}
        if not o or (tope and o['price'] > tope):
            continue
        if cat and (not n[cat]['t'] or re.match(r'(Nota e|E)stimad', n[cat]['t'])):
            continue  # en cámara y batería solo entran los que tienen prueba o reseña
        L.append({**c, 'q': o, 'orden': n[cat]['v'] if cat else c['nota']})
    return sorted(L, key=lambda c: (-c['orden'], -c['nota'], c['q']['price']))[:10]


def lista(x, L, listas, hoy):
    ruta, tit, tope, cat, intro = x
    que5, cat = cat == '5g', None if cat == '5g' else cat
    a, m, _ = hoy.split('-')
    mes = f'{MES[int(m) - 1]} {a}'
    val = lambda c, k: next(z['v'] for z in c['notas'] if z['k'] == k)
    tag = {}
    for k, n in (('cam', 'Mejor cámara'), ('bat', 'Mejor batería')):
        if k != cat:
            tag.setdefault(max(L, key=lambda c: val(c, k))['id'], []).append(n)
    tag.setdefault(min(L, key=lambda c: c['q']['price'])['id'], []).append('Más barato')
    li = ''
    for i, c in enumerate(L):
        vi = VIS[c['id']]['cortos']
        por = corta(next(z['t'] for z in c['notas'] if z['k'] == cat), 90) if cat else (c['mas'] or [vi['bat']])[0]
        mal = next((z for z in c['menos'] if not re.search('google|5G|play store', z, re.I)), '')
        ch = ''.join(f'<span class="chip">{z}</span>' for z in tag.get(c['id'], [])) + '<span class="chip warn">Sin Google</span>' * bool(c['nogms']) + '<span class="chip warn">Sin 5G</span>' * bool(c['s4g']) + (f'<span class="chip">{c["estChip"]}</span>' if c['estChip'] else '')
        li += (f'<li><a class="lsa" href="{c["slug"]}.html"><span class="lsn">{i + 1}</span><img src="img/{c["id"]}.webp" alt=""{" loading=lazy" if i > 3 else ""} width="72" height="92">'
               f'<span class="lst"><b>{e(c["nombre"])}</b>{f"<span class=lsc>{ch}</span>" if ch else ""}<span class="lsg">{e(por)}</span>' + (f'<span class="lsm">Ojo: {e(mal if mal[:2].isupper() else mal[:1].lower() + mal[1:])}</span>' if mal else '')
               + f'</span><span class="lsp"><b>{pesos(c["q"]["price"])}</b><small>en {e(tienda(c["q"]["store"]))}</small></span><span class="lso"><b>{num(c["orden"])}</b><small>{ {"cam": "cámara", "bat": "batería"}.get(cat, "nota") }</small></span></a></li>')
    g, s = L[0], L[1]
    que = {'cam': 'el que mejor cámara tiene', 'bat': 'el que más dura'}.get(cat, 'el 5G mejor evaluado' if que5 else 'el mejor evaluado')
    res = f'Hoy {que}{f" hasta {pesos(tope)}" if tope else ""} es el {g['nombre']}, desde {pesos(g["q"]["price"])} en {tienda(g["q"]["store"])}. Le sigue el {s['nombre']}, desde {pesos(s["q"]["price"])}.'
    link = f'{BASE}/{ruta}'
    ot = ''.join(f'<a href="{y[0]}.html">{y[1]}</a>' for y in listas if y[0] != ruta)
    ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': tit, 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': c['nombre'], 'url': f'{BASE}/{c["slug"]}'} for i, c in enumerate(L)]}
    como = ('Entran los que tienen una prueba o reseña de ' + {'cam': 'cámara', 'bat': 'batería'}[cat] + '; los estimados quedan fuera.' if cat else 'La nota junta batería, rendimiento, cámara, pantalla, resistencia y actualizaciones, según reseñas y pruebas. Si a un modelo todavía le faltan pruebas, parte de su nota es estimada y lo decimos en su ficha.')
    cu = f'''<p class="mig"><a href="./">Inicio</a> › <a href="mejores-celulares.html">Mejores celulares</a></p><h1>{tit}</h1>
<p class="res">{e(res)} {intro}</p>
<ol class="ls">{li}</ol>
<div class="vsshare lsb"><a class="btn vsnew" href="./#preguntas">Encontrar el mío</a><a class="btn" href="https://wa.me/?text={quote(f"{tit}, con precios de hoy: {link}")}" target="_blank" rel="noopener">{WSP}Compartir</a></div>
<section><h2>Cómo elegimos</h2><p class="res">{como} Los precios son los normales, sin tarjeta, en Hites, ABC, Entel y MacOnline, y se revisan una vez al día: la lista cambia sola. Dejamos fuera los importados y los que tienen el stock por confirmar. Nadie paga por aparecer.</p></section>
<section><h2>Otras listas</h2><p class="ind lsi">{ot}</p></section>'''
    return marco(f'{tit} en Chile ({mes}) | Celu Justo', f'{res} Los {len(L)} mejores, con nota y precio de hoy.', ruta, cu, f'img/{g["id"]}.png', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>')


def main():
    global BASE
    a = sys.argv[1:]
    if '--base' in a:
        i = a.index('--base')
        BASE = a[i + 1].rstrip('/')
        del a[i:i + 2]
    S = a[0]
    os.makedirs(S + '/paginas', exist_ok=True)
    pr, hi, ht = (cargar('web-datos/' + x) for x in ('prices.json', 'historial.json', 'historial_tiendas.json'))
    hi, ht = hi.get('phones', hi), ht.get('phones', ht)
    hc = cargar('web-datos/historial_tarjeta.json')
    hoy = (pr.get('actualizado') or date.today().isoformat())[:10]
    todos, sin = [], []
    for c in cargar('paginas/fichas.json'):
        q = pr['phones'].get(c['id']) or {}
        of = sorted((o for o in q.get('offers', []) if o.get('price')), key=lambda o: o['price'])
        if of and q.get('stock') is not False and not c['imp']:
            todos.append({**c, 'p': of[0]['price'], 'of': of, 'colores': q.get('colores')})
        else:
            sin.append(c)
    por = {c['id']: c for c in sin + todos}
    pares = [(q, por[q['a']], por[q['b']]) for q in cargar('paginas/parejas.json') if q['a'] in por and q['b'] in por]
    vs = [(a, b) for _, a, b in pares if a.get('p') and b.get('p')]
    for q, a, b in pares:
        open(f'{S}/{dir_vs(a, b)}.html', 'w', encoding='utf-8').write(comparacion(q, a, b, vs, hoy))
    open(S + '/_redirects', 'w').write(''.join(f'/{dir_vs(b, a)} /{dir_vs(a, b)} 301\n' for _, a, b in pares))
    tar = lambda l: ''.join(f'<a class="cv" href="{dir_vs(a, b)}.html"><span><img src="img/{a["id"]}.webp" alt="" loading="lazy"><img src="img/{b["id"]}.webp" alt="" loading="lazy"></span><b>{e(corto(a))} vs {e(corto(b))}</b></a>' for a, b in l)
    gr = [('Hasta $300.000', 0, 300000), ('De $300.000 a $600.000', 300000, 600000), ('Más de $600.000', 600000, 1 << 40)]
    li = ''.join(f'<section class="cvg"><h2>{n}</h2><div class="cvs">{tar(l)}</div></section>' for n, x, y in gr if (l := [q for q in vs if x < (q[0]["p"] + q[1]["p"]) / 2 <= y]))
    open(S + '/comparaciones.html', 'w', encoding='utf-8').write(marco('Comparaciones de celulares en Chile | Celu Justo', f'{len(vs)} comparaciones de celulares, con notas, precios de hoy en Chile y cuál conviene.', 'comparaciones', f'<p class="mig"><a href="./">Inicio</a> › Comparaciones</p><h1>Comparaciones</h1><p class="res">Dos celulares frente a frente, con sus notas, sus precios de hoy y cuál conviene. ¿No está la tuya? Compara dos o tres celulares en <a href="./">Celu Justo</a>.</p>{li}'))
    for c in todos:
        open(f'{S}/{c["slug"]}.html', 'w', encoding='utf-8').write(pagina(c, c['of'], hi.get(c['id']) or {}, ht.get(c['id']) or {}, todos, hoy, vs, hc.get(c['id'])))
    for c in sin:
        open(f'{S}/{c["slug"]}.html', 'w', encoding='utf-8').write(agotado(c, hi.get(c['id']) or {}, ht.get(c['id']) or {}, hoy, hc.get(c['id'])))
    open(S + '/404.html', 'w', encoding='utf-8').write(marco('Página no encontrada | Celu Justo', 'Esta página no existe.', '404', '<h1>Esta página no existe</h1><p class="res">Puede que el link esté mal escrito o que haya cambiado.</p><p class="bot"><a class="cta" href="./">Ir al inicio</a><a class="sec" href="celulares.html">Todos los celulares</a></p>', extra='<meta name="robots" content="noindex"><base href="/">'))
    hechas = [(x, L) for x in LISTAS if len(L := elegir(todos, hi, hoy, x[2], x[3])) >= 2]
    for x, L in hechas:
        open(f'{S}/{x[0]}.html', 'w', encoding='utf-8').write(lista(x, L, [y for y, _ in hechas], hoy))
    json.dump({x[0]: L[0]['id'] for x, L in hechas}, open(S + '/listas.json', 'w'))  # el primero de cada lista, para la portada
    tj = ''.join(f'<a class="cv lsh" href="{x[0]}.html"><span>{"".join(f"""<img src="img/{c["id"]}.webp" alt="" loading="lazy">""" for c in L[:3])}</span><b>{x[1]}</b><small>1.º {e(corto(L[0]))}</small></a>' for x, L in hechas)
    open(S + '/mejores-celulares.html', 'w', encoding='utf-8').write(marco('Mejores celulares en Chile por precio | Celu Justo', 'Los mejores celulares según tu presupuesto, su cámara o su batería, con nota y precio de hoy en tiendas chilenas.', 'mejores-celulares', f'<p class="mig"><a href="./">Inicio</a> › Mejores celulares</p><h1>Mejores celulares</h1><p class="res">Elige tu presupuesto o lo que más te importa. Las listas se arman con las notas y los precios de hoy.</p><div class="cvs">{tj}</div>'))
    mar = {}
    for c in todos:
        mar.setdefault(c['marca'], []).append(c)
    orden = sorted(mar, key=lambda m: -len(mar[m]))
    cu = (f'<p class="mig"><a href="./">Inicio</a> › Celulares</p><h1>Todos los celulares</h1><p class="res">{len(todos)} modelos a la venta en Chile, con su precio más bajo de hoy y su nota. ¿No sabes cuál? Mira los <a href="mejores-celulares.html">mejores por precio</a>.</p><p class="ind">'
          + ''.join(f'<a href="#{m.lower()}">{e(m)} <small>{len(mar[m])}</small></a>' for m in orden) + '</p>')
    for m in orden:
        cu += f'<section id="{m.lower()}"><h2>{e(m)}</h2><div class="riv">' + ''.join(tarjeta(x) for x in sorted(mar[m], key=lambda x: -x['nota'])) + '</div></section>'
    ag = sorted((c for c in sin if not c['imp']), key=lambda c: c['nombre'])
    if ag:
        cu += '<section id="sin-stock"><h2>Sin precio por ahora</h2><p class="res">Hoy no los encontramos en Hites, ABC, Entel ni MacOnline, pero puedes ver su nota y su ficha.</p><p class="ind">' + ''.join(f'<a href="{c["slug"]}.html">{e(re.sub("^(Samsung |Xiaomi (?=Redmi|POCO))", "", c["nombre"]))}</a>' for c in ag) + '</p></section>'
    open(S + '/celulares.html', 'w', encoding='utf-8').write(marco('Celulares en Chile: precios y notas | Celu Justo', f'{len(todos)} celulares a la venta en Chile, por marca, con su precio más bajo de hoy y su nota de 0 a 10.', 'celulares', cu))
    if os.path.abspath(S) != R:
        for f in ('estilo.css', 'pagina.js', 'inter.woff2'):
            shutil.copy(R + '/paginas/' + f, S + '/paginas/' + f)
    urls = ['', 'celulares', 'comparaciones', 'mejores-celulares'] + [x[0] for x, _ in hechas] + [c['slug'] for c in todos + ag] + [dir_vs(a, b) for _, a, b in pares if not (a['imp'] or b['imp'])]
    open(S + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                        + ''.join(f'<url><loc>{BASE}/{u}</loc><lastmod>{hoy}</lastmod></url>\n' for u in urls) + '</urlset>\n')
    open(S + '/robots.txt', 'w').write(f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')
    print(len(todos), 'páginas con precio y', len(sin), 'sin stock;', len(vs), 'comparaciones')


if __name__ == '__main__':
    main()
