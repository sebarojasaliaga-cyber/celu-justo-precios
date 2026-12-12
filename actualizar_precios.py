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
        if not (0.55 * m["ref"] <= precio <= 1.45 * m["ref"]):
            continue
        url = it.get("product_link") or it.get("link") or ""
        if tienda not in por_tienda or precio < por_tienda[tienda]["price"]:
            por_tienda[tienda] = {"store": tienda, "price": int(round(precio)), "url": url, "date": hoy}
    return sorted(por_tienda.values(), key=lambda o: o["price"])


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


def ofertas_solotodo(m, hoy):
    """Devuelve (ofertas, foto) del modelo según SoloTodo. Una oferta por tienda, la más barata."""
    productos = productos_solotodo(m)
    foto = next((p.get("picture_url") for p in productos if p.get("picture_url")), None)
    if m.get("solo_img"):
        return [], foto
    por_tienda = {}
    for prod in productos:
        data = st_get("/products/available_entities/", {"ids": prod["id"]})
        for res in data.get("results", []):
            if (res.get("product") or {}).get("id") != prod["id"]:
                continue
            for e in res.get("entities", []):
                tienda = TIENDAS_SOLOTODO.get(e.get("store_id"))
                reg = e.get("active_registry") or {}
                if not tienda or e.get("condition") != NUEVO or e.get("is_visible") is False:
                    continue
                if e.get("cell_plan_name") or reg.get("cell_monthly_payment") or not reg.get("is_available"):
                    continue
                try:
                    precio = int(round(float(reg["normal_price"])))
                except (KeyError, TypeError, ValueError):
                    continue
                if m.get("ref") and not (0.55 * m["ref"] <= precio <= 1.45 * m["ref"]):
                    continue
                if tienda not in por_tienda or precio < por_tienda[tienda]["price"]:
                    por_tienda[tienda] = {"store": tienda, "price": precio,
                                          "url": e.get("external_url") or "", "date": hoy}
    return sorted(por_tienda.values(), key=lambda o: o["price"]), foto


# ---------------------------------------------------------------- principal
def main():
    key = os.environ.get("SERPAPI_KEY", "").strip()
    hoy = date.today()
    try:
        with open(ARCHIVO, encoding="utf-8") as f:
            salida = json.load(f)
    except Exception:
        salida = {"phones": {}}
    salida.setdefault("phones", {})

    # 1) SoloTodo: todos los modelos, todos los días
    sin_precio = []
    print("SoloTodo:")
    for pid, m in MODELOS.items():
        entrada = salida["phones"].setdefault(pid, {})
        try:
            lista, foto = ofertas_solotodo(m, hoy.isoformat())
        except Exception as e:
            print(f"  {pid}: error {e}")
            lista, foto = [], None
        if lista:
            entrada["offers"] = lista
        elif not m.get("solo_img"):
            sin_precio.append(pid)
        if foto and not entrada.get("img"):
            entrada["img"] = foto
        print(f"  {pid}: {len(lista)} tiendas -> " + ", ".join(f"{o['store']} {o['price']}" for o in lista))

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
                lista = ofertas_de(data, m, hoy.isoformat())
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

    salida["phones"] = {k: v for k, v in salida["phones"].items() if v}
    salida["actualizado"] = hoy.isoformat()
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
