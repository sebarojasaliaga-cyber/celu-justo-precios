"""
Celu Justo: actualiza prices.json con precios de tiendas chilenas.

Fuente principal: la API pública de SoloTodo (publicapi.solotodo.com).
- No necesita clave y se consultan TODOS los modelos cada día.
- Solo equipos nuevos, disponibles, sin plan de operador, de las tiendas de TIENDAS_SOLOTODO.
- El precio guardado es el precio normal (el de cualquier medio de pago), no el de tarjeta.
- Si un modelo no tiene foto, se toma la de SoloTodo.

Respaldo: Google Shopping vía SerpApi, solo si existe SERPAPI_KEY (en GitHub: un "secret").
- Se usa para los modelos que SoloTodo no trajo ese día, máximo POR_DIA búsquedas,
  para no pasar de las 250 búsquedas gratis al mes.

Además guarda, por modelo: precio con tarjeta de la tienda (card_price en cada oferta),
reacondicionados (refurbished), ofertas con plan de operador (plan_offers), si se vende
nuevo en una tienda chilena establecida (sold_in_chile) y un resumen del historial de
precios con la señal de "buen precio" (price_stats). El historial diario va en historial.json.

Siempre conserva las ofertas anteriores de un modelo si ese día no salió nada útil
(cada oferta lleva su fecha). Filtra almacenamiento correcto y precios fuera de rango.
"""
import json, os, time, unicodedata, urllib.parse, urllib.request
from datetime import date

POR_DIA = 5
ARCHIVO = "prices.json"

# id de la app: búsqueda, palabras obligatorias en el título, almacenamiento, precio de referencia
MODELOS = {
    "a26":   {"st": "galaxy a26", "q": "Samsung Galaxy A26 5G 128GB",        "debe": ["a26"],          "gb": "128",  "ref": 179900},
    "ef60":  {"st": "edge 60 fusion", "q": "Motorola Edge 60 Fusion 256GB",      "debe": ["edge 60 fusion"], "gb": "256", "ref": 199990},
    "rn14p": {"st": "redmi note 14 pro", "q": "Xiaomi Redmi Note 14 Pro 5G 256GB",  "debe": ["note 14 pro"],  "gb": "256",  "ref": 283990, "no": ["pro+", "pro 4g"]},
    "rn17p": {"st": "redmi note 17 pro", "q": "Xiaomi Redmi Note 17 Pro 5G 256GB",  "debe": ["note 17 pro"],  "gb": "256",  "ref": 379990, "no": ["pro+", "pro 4g"]},
    "x7p":   {"st": "poco x7 pro", "q": "POCO X7 Pro 256GB",                  "debe": ["x7 pro"],       "gb": "256",  "ref": 409990},
    "s25fe": {"st": "galaxy s25 fe", "q": "Samsung Galaxy S25 FE 5G 256GB",     "debe": ["s25 fe"],       "gb": "256",  "ref": 448800},
    "x8p":   {"st": "poco x8 pro", "q": "POCO X8 Pro 256GB",                  "debe": ["x8 pro"],       "gb": "256",  "ref": 449990},
    "a57":   {"st": "galaxy a57", "q": "Samsung Galaxy A57 5G 256GB",        "debe": ["a57"],          "gb": "256",  "ref": 479990},
    "s25u":  {"st": "galaxy s25 ultra", "q": "Samsung Galaxy S25 Ultra 256GB",     "debe": ["s25", "ultra"], "gb": "256",  "ref": 769990},
    "s26u":  {"st": "galaxy s26 ultra", "q": "Samsung Galaxy S26 Ultra 512GB",     "debe": ["s26", "ultra"], "gb": "512",  "ref": 1399990},
    "x17u":  {"st": "xiaomi 17 ultra", "q": "Xiaomi 17 Ultra 512GB",              "debe": ["17 ultra"],     "gb": "512",  "ref": 1299990},
    # Solo para traer la foto (su precio viene de MSF Sale, no de este script)
    "p11p":  {"st": "pixel 11 pro", "q": "Google Pixel 11 Pro",               "debe": ["pixel 11 pro"], "no": ["xl", "fold"], "solo_img": True},
    "fold8": {"st": "fold 8", "q": "Samsung Galaxy Z Fold 8",           "debe": ["fold", "8"],    "solo_img": True},
    "fx10":  {"st": "find x10", "q": "Oppo Find X10 Pro Max",              "debe": ["find x10", "max"], "solo_img": True},
    "x500":  {"st": "x500", "q": "Vivo X500 Pro Max",                  "debe": ["x500", "max"],  "solo_img": True},
    "x17":   {"st": "xiaomi 17", "q": "Xiaomi 17 512GB",                    "debe": ["xiaomi 17"],    "gb": "512",  "ref": 899990,
              "no": ["ultra", "17t", "17 pro", "17 max"]},
    # Los más vendidos en Chile (rankings 2025 de Movistar, Claro y WOM). Sin "ref":
    # el rango de precio se calcula solo, descartando lo que se aleja mucho de la mediana.
    "ip13":  {"st": "iphone 13", "q": "iPhone 13 128GB",                  "debe": ["iphone 13"],    "gb": "128",  "no": ["pro", "mini"]},
    "ip15":  {"st": "iphone 15", "q": "iPhone 15 128GB",                  "debe": ["iphone 15"],    "gb": "128",  "no": ["pro", "plus"]},
    "ip16":  {"st": "iphone 16", "q": "iPhone 16 128GB",                  "debe": ["iphone 16"],    "gb": "128",  "no": ["pro", "plus", "16e"]},
    "ip17":  {"st": "iphone 17", "q": "iPhone 17 256GB",                  "debe": ["iphone 17"],    "gb": "256",  "no": ["pro", "air", "17e"]},
    "a06":   {"st": "galaxy a06", "q": "Samsung Galaxy A06 128GB",        "debe": ["a06"],          "gb": "128"},
    "a16":   {"st": "galaxy a16", "q": "Samsung Galaxy A16 5G 128GB",     "debe": ["a16"],          "gb": "128",  "no": ["4g"]},
    "hx6b":  {"st": "honor x6b", "q": "Honor X6b 256GB",                  "debe": ["x6b"],          "gb": "256"},
    "hx5bp": {"st": "honor x5b plus", "q": "Honor X5b Plus 256GB",        "debe": ["x5b", "plus"],  "gb": "256"},
    "hm7l":  {"st": "honor magic 7 lite", "q": "Honor Magic 7 Lite 512GB", "debe": ["magic 7 lite"], "gb": "512"},
    "g35":   {"st": "moto g35", "q": "Motorola Moto G35 5G 128GB",        "debe": ["g35"],          "gb": "128"},
    "g55":   {"st": "moto g55", "q": "Motorola Moto G55 5G 256GB",        "debe": ["g55"],          "gb": "256"},
    "r14c":  {"st": "redmi 14c", "q": "Xiaomi Redmi 14C 256GB",           "debe": ["redmi 14c"],    "gb": "256"},
    "rn14":  {"st": "redmi note 14", "q": "Xiaomi Redmi Note 14 5G 256GB", "debe": ["note 14"],     "gb": "256",  "no": ["pro", "4g"]},
}

# Tiendas chilenas aceptadas (se compara sin tildes ni mayúsculas) y cómo se muestran.
TIENDAS = {
    "falabella": "Falabella", "paris": "Paris", "ripley": "Ripley", "lider": "Lider",
    "hites": "Hites", "abc": "ABC", "entel": "Entel", "movistar": "Movistar", "wom": "WOM",
    "claro": "Claro", "mercadolibre": "MercadoLibre", "mercado libre": "MercadoLibre",
    "pcfactory": "PC Factory", "pc factory": "PC Factory", "la polar": "La Polar",
    "lapolar": "La Polar", "tottus": "Tottus", "sodimac": "Sodimac", "spdigital": "SP Digital",
}
EXCLUIR = ["funda", "case", "protector", "mica", "cargador", "cable", "carcasa", "vidrio",
           "lamina", "soporte", "reacondicionado", "usado", "repuesto", "pantalla de"]
OTROS_GB = ["64", "128", "256", "512", "1tb", "1 tb"]


def norm(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()
    return s


def tienda_chilena(nombre):
    n = norm(nombre)
    for clave, bonito in TIENDAS.items():
        if clave in n:
            return bonito
    return None


def almacenamiento_ok(titulo, gb):
    if not gb:
        return True
    t = norm(titulo)
    if gb in t:
        return True
    # si el título nombra otra capacidad distinta, es otra versión
    return not any((o + "gb" in t.replace(" ", "")) for o in OTROS_GB if o != gb)


def buscar(q, key):
    params = {"engine": "google_shopping", "q": q, "gl": "cl", "hl": "es",
              "google_domain": "google.cl", "api_key": key}
    url = "https://serpapi.com/search.json?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def ofertas_de(data, m, hoy):
    por_tienda = {}
    for it in data.get("shopping_results", []):
        precio, titulo = it.get("extracted_price"), it.get("title", "")
        tienda = tienda_chilena(it.get("source"))
        if not (precio and tienda):
            continue
        t = norm(titulo)
        if not all(p in t for p in m["debe"]) or any(x in t for x in EXCLUIR + m.get("no", [])):
            continue
        if not almacenamiento_ok(titulo, m["gb"]):
            continue
        if m.get("ref") and not (0.55 * m["ref"] <= precio <= 1.45 * m["ref"]):
            continue
        url = it.get("product_link") or it.get("link") or ""
        if tienda not in por_tienda or precio < por_tienda[tienda]["price"]:
            por_tienda[tienda] = {"store": tienda, "price": int(round(precio)), "url": url, "date": hoy}
    return filtrar_mediana(sorted(por_tienda.values(), key=lambda o: o["price"]), m)


def filtrar_mediana(ofertas, m):
    """Para modelos sin precio de referencia: descarta precios muy lejos de la mediana
    (accesorios, otra versión, errores de la tienda)."""
    if m.get("ref") or not ofertas:
        return ofertas
    ofertas = [o for o in ofertas if o["price"] >= PRECIO_MINIMO]
    precios = sorted(o["price"] for o in ofertas)
    if len(precios) >= 3:
        med = precios[len(precios) // 2]
        return [o for o in ofertas if 0.6 * med <= o["price"] <= 1.6 * med]
    # con una o dos ofertas no hay mediana confiable: se descarta lo que vale menos de la mitad
    return [o for o in ofertas if o["price"] >= 0.5 * max(precios)] if precios else []


PRECIO_MINIMO = 50000  # ningún celular de la lista cuesta menos; bajo esto es un accesorio


def mejor_img(data, m):
    """Foto del primer resultado que corresponde al modelo (miniatura de Google Shopping)."""
    for it in data.get("shopping_results", []):
        t = norm(it.get("title", ""))
        img = it.get("thumbnail")
        if img and all(p in t for p in m["debe"]) and not any(x in t for x in EXCLUIR + m.get("no", [])) \
                and almacenamiento_ok(it.get("title", ""), m.get("gb")):
            return img
    return None


# ---------------------------------------------------------------- SoloTodo
SOLOTODO = "https://publicapi.solotodo.com"
CATEGORIA_CELULARES = 6
# id de tienda en SoloTodo -> nombre que muestra la app. Solo tiendas principales
# (sin marketplace de terceros ni "Claro Up", que es financiamiento con plan).
TIENDAS_SOLOTODO = {
    9: "Falabella", 11: "Paris", 18: "Ripley", 43: "Lider", 87: "Hites",
    30: "ABC", 5: "La Polar", 170: "Tottus", 67: "Sodimac",
    38: "Entel", 181: "Entel", 37: "Movistar", 167: "Movistar",
    61: "Claro", 176: "Claro", 85: "WOM",
    260: "MercadoLibre", 12: "PC Factory", 86: "SP Digital",
}
NUEVO = "https://schema.org/NewCondition"
REACONDICIONADO = "https://schema.org/RefurbishedCondition"
# Marketplaces: pueden vender equipos importados, así que no cuentan como "tienda chilena".
TIENDAS_MARKETPLACE = {"MercadoLibre"}
# El "precio oferta" de SoloTodo es el precio con un medio de pago especial. Solo en estas
# tiendas corresponde a su propia tarjeta; en operadores y tiendas de computación significa
# otra cosa (portabilidad, transferencia), así que ahí no se guarda.
TARJETAS = {"Falabella": "CMR", "Tottus": "CMR", "Sodimac": "CMR", "Paris": "Tarjeta Cencosud",
            "Ripley": "Tarjeta Ripley", "Lider": "Tarjeta Lider BCI", "Hites": "Tarjeta Hites",
            "ABC": "Tarjeta ABC", "La Polar": "Tarjeta La Polar"}
PAUSA = 1.0  # segundos entre consultas, para no cargar el servidor de SoloTodo


def st_get(ruta, params):
    url = f"{SOLOTODO}{ruta}?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers={"User-Agent": "CeluJusto-precios/1.0",
                                               "Accept": "application/json"})
    for intento in range(2):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception:
            if intento:
                raise
            time.sleep(5)
        finally:
            time.sleep(PAUSA)


def nombre_ok(nombre, m):
    """El nombre de SoloTodo corresponde al modelo (palabras, exclusiones y almacenamiento)."""
    n = norm(nombre)
    return (all(p in n for p in m["debe"])
            and not any(x in n for x in EXCLUIR + m.get("no", []))
            and almacenamiento_ok(nombre, m.get("gb")))


def productos_solotodo(m):
    """Productos de SoloTodo (cada color es uno distinto) que calzan con el modelo."""
    data = st_get(f"/categories/{CATEGORIA_CELULARES}/browse/", {"search": m["st"], "page_size": 50})
    vistos = {}
    for bucket in data.get("results", []):
        for entrada in bucket.get("product_entries", []):
            prod = entrada.get("product") or {}
            if prod.get("id") and nombre_ok(prod.get("name", ""), m):
                vistos[prod["id"]] = prod
    return list(vistos.values())


def precio(valor):
    try:
        return int(round(float(valor)))
    except (TypeError, ValueError):
        return None


def datos_solotodo(m, hoy):
    """Todo lo que SoloTodo dice del modelo, en un solo recorrido:
    - ofertas: equipos nuevos sin plan, una por tienda (la más barata), con precio con tarjeta si hay.
    - reacondicionados: misma idea, pero equipos reacondicionados.
    - con_plan: el equipo vendido junto a un plan de operador (cuota mensual del plan).
    - en_tienda_chilena: si alguna tienda establecida lo vende nuevo (y por ley debe estar
      homologado: multibanda y alertas SAE).
    - foto."""
    productos = productos_solotodo(m)
    foto = next((p.get("picture_url") for p in productos if p.get("picture_url")), None)
    nuevas, reacond, plan = {}, {}, []
    en_tienda_chilena = False
    for prod in productos:
        data = st_get("/products/available_entities/", {"ids": prod["id"]})
        for res in data.get("results", []):
            if (res.get("product") or {}).get("id") != prod["id"]:
                continue
            for e in res.get("entities", []):
                tienda = TIENDAS_SOLOTODO.get(e.get("store_id"))
                reg = e.get("active_registry") or {}
                if not tienda or e.get("is_visible") is False or not reg.get("is_available"):
                    continue
                normal = precio(reg.get("normal_price"))
                if not normal:
                    continue
                oferta = precio(reg.get("offer_price"))
                url = e.get("external_url") or ""
                condicion = e.get("condition") or ""

                if e.get("cell_plan_name") or reg.get("cell_monthly_payment"):
                    if condicion == NUEVO:
                        plan.append({"store": tienda, "plan": e.get("cell_plan_name") or "",
                                     "price": normal,
                                     "monthly": precio(reg.get("cell_monthly_payment")) or None,
                                     "url": url, "date": hoy})
                    continue

                if condicion == NUEVO:
                    if tienda not in TIENDAS_MARKETPLACE:
                        en_tienda_chilena = True
                    destino, minimo, maximo = nuevas, 0.55, 1.45
                elif condicion == REACONDICIONADO:
                    destino, minimo, maximo = reacond, 0.25, 1.2
                else:
                    continue
                if m.get("ref") and not (minimo * m["ref"] <= normal <= maximo * m["ref"]):
                    continue
                o = {"store": tienda, "price": normal, "url": url, "date": hoy}
                if oferta and oferta < normal and tienda in TARJETAS:
                    o["card_price"] = oferta  # precio pagando con la tarjeta de la tienda
                    o["card_name"] = TARJETAS[tienda]
                actual = destino.get(tienda)
                if not actual or min(o["price"], o.get("card_price", o["price"])) < \
                        min(actual["price"], actual.get("card_price", actual["price"])):
                    destino[tienda] = o

    ofertas = filtrar_mediana(sorted(nuevas.values(), key=lambda o: o["price"]), m)
    reacond = sorted(reacond.values(), key=lambda o: o["price"])
    if ofertas:  # un reacondicionado que cuesta más que el nuevo no sirve de nada
        tope = min(o["price"] for o in ofertas)
        reacond = [o for o in reacond if o["price"] < tope]
    vistos, unicos = set(), []
    for o in sorted(plan, key=lambda o: (o["monthly"] or 10**9, o["price"])):
        clave = (o["store"], o["price"], o["monthly"])
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(o)
    plan = unicos[:6]
    return {"ofertas": ofertas, "reacondicionados": reacond, "con_plan": plan,
            "en_tienda_chilena": en_tienda_chilena, "foto": foto}


# ---------------------------------------------------------------- historial
HISTORIAL = "historial.json"
DIAS_HISTORIAL = 400


def minimos(ofertas, hoy):
    """Precio más bajo de hoy: normal y pagando con tarjeta de la tienda."""
    de_hoy = [o for o in ofertas if o.get("date") == hoy]
    if not de_hoy:
        return None
    normal = min(o["price"] for o in de_hoy)
    tarjeta = min(o.get("card_price", o["price"]) for o in de_hoy)
    return [normal, tarjeta]


def resumen_precio(serie, hoy):
    """Compara el precio de hoy con su historia. serie = {fecha: [normal, tarjeta]}.
    signal: "buen_precio" (cerca del mínimo de 90 días), "alto" (sobre lo habitual del
    último mes, típico de alzas antes de un evento), "normal" o "sin_datos" (menos de 14 días)."""
    from datetime import date as _d
    h = _d.fromisoformat(hoy)
    puntos = sorted((_d.fromisoformat(f), v[0]) for f, v in serie.items())
    if not puntos or puntos[-1][0] != h:
        return None
    actual = puntos[-1][1]
    ult = lambda dias: [p for f, p in puntos if (h - f).days < dias]
    d30, d90 = ult(30), ult(90)
    r = {"days": len(puntos), "since": puntos[0][0].isoformat(), "today": actual,
         "min_30": min(d30), "min_90": min(d90), "min_all": min(p for _, p in puntos)}
    hace7 = [p for f, p in puntos if (h - f).days == 7]
    if hace7:
        r["change_7d"] = round(100 * (actual - hace7[0]) / hace7[0], 1)
    if len(puntos) < 14:
        r["signal"] = "sin_datos"
    else:
        mediana30 = sorted(d30)[len(d30) // 2]
        if actual <= 1.03 * r["min_90"]:
            r["signal"] = "buen_precio"
        elif actual >= 1.05 * mediana30:
            r["signal"] = "alto"
        else:
            r["signal"] = "normal"
    return r


def cargar(nombre, vacio):
    try:
        with open(nombre, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return vacio


def guardar(nombre, datos):
    with open(nombre, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- principal
def main():
    key = os.environ.get("SERPAPI_KEY", "").strip()
    hoy = date.today()
    hoy_s = hoy.isoformat()
    salida = cargar(ARCHIVO, {"phones": {}})
    salida.setdefault("phones", {})

    # 1) SoloTodo: todos los modelos, todos los días
    sin_precio = []
    print("SoloTodo:")
    for pid, m in MODELOS.items():
        entrada = salida["phones"].setdefault(pid, {})
        entrada["name"] = m["q"]
        try:
            d = datos_solotodo(m, hoy_s)
        except Exception as e:
            print(f"  {pid}: error {e}")
            d = None
        if d:
            entrada["sold_in_chile"] = d["en_tienda_chilena"]
            if d["foto"] and not entrada.get("img"):
                entrada["img"] = d["foto"]
        if m.get("solo_img"):
            print(f"  {pid}: solo foto, en tienda chilena: {d and d['en_tienda_chilena']}")
            continue
        lista = d["ofertas"] if d else []
        if lista:
            entrada["offers"] = lista
        else:
            sin_precio.append(pid)
        if d:
            entrada["refurbished"] = d["reacondicionados"]
            entrada["plan_offers"] = d["con_plan"]
        print(f"  {pid}: {len(lista)} tiendas -> " + ", ".join(
            f"{o['store']} {o['price']}" + (f" (tarjeta {o['card_price']})" if "card_price" in o else "")
            for o in lista) + (f" | {len(d['reacondicionados'])} reacond., {len(d['con_plan'])} con plan" if d else ""))

    # 2) SerpApi (opcional): solo para lo que SoloTodo no trajo, con tope diario
    if not key:
        print("Sin SERPAPI_KEY: se omite el respaldo de Google Shopping.")
    else:
        gastadas = 0
        if sin_precio:
            inicio = hoy.toordinal() % len(sin_precio)
            hoy_ids = [sin_precio[(inicio + i) % len(sin_precio)] for i in range(min(POR_DIA, len(sin_precio)))]
            print("SerpApi (sin precio en SoloTodo):", ", ".join(hoy_ids))
            for pid in hoy_ids:
                m = MODELOS[pid]
                gastadas += 1
                try:
                    data = buscar(m["q"], key)
                except Exception as e:
                    print(f"  {pid}: error {e}")
                    continue
                if data.get("error"):
                    print(f"  {pid}: SerpApi dice {data['error']}")
                    continue
                lista = ofertas_de(data, m, hoy_s)
                img = mejor_img(data, m)
                print(f"  {pid}: {len(lista)} tiendas -> " + ", ".join(f"{o['store']} {o['price']}" for o in lista))
                entrada = salida["phones"].setdefault(pid, {})
                if lista:  # si no salió nada útil, se conservan las ofertas anteriores
                    entrada["offers"] = lista
                if img and not entrada.get("img"):
                    entrada["img"] = img

        # Fotos que siguen faltando (2 intentos por modelo, dentro del mismo tope diario)
        intentos = salida.setdefault("img_intentos", {})
        faltan = [p for p in MODELOS
                  if not salida["phones"].get(p, {}).get("img") and intentos.get(p, 0) < 2]
        for pid in faltan[:max(0, POR_DIA - gastadas)]:
            m = MODELOS[pid]
            intentos[pid] = intentos.get(pid, 0) + 1
            try:
                data = buscar(m["q"], key)
            except Exception as e:
                print(f"  foto {pid}: error {e}")
                continue
            img = mejor_img(data, m)
            print(f"  foto {pid}: {'si' if img else 'no'}")
            if img:
                salida["phones"].setdefault(pid, {})["img"] = img

    # 3) Historial diario y señal de "buen precio"
    historial = cargar(HISTORIAL, {"phones": {}})
    historial.setdefault("phones", {})
    limite = date.fromordinal(hoy.toordinal() - DIAS_HISTORIAL).isoformat()
    for pid, entrada in salida["phones"].items():
        hoy_min = minimos(entrada.get("offers", []), hoy_s)
        serie = historial["phones"].setdefault(pid, {})
        if hoy_min:
            serie[hoy_s] = hoy_min
        for f in [f for f in serie if f < limite]:
            del serie[f]
        r = resumen_precio(serie, hoy_s) if hoy_min else None
        if r:
            entrada["price_stats"] = r
        else:
            entrada.pop("price_stats", None)
    historial["phones"] = {k: v for k, v in historial["phones"].items() if v}
    historial["actualizado"] = hoy_s

    salida["phones"] = {k: v for k, v in salida["phones"].items() if any(
        c in v for c in ("offers", "img", "refurbished", "plan_offers"))}
    salida["actualizado"] = hoy_s
    guardar(ARCHIVO, salida)
    guardar(HISTORIAL, historial)


if __name__ == "__main__":
    main()
