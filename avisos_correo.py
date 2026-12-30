"""Avisos de baja de precio por correo (13.62). Corre después de actualizar_precios.py.

Necesita dos secretos de GitHub: FIREBASE_CUENTA (cuenta de servicio de Google, en JSON) y RESEND_KEY (clave que solo envía).
Sin ellos no hace nada.
El repositorio y sus registros son públicos: aquí nunca se imprime un correo, un nombre ni un código de cuenta."""
import datetime, html, json, os, re, secrets, sys, time, urllib.error, urllib.request
from zoneinfo import ZoneInfo

R = os.path.dirname(os.path.abspath(__file__))
WEB = 'https://celujusto.cl'
DE = 'Celu Justo <avisos@celujusto.cl>'
BAJA = .03      # desde 3% menos que cuando lo guardó
ABIERTO = False # en prueba: solo se le escribe a los administradores. Encender junto con CORREO_ON en index.html
TOPE = 90       # correos por día: el plan gratis de Resend permite 100
sys.path.insert(0, os.path.join(R, 'paginas'))
pesos = lambda n: '$' + f'{int(n):,}'.replace(',', '.')


def bajas_de(guardados, precios, antes):
    """Qué avisar a una persona. Devuelve (lista de bajas, lo ya avisado para guardar).
    Se compara con el precio que tenía al guardarlo. No repite: vuelve a avisar solo si baja otro 3% o si subió y bajó de nuevo."""
    L, ya = [], {}
    for i, g in (guardados or {}).items():
        c = precios.get(i)
        base = g.get('price') if isinstance(g, dict) else None
        a = (antes or {}).get(i) or {}
        if a.get('b') != base:
            a = {}
        if not c or not isinstance(base, (int, float)) or base <= 0:
            if a:
                ya[i] = a
            continue
        p = c['precio']
        if a and p > a['p'] * (1 + BAJA):
            a = {}
        if p <= base * (1 - BAJA) and (not a or p <= a['p'] * (1 - BAJA)):
            L.append({**c, 'id': i, 'baja': int(base - p)})
            a = {'p': p, 'b': base}
        if a:
            ya[i] = a
    return sorted(L, key=lambda x: -x['baja']), ya


def correo(L, cod):
    """(asunto, html, texto). Tablas y estilos en cada etiqueta, porque muchos correos ignoran las hojas de estilo."""
    e = html.escape
    n = len(L)
    asunto = f'Bajó el {L[0]["corto"]}: ahora {pesos(L[0]["precio"])}' if n == 1 else f'Bajaron {n} celulares que sigues'
    tit = f'Bajó el {L[0]["corto"]}' if n == 1 else asunto
    baja = f'{WEB}/#baja/{cod}'
    F = "font-family:Inter,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;"
    fila = ''.join(
        f'<tr><td style="padding:16px 0;border-top:1px solid #E6E9F1;width:76px"><a href="{WEB}/{x["slug"]}"><img src="{WEB}/img/{x["id"]}.png" alt="" height="74" style="display:block;height:74px;width:auto;max-width:66px;border:0"></a></td>'
        f'<td style="padding:16px 8px;border-top:1px solid #E6E9F1;{F}font-size:16px;line-height:1.4;color:#5B6272"><a href="{WEB}/{x["slug"]}" style="color:#111318;font-weight:600;text-decoration:none">{e(x["nombre"])}</a><br><span style="font-size:14px">en {e(x["tienda"])}</span></td>'
        f'<td align="right" style="padding:16px 0;border-top:1px solid #E6E9F1;{F}white-space:nowrap;color:#111318"><b style="font-size:20px;font-weight:600">{pesos(x["precio"])}</b><br><span style="font-size:14px;font-weight:600;color:#157A3A">Bajó {pesos(x["baja"])}</span></td></tr>' for x in L[:12])
    h = (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="color-scheme" content="light"><title>{e(asunto)}</title></head>'
         f'<body style="margin:0;padding:24px 12px;background:#E9EEFB"><table role="presentation" align="center" cellpadding="0" cellspacing="0" style="width:100%;max-width:560px;margin:0 auto;background:#ffffff;border-radius:24px"><tr><td style="padding:28px">'
         f'<table role="presentation" cellpadding="0" cellspacing="0"><tr><td><img src="{WEB}/icono.png" alt="" width="32" height="32" style="display:block;border-radius:8px"></td><td style="padding-left:10px;{F}font-size:18px;font-weight:700;color:#111318">Celu Justo</td></tr></table>'
         f'<h1 style="margin:22px 0 18px;{F}font-size:26px;line-height:1.2;font-weight:600;color:#111318">{e(tit)}</h1>'
         f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{fila}</table>'
         f'<p style="margin:20px 0"><a href="{WEB}/" style="display:block;padding:15px;border-radius:99px;background:#0C66D3;color:#ffffff;text-align:center;text-decoration:none;{F}font-size:16px;font-weight:600">Ver los celulares que sigo</a></p>'
         f'<p style="margin:0;{F}font-size:14px;line-height:1.5;color:#5B6272">La baja es desde el día en que lo guardaste. Confirma precio y stock en la tienda antes de comprar.<br><br>Te escribimos porque activaste los avisos en celujusto.cl. <a href="{baja}" style="color:#5B6272">No recibir más avisos</a></p>'
         '</td></tr></table></body></html>')
    tx = tit + '\n\n' + '\n'.join(f'{x["nombre"]}: {pesos(x["precio"])} en {x["tienda"]} (bajó {pesos(x["baja"])})\n{WEB}/{x["slug"]}' for x in L[:12]) + f'\n\nConfirma precio y stock en la tienda antes de comprar.\n\nNo recibir más avisos: {baja}\n'
    return asunto, h, tx


def precios_hoy():
    """Precio de fiar de cada celular: la misma regla de las listas, para no avisar por un precio dudoso."""
    import generar as G
    P = json.load(open(f'{R}/prices.json', encoding='utf-8'))
    H = json.load(open(f'{R}/historial.json', encoding='utf-8'))
    H = H.get('phones', H)
    o = {}
    for c in json.load(open(f'{R}/paginas/fichas.json', encoding='utf-8')):
        q = P['phones'].get(c['id']) or {}
        of = sorted((x for x in q.get('offers', []) if x.get('price')), key=lambda x: x['price'])
        if not of or q.get('stock') is False:
            continue
        f = G.de_fiar({**c, 'of': of}, H.get(c['id']) or {}, None)
        if f:
            o[c['id']] = {'precio': f['price'], 'tienda': G.tienda(f['store']), 'nombre': c['nombre'], 'corto': c['corto'], 'slug': c['slug']}
    return o


class Nube:
    """Firestore y los correos de las cuentas, con la cuenta de servicio."""
    def __init__(s, cuenta):
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request
        c = service_account.Credentials.from_service_account_info(cuenta, scopes=['https://www.googleapis.com/auth/datastore', 'https://www.googleapis.com/auth/identitytoolkit'])
        c.refresh(Request())
        s.t, s.pid = c.token, cuenta['project_id']
        s.b = f'https://firestore.googleapis.com/v1/projects/{s.pid}/databases/(default)/documents'

    def pide(s, m, u, d=None):
        q = urllib.request.Request(u, method=m, data=json.dumps(d).encode() if d is not None else None, headers={'Authorization': 'Bearer ' + s.t, 'Content-Type': 'application/json'})
        return json.loads(urllib.request.urlopen(q, timeout=30).read() or b'{}')

    def todos(s, col, campo=None):
        q = {'from': [{'collectionId': col}]}
        if campo:
            q['where'] = {'fieldFilter': {'field': {'fieldPath': campo}, 'op': 'EQUAL', 'value': {'booleanValue': True}}}
        return {x['document']['name'].split('/')[-1]: leer(x['document'].get('fields', {})) for x in s.pide('POST', s.b + ':runQuery', {'structuredQuery': q}) if 'document' in x}

    def pone(s, ruta, d):
        s.pide('PATCH', f'{s.b}/{ruta}?' + '&'.join('updateMask.fieldPaths=' + k for k in d), {'fields': {k: poner(v) for k, v in d.items()}})

    def borra(s, ruta):
        s.pide('DELETE', f'{s.b}/{ruta}')

    def correos(s, uids):
        o = {}
        for i in range(0, len(uids), 100):
            for u in s.pide('POST', f'https://identitytoolkit.googleapis.com/v1/projects/{s.pid}/accounts:lookup', {'localId': uids[i:i + 100]}).get('users', []):
                if u.get('email') and u.get('emailVerified') and not u.get('disabled'):
                    o[u['localId']] = u['email']
        return o


def leer(f):
    def v(x):
        k, y = next(iter(x.items()))
        return {'integerValue': lambda: int(y), 'mapValue': lambda: leer(y.get('fields', {})), 'arrayValue': lambda: [v(z) for z in y.get('values', [])], 'nullValue': lambda: None}.get(k, lambda: y)()
    return {k: v(x) for k, x in f.items()}


def poner(x):
    if isinstance(x, bool):
        return {'booleanValue': x}
    if isinstance(x, int):
        return {'integerValue': str(x)}
    if isinstance(x, float):
        return {'doubleValue': x}
    if isinstance(x, dict):
        return {'mapValue': {'fields': {k: poner(v) for k, v in x.items()}}}
    return {'stringValue': str(x)}


def resend(clave, para, asunto, h, tx, cod, unica):
    d = {'from': DE, 'to': [para], 'subject': asunto, 'html': h, 'text': tx, 'headers': {'List-Unsubscribe': f'<{WEB}/#baja/{cod}>'}}
    q = urllib.request.Request('https://api.resend.com/emails', data=json.dumps(d).encode(), headers={'Authorization': 'Bearer ' + clave, 'Content-Type': 'application/json', 'Idempotency-Key': unica, 'User-Agent': 'celu-justo'})
    urllib.request.urlopen(q, timeout=30).read()


def correr(nube, enviar, precios, ahora, abierto=ABIERTO, muestra=False):
    """Una pasada completa. Devuelve cuántos correos salieron y cuántos fallaron.
    muestra: manda a los administradores un correo de ejemplo con lo que siguen, aunque no haya bajado, y no lo anota."""
    hoy = ahora.date().isoformat()
    est = nube.todos('avisos')
    # Primero las bajas: quien pidió no recibir más queda fuera antes de enviar nada
    ped = nube.todos('bajas')
    fuera = set()
    for uid, a in est.items():
        if a.get('cod') in ped:
            nube.pone('usuarios/' + uid, {'correo': False})
            fuera.add(uid)
    for cod in ped:
        nube.borra('bajas/' + cod)
    if not 9 <= ahora.hour < 21 and not muestra:
        return 0, 0
    solo = None if abierto and not muestra else set(nube.todos('admins'))
    enviados = sum(a.get('dia') == hoy for a in est.values())
    pend = []
    act = nube.todos('usuarios', 'correo')
    for uid, u in act.items():
        a = est.get(uid) or {}
        if uid in fuera or (solo is not None and uid not in solo):
            continue
        if muestra:
            L = [{**precios[i], 'id': i, 'baja': 10000} for i in (u.get('guardados') or {}) if i in precios][:3]
            if L:
                pend.append((uid, L, a.get('ya') or {}, a.get('cod') or secrets.token_hex(16)))
            continue
        if a.get('dia') == hoy:
            continue
        L, ya = bajas_de(u.get('guardados'), precios, a.get('ya'))
        if L:
            pend.append((uid, L, ya, a.get('cod') or secrets.token_hex(16)))
        elif ya != (a.get('ya') or {}):
            nube.pone('avisos/' + uid, {'ya': ya})
    dir_ = nube.correos([x[0] for x in pend]) if pend else {}
    if muestra:  # solo cantidades: el registro es público
        print(f'Conteo: {len(solo)} administradores, {len(act)} cuentas con el aviso prendido, {len(set(act) & solo)} de ellas administradoras, {len(pend)} con celulares, {len(dir_)} con correo confirmado')
    ok = mal = 0
    for uid, L, ya, cod in pend:
        if uid not in dir_ or enviados + ok >= TOPE:
            continue
        try:
            # El código se guarda antes: si el correo sale, su link de baja ya funciona
            nube.pone('avisos/' + uid, {'cod': cod})
            asunto, h, tx = correo(L, cod)
            if muestra:
                asunto = 'Prueba (bajas de ejemplo): ' + asunto
            enviar(dir_[uid], asunto, h, tx, cod, f'{cod}-{hoy}' + ('-m' + secrets.token_hex(4) if muestra else ''))
            if not muestra:
                nube.pone('avisos/' + uid, {'cod': cod, 'dia': hoy, 'ya': ya})
            ok += 1
        except Exception as x:
            mal += 1
            print('Un envío falló:', type(x).__name__, getattr(x, 'code', ''))
        time.sleep(.2)
    return ok, mal


def probar(cu, cl):
    """Revisa las dos claves sin escribirle a nadie ni cambiar datos. Solo dice si cada parte funciona: el registro es público."""
    def paso(n, f):
        try:
            f()
            print('OK ', n)
            return True
        except Exception as x:
            d = ''
            if isinstance(x, urllib.error.HTTPError):
                try:
                    j = json.loads(x.read())
                    d = str((j.get('error') or {}).get('status') if isinstance(j.get('error'), dict) else j.get('name') or '')[:60]
                except Exception:
                    pass
            print('MAL', n, type(x).__name__, getattr(x, 'code', ''), d)
            return False
    n = []
    ok = paso('llave de Google', lambda: n.append(Nube(json.loads(cu))))
    if ok:
        ok = all([paso('leer la base de datos', lambda: n[0].todos('usuarios', 'correo')), paso('leer las cuentas', lambda: n[0].correos(['prueba-no-existe']))])
    cod = '0' * 32
    muestra = [{'id': 's26', 'slug': 'galaxy-s26', 'nombre': 'Samsung Galaxy S26', 'corto': 'Galaxy S26', 'tienda': 'Tienda de prueba', 'precio': 1000, 'baja': 100}]
    return paso('enviar con Resend (a su casilla de prueba)', lambda: resend(cl, 'delivered@resend.dev', *correo(muestra, cod), cod, 'prueba-' + secrets.token_hex(6))) and ok


if __name__ == '__main__':
    cu, cl = os.environ.get('FIREBASE_CUENTA'), os.environ.get('RESEND_KEY')
    if '--probar' in sys.argv:
        sys.exit(0 if cu and cl and probar(cu, cl) else 1)
    if not cu or not cl:
        sys.exit(print('Avisos por correo: sin configurar, no se envía nada'))
    try:
        ok, mal = correr(Nube(json.loads(cu)), lambda *a: resend(cl, *a), precios_hoy(), datetime.datetime.now(ZoneInfo('America/Santiago')), muestra='--muestra' in sys.argv)
        print(f'Avisos por correo: {ok} enviados, {mal} con error')
    except Exception as x:   # un problema aquí no debe detener los precios, ni mostrar datos en el registro
        print('Avisos por correo: no se pudo completar.', type(x).__name__, getattr(x, 'code', ''))
