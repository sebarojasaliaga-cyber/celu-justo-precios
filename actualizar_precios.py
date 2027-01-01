"""
Celu Justo: actualiza prices.json con precios de tiendas chilenas.

Fuente principal: la API pública de SoloTodo (publicapi.solotodo.com).
- No necesita clave y se consultan TODOS los modelos cada día.
- Solo equipos nuevos, disponibles, sin plan de operador, de las tiendas de TIENDAS_SOLOTODO.
- El precio guardado es el precio normal (el de cualquier medio de pago), no el de tarjeta.
- Si un modelo no tiene foto, se toma la de SoloTodo.
- Los modelos sin "gb" guardan el precio de la versión más barata y llevan "desde": true.
- Cada modelo lleva "stock" (true/false): si hoy hay alguna tienda que lo venda nuevo. La app oculta los que no.
- historial.json guarda el precio más bajo de cada día, para el aviso "Buen precio" / "Esperar".

Mercado Libre: solo tiendas oficiales y equipos nuevos, si existen ML_CLIENT_ID y ML_CLIENT_SECRET.

Respaldo: Google Shopping vía SerpApi, solo si existe SERPAPI_KEY (en GitHub: un "secret").
- Se usa para los modelos que SoloTodo no trajo ese día, máximo POR_DIA búsquedas,
  para no pasar de las 250 búsquedas gratis al mes.

Siempre conserva las ofertas anteriores de un modelo si ese día no salió nada útil
(cada oferta lleva su fecha). Filtra almacenamiento correcto y precios fuera de rango.
"""
import io, json, os, re, time, unicodedata, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime
try:
    from PIL import Image
except Exception:  # sin Pillow se usa la primera foto, como antes
    Image = None

POR_DIA = 5
ARCHIVO = "prices.json"
HISTORIAL = "historial.json"   # precio más bajo de cada día por modelo, últimos DIAS_HIST días
DIAS_HIST = 60

# id de la app: búsqueda, palabras obligatorias en el título, almacenamiento, precio de referencia
MODELOS = {
    "a26":   {"manual": True, "st": "galaxy a26", "q": "Samsung Galaxy A26 5G 128GB", "debe": ["a26"], "gb": "128", "ref": 179900},
    "ef60":  {"manual": True, "st": "edge 60 fusion", "q": "Motorola Edge 60 Fusion 256GB", "debe": ["edge 60 fusion"], "gb": "256", "ref": 199990},
    "rn14p": {"manual": True, "st": "redmi note 14 pro", "q": "Xiaomi Redmi Note 14 Pro 5G 256GB", "debe": ["note 14 pro"], "gb": "256", "ref": 283990, "no": ["pro+", "pro 4g"]},
    "rn17p": {"st": "redmi note 17 pro", "q": "Xiaomi Redmi Note 17 Pro 5G 256GB", "debe": ["note 17 pro"], "gb": "256", "ref": 379990, "no": ["pro+", "pro 4g", "max"]},
    "x7p":   {"st": "poco x7 pro", "q": "POCO X7 Pro 256GB", "debe": ["x7 pro"], "gb": "256", "ref": 409990},
    "s25fe": {"st": "galaxy s25 fe", "q": "Samsung Galaxy S25 FE 5G 256GB", "debe": ["s25 fe"], "gb": "256", "ref": 448800},
    "px8pm": {"manual": True, "st": "poco x8 pro max", "q": "POCO X8 Pro Max 512GB", "debe": ["x8 pro max"], "gb": "512", "ref": 519990},
    "x8p":   {"manual": True, "st": "poco x8 pro", "q": "POCO X8 Pro 256GB", "debe": ["x8 pro"], "no": ["max"], "gb": "256", "ref": 449990},
    "a57":   {"manual": True, "st": "galaxy a57", "q": "Samsung Galaxy A57 5G 256GB", "debe": ["a57"], "gb": "256", "ref": 479990},
    "s25u":  {"manual": True, "st": "galaxy s25 ultra", "q": "Samsung Galaxy S25 Ultra 256GB", "debe": ["s25", "ultra"], "gb": "256", "ref": 769990},
    "s26u":  {"manual": True, "st": "galaxy s26 ultra", "q": "Samsung Galaxy S26 Ultra 512GB", "debe": ["s26", "ultra"], "gb": "512", "ref": 1399990},
    "x17u":  {"manual": True, "st": "xiaomi 17 ultra", "q": "Xiaomi 17 Ultra 512GB", "debe": ["17 ultra"], "gb": "512", "ref": 1299990},
    # Solo para traer la foto (su precio viene de MSF Sale, no de este script)
    "p11p":  {"manual": True, "st": "pixel 11 pro", "q": "Google Pixel 11 Pro", "debe": ["pixel 11 pro"], "no": ["xl", "fold"], "solo_img": True},
    "fold8": {"manual": True, "plegable": True, "st": "fold8", "q": "Samsung Galaxy Z Fold 8", "debe": ["fold8"], "no": ["ultra"], "ref": 1899990, "desde": True},
    "zfl8":  {"manual": True, "plegable": True, "st": "flip8", "q": "Samsung Galaxy Z Flip 8", "debe": ["flip8"], "ref": 1261764, "desde": True},
    "fx10":  {"manual": True, "st": "find x10", "q": "Oppo Find X10 Pro Max", "debe": ["find x10", "max"], "solo_img": True},
    "x500":  {"manual": True, "st": "x500", "q": "Vivo X500 Pro Max", "debe": ["x500", "max"], "ref": 1549990},
    "x17":   {"manual": True, "st": "xiaomi 17", "q": "Xiaomi 17 512GB",                    "debe": ["xiaomi 17"],    "gb": "512",  "ref": 899990,
              "no": ["ultra", "17t", "17 pro", "17 max"]},
    # Modelos extra (solo foto; su precio viene de tiendas leídas a mano). Sin "st": no se consultan en SoloTodo
    "idu":   {"manual": True, "plegable": True, "st": "iphone duo", "q": "iPhone Duo 256GB", "debe": ["duo"], "gb": "256", "ref": 2499990},
    "i17pm": {"q": "iPhone 17 Pro Max", "no": ["note"], "debe": ["17 pro max"], "ref": 1359990, "desde": True},
    "i17p":  {"manual": True, "q": "iPhone 17 Pro", "debe": ["17 pro"], "no": ["note", "max"], "ref": 1142991, "desde": True},
    "i17":   {"manual": True, "q": "iPhone 17", "debe": ["iphone 17"], "no": ["pro", "air", "17e"], "ref": 881991, "desde": True},
    "iair":  {"q": "iPhone Air", "debe": ["iphone air"], "ref": 799990, "desde": True},
    "i16":   {"q": "iPhone 16", "debe": ["iphone 16"], "no": ["pro", "plus", "16e"], "ref": 664991, "desde": True},
    "i17e":  {"q": "iPhone 17e", "debe": ["17e"], "ref": 699990, "desde": True},
    "i16e":  {"q": "iPhone 16e", "debe": ["16e"], "ref": 436991, "desde": True},
    "i15":   {"q": "iPhone 15", "debe": ["iphone 15"], "no": ["pro", "plus"], "ref": 579990, "desde": True},
    "s26p":  {"manual": True, "q": "Samsung Galaxy S26+", "debe": ["s26+"], "no": ["ultra", "fe"], "ref": 859990, "desde": True},
    "s26":   {"q": "Samsung Galaxy S26", "debe": ["s26"], "no": ["ultra", "fe", "+", "plus", "edge"], "ref": 679990, "desde": True},
    "s25":   {"q": "Samsung Galaxy S25", "debe": ["s25"], "no": ["ultra", "fe", "+", "plus", "edge"], "ref": 399990, "desde": True},
    "s24fe": {"manual": True, "q": "Samsung Galaxy S24 FE", "debe": ["s24 fe"], "ref": 289990, "desde": True},
    "a36":   {"manual": True, "q": "Samsung Galaxy A36 5G", "debe": ["a36"], "ref": 269990, "desde": True},
    "a17":   {"manual": True, "q": "Samsung Galaxy A17 5G", "debe": ["a17"], "no": ["lte", "4g"], "ref": 199990, "desde": True},
    "e70":   {"manual": True, "q": "Motorola Edge 70", "debe": ["edge 70"], "no": ["fusion"], "ref": 479990, "desde": True},
    "g86p":  {"manual": True, "q": "Motorola Moto G86 Power", "debe": ["g86", "power"], "ref": 229990, "desde": True},
    "g56":   {"manual": True, "q": "Motorola Moto G56 5G", "debe": ["g56"], "ref": 189990, "desde": True},
    "e60":   {"manual": True, "q": "Motorola Edge 60", "debe": ["edge 60"], "no": ["fusion", "pro", "stylus"], "ref": 329990, "desde": True},
    "e50p":  {"q": "Motorola Edge 50 Pro", "debe": ["edge 50 pro"], "ref": 455991, "desde": True},
    "e50":   {"manual": True, "q": "Motorola Edge 50", "debe": ["edge 50"], "no": ["pro", "fusion", "neo", "ultra"], "ref": 229990, "desde": True},
    "g86":   {"q": "Motorola Moto G86 5G", "debe": ["g86"], "no": ["power"], "ref": 359990, "desde": True},
    "g35":   {"q": "Motorola Moto G35 5G", "debe": ["g35"], "ref": 124990, "desde": True},
    "g06":   {"q": "Motorola Moto G06", "debe": ["g06"], "no": ["power"], "ref": 104990, "desde": True},
    "a07":   {"q": "Samsung Galaxy A07 5G", "debe": ["a07"], "no": ["lte", "4g"], "ref": 167992, "desde": True},
    "i18pm": {"manual": True, "q": "iPhone 18 Pro Max", "no": ["note", "xiaomi"], "debe": ["18 pro max"], "ref": 1599990, "desde": True},
    "i18p":  {"manual": True, "q": "iPhone 18 Pro", "debe": ["18 pro"], "no": ["note", "max", "xiaomi"], "ref": 1439990, "desde": True},
    "hm80p": {"manual": True, "st": "mate 80 pro", "q": "Huawei Mate 80 Pro", "debe": ["mate 80 pro"], "no": ["max", "rs", "porsche"], "ref": 999990, "desde": True},
    # Agregados en la 13.59 (28 dic 2026)
    "g67":   {"st": "moto g67", "q": "Motorola Moto G67 256GB", "debe": ["g67"], "no": ["power", "g47"], "gb": "256", "ref": 249990, "desde": True},
    "g47":   {"st": "moto g47", "q": "Motorola Moto G47", "debe": ["g47"], "ref": 229990, "desde": True},
    "rz70":  {"st": "razr 70", "q": "Motorola Razr 70 512GB", "debe": ["razr 70"], "no": ["ultra", "plus", "+", "swarovski"], "gb": "512", "ref": 799990, "desde": True, "plegable": True},
    "hp20a": {"st": "honor play 20a", "q": "Honor Play 20A 128GB", "debe": ["play 20a"], "gb": "128", "ref": 169990, "desde": True},
    "vy05":  {"st": "vivo y05", "q": "vivo Y05 128GB", "debe": ["y05"], "gb": "128", "ref": 189990, "desde": True},
    "vy11d": {"st": "vivo y11d", "q": "vivo Y11d 256GB", "debe": ["y11d"], "gb": "256", "ref": 249990, "desde": True},
    "vy31":  {"st": "vivo y31", "q": "vivo Y31 5G 256GB", "debe": ["vivo y31"], "no": ["y31d", "y31 pro", "y31s"], "gb": "256", "ref": 379990, "desde": True},
    "hny74": {"st": "nova y74", "q": "Huawei Nova Y74 256GB", "debe": ["nova y74"], "gb": "256", "ref": 249990, "desde": True},
    "hp80":  {"st": "pura 80", "q": "Huawei Pura 80 256GB", "debe": ["pura 80"], "no": ["pro", "ultra", "+"], "gb": "256", "ref": 599990, "desde": True},
    "nn5gt": {"st": "neo 5 gt", "q": "ZTE nubia Neo 5 GT 256GB", "debe": ["neo 5 gt"], "gb": "256", "ref": 349990, "desde": True},
    "oa5p":  {"st": "oppo a5 pro", "q": "Oppo A5 Pro 5G 256GB", "debe": ["a5 pro"], "gb": "256", "ref": 279990, "desde": True},
    "i16p":  {"st": "iphone 16 pro", "q": "iPhone 16 Pro", "debe": ["iphone 16 pro"], "no": ["max"], "ref": 1379990, "desde": True},
    "hmx7":  {"st": "mate x7", "q": "Huawei Mate X7 512GB", "debe": ["mate x7"], "gb": "512", "ref": 1699990, "desde": True, "plegable": True},
    "h90pm": {"manual": True, "st": "pura 90s", "q": "Huawei Pura 90s Pro Max 512GB", "debe": ["pura 90s pro max"], "gb": "512", "ref": 1699990},
    "h90p":  {"manual": True, "st": "pura 90s", "q": "Huawei Pura 90s Pro 512GB", "debe": ["pura 90s pro"], "no": ["max"], "gb": "512", "ref": 1399990},
    "hp80p": {"manual": True, "st": "pura 80 pro", "q": "Huawei Pura 80 Pro", "debe": ["pura 80 pro"], "no": ["+", "plus", "ultra"], "ref": 749990, "desde": True},
    "s26fe": {"manual": True, "q": "Samsung Galaxy S26 FE", "debe": ["s26 fe"], "ref": 499990, "desde": True},
    "a37":   {"manual": True, "q": "Samsung Galaxy A37 5G", "debe": ["a37"], "ref": 279990, "desde": True},
    "x17tp": {"manual": True, "q": "Xiaomi 17T Pro", "debe": ["17t pro"], "ref": 749990, "desde": True},
    "x17t":  {"manual": True, "q": "Xiaomi 17T", "debe": ["17t"], "no": ["pro", "ultra"], "ref": 499990, "desde": True},
    "x15tp": {"manual": True, "q": "Xiaomi 15T Pro", "debe": ["15t pro"], "ref": 554990, "desde": True},
    "x15t":  {"manual": True, "q": "Xiaomi 15T", "debe": ["15t"], "no": ["pro", "ultra"], "ref": 299990, "desde": True},
    "rn15pp": {"manual": True, "q": "Xiaomi Redmi Note 15 Pro+ 5G", "debe": ["note 15 pro+"], "ref": 349990, "desde": True},
    "rn15p": {"manual": True, "q": "Xiaomi Redmi Note 15 Pro 5G", "debe": ["note 15 pro"], "no": ["+", "plus"], "ref": 329990, "desde": True},
    "rn15":  {"q": "Xiaomi Redmi Note 15 5G", "debe": ["note 15"], "no": ["pro", "4g"], "ref": 249990, "desde": True},
    "r15":   {"manual": True, "q": "Xiaomi Redmi 15 5G", "debe": ["redmi 15"], "no": ["note", "15c"], "ref": 178990, "desde": True},
    "pm8p":  {"manual": True, "q": "POCO M8 Pro 5G", "debe": ["m8 pro"], "ref": 399990, "desde": True},
    "pm8":   {"manual": True, "q": "POCO M8 5G", "debe": ["m8"], "no": ["pro", "note"], "ref": 229990, "desde": True},
    "hx6b":  {"manual": True, "q": "Honor X6b 5G", "debe": ["x6b"], "ref": 149990, "desde": True},
    "za76":  {"manual": True, "q": "ZTE Blade A76 5G", "debe": ["a76"], "ref": 96990, "desde": True},
    "nair":  {"manual": True, "q": "ZTE nubia Air", "debe": ["nubia air"], "ref": 129990, "desde": True},
    "nf2":   {"manual": True, "q": "ZTE nubia Focus 2", "debe": ["focus 2"], "ref": 159990, "desde": True},
    "nn5":   {"manual": True, "q": "ZTE nubia Neo 5", "debe": ["neo 5"], "no": ["gt"], "ref": 163990, "desde": True},
    "ih60i": {"manual": True, "q": "Infinix Hot 60i 5G", "debe": ["hot 60i"], "ref": 129990, "desde": True},
    "a27":   {"q": "Samsung Galaxy A27 5G", "debe": ["a27"], "ref": 259990, "desde": True},
    "a17l":  {"q": "Samsung Galaxy A17 4G LTE", "debe": ["a17"], "no": ["5g"], "ref": 189990, "desde": True},
    "a07l":  {"q": "Samsung Galaxy A07 4G LTE", "debe": ["a07"], "no": ["5g"], "ref": 199990, "desde": True},
    "s22u":  {"q": "Samsung Galaxy S22 Ultra", "debe": ["s22", "ultra"], "ref": 464990, "desde": True},
    "zfl7fe": {"manual": True, "q": "Samsung Galaxy Z Flip7 FE", "debe": ["flip", "fe"], "ref": 849990, "desde": True},
    "zf7":   {"manual": True, "q": "Samsung Galaxy Z Fold7", "debe": ["fold", "7"], "no": ["fold 8", "fold8"], "ref": 1979990, "desde": True},
    "hpu80": {"manual": True, "st": "pura 80 ultra", "q": "Huawei Pura 80 Ultra 512GB", "debe": ["pura 80 ultra"], "gb": "512", "ref": 1399990},
    # Honor y Motorola agregados el 16-12-2026
    "g37":   {"st": "moto g37", "q": "Motorola Moto G37", "debe": ["g37"], "no": ["power"], "ref": 299990, "desde": True},
    "h4s":   {"st": "honor 400 smart", "q": "Honor 400 Smart 5G", "debe": ["400 smart"], "ref": 199990, "desde": True},
    "h4l":   {"st": "honor 400 lite", "q": "Honor 400 Lite", "debe": ["400 lite"], "ref": 249990, "desde": True},
    "h400":  {"st": "honor 400", "q": "Honor 400 5G", "debe": ["honor 400"], "no": ["lite", "smart", "pro"], "ref": 449990, "desde": True},
    "h600":  {"st": "honor 600", "q": "Honor 600", "debe": ["honor 600"], "no": ["lite", "smart", "pro", "600e", "600 e", "elite"], "ref": 749990, "desde": True},
    "h600p": {"st": "honor 600 pro", "q": "Honor 600 Pro", "debe": ["600 pro"], "ref": 1149990, "desde": True},
    "hm7p":  {"st": "magic7 pro", "q": "Honor Magic7 Pro", "debe": ["magic", "7 pro"], "no": ["lite"], "ref": 899990, "desde": True},
    # Nothing (llegó a Chile en agosto de 2026: Paris y Mercado Libre)
    "np3":   {"st": "nothing phone (3)", "q": "Nothing Phone (3)", "debe": ["phone (3)"], "ref": 799990, "desde": True},
    "np3ap": {"st": "nothing phone (3a) pro", "q": "Nothing Phone (3a) Pro", "debe": ["phone (3a) pro"], "ref": 449990, "desde": True},
    "np3a":  {"st": "nothing phone (3a)", "q": "Nothing Phone (3a)", "debe": ["phone (3a)"], "no": ["pro", "lite"], "ref": 379990, "desde": True},
    "np3al": {"st": "nothing phone (3a) lite", "q": "Nothing Phone (3a) Lite", "debe": ["phone (3a) lite"], "ref": 279990, "desde": True},
    # Modelos agregados desde el catálogo completo de SoloTodo (16-12-2026), notas estimadas
    "a16l": {"q": "Samsung Galaxy A16 4G", "debe": ["a16"], "no": ["5g"], "ref": 149990, "desde": True},
    "a16": {"q": "Samsung Galaxy A16 5G", "debe": ["a16", "5g"], "ref": 169990, "desde": True},
    "a06": {"q": "Samsung Galaxy A06", "debe": ["a06"], "no": ["5g"], "ref": 99990, "desde": True},
    "a08": {"q": "Samsung Galaxy A08 4G", "debe": ["a08"], "ref": 129990, "desde": True},
    "a55": {"q": "Samsung Galaxy A55", "debe": ["a55"], "ref": 299990, "desde": True},
    "s24u": {"q": "Samsung Galaxy S24 Ultra", "debe": ["s24 ultra"], "ref": 849990, "desde": True},
    "s24p": {"q": "Samsung Galaxy S24+", "debe": ["s24+"], "no": ["ultra"], "ref": 549990, "desde": True},
    "zf8u": {"q": "Samsung Galaxy Z Fold8 Ultra", "debe": ["fold", "8", "ultra"], "ref": 1999990, "desde": True, "plegable": True},
    "i16pm": {"q": "iPhone 16 Pro Max", "debe": ["16 pro max"], "ref": 1199990, "desde": True},
    "pc85": {"q": "POCO C85", "debe": ["poco c85"], "ref": 119990, "desde": True},
    "pc81p": {"q": "POCO C81 Pro", "debe": ["c81 pro"], "ref": 119990, "desde": True},
    "r15c": {"q": "Xiaomi Redmi 15C 4G", "debe": ["redmi 15c"], "ref": 129990, "desde": True},
    "r14c": {"q": "Xiaomi Redmi 14C", "debe": ["redmi 14c"], "ref": 99990, "desde": True},
    "r17c": {"q": "Xiaomi Redmi 17C", "debe": ["redmi 17c"], "ref": 139990, "desde": True},
    "r17": {"q": "Xiaomi Redmi 17", "debe": ["redmi 17"], "no": ["17c", "4g", "note"], "ref": 199990, "desde": True},
    "r17l": {"q": "Xiaomi Redmi 17 4G", "debe": ["redmi 17", "4g"], "no": ["17c", "note"], "ref": 169990, "desde": True},
    "ra3x": {"q": "Xiaomi Redmi A3x", "debe": ["a3x"], "ref": 69990, "desde": True},
    "ra7p": {"q": "Xiaomi Redmi A7 Pro", "debe": ["redmi a7 pro"], "ref": 129990, "desde": True},
    "rn14": {"q": "Xiaomi Redmi Note 14", "debe": ["note 14"], "no": ["pro"], "ref": 179990, "desde": True},
    "rn14pp": {"q": "Xiaomi Redmi Note 14 Pro+ 5G", "debe": ["note 14 pro+"], "ref": 399990, "desde": True},
    "rn17": {"q": "Xiaomi Redmi Note 17 5G", "debe": ["note 17"], "no": ["pro"], "ref": 229990, "desde": True},
    "rn17pm": {"q": "Xiaomi Redmi Note 17 Pro Max 5G", "debe": ["note 17 pro max"], "ref": 449990, "desde": True},
    "pf8p": {"q": "POCO F8 Pro", "debe": ["f8 pro"], "ref": 599990, "desde": True},
    "pf8u": {"q": "POCO F8 Ultra", "debe": ["f8 ultra"], "ref": 799990, "desde": True},
    "pf9p": {"q": "POCO F9 Pro", "debe": ["f9 pro"], "ref": 749990, "desde": True},
    "pf9u": {"q": "POCO F9 Ultra", "debe": ["f9 ultra"], "ref": 999990, "desde": True},
    "x14t": {"q": "Xiaomi 14T", "debe": ["14t"], "no": ["pro"], "ref": 399990, "desde": True},
    "x15": {"q": "Xiaomi 15", "debe": ["xiaomi 15"], "no": ["15t", "ultra", "pro", "redmi", "note", "15c"], "ref": 799990, "desde": True},
    "x15u": {"q": "Xiaomi 15 Ultra", "debe": ["15 ultra"], "ref": 1099990, "desde": True},
    "gmax": {"q": "Motorola Moto G Max", "debe": ["g max"], "ref": 249990, "desde": True},
    "g17": {"q": "Motorola Moto G17", "debe": ["g17"], "no": ["power"], "ref": 119990, "desde": True},
    "msig": {"q": "Motorola Signature", "debe": ["signature"], "no": ["27"], "ref": 999990, "desde": True},
    "ms27": {"q": "Motorola Signature 27", "debe": ["signature 27"], "ref": 1799990, "desde": True},
    "x18p": {"q": "Xiaomi 18 Pro", "debe": ["18 pro"], "no": ["max", "iphone"], "ref": 1449990, "desde": True},
    "x18pm": {"q": "Xiaomi 18 Pro Max", "debe": ["18 pro max"], "no": ["iphone"], "ref": 1649990, "desde": True},
    "rzf": {"q": "Motorola Razr Fold", "debe": ["razr fold"], "ref": 1999990, "desde": True, "plegable": True},
    "rz70u": {"q": "Motorola Razr 70 Ultra", "debe": ["razr 70 ultra"], "ref": 1299990, "desde": True, "plegable": True},
    "rz50": {"q": "Motorola Razr 50", "debe": ["razr 50"], "no": ["ultra", "plus", "+"], "ref": 599990, "desde": True, "plegable": True},
    "e50f": {"q": "Motorola Edge 50 Fusion", "debe": ["edge 50 fusion"], "ref": 249990, "desde": True},
    "e15": {"q": "Motorola Moto E15", "debe": ["e15"], "ref": 79990, "desde": True},
    "e14": {"q": "Motorola Moto E14", "debe": ["e14"], "ref": 69990, "desde": True},
    "g04": {"q": "Motorola Moto G04", "debe": ["g04"], "no": ["g04s"], "ref": 69990, "desde": True},
    "hx8c": {"q": "Honor X8c", "debe": ["x8c"], "ref": 219990, "desde": True},
    "hx8b": {"q": "Honor X8b", "debe": ["x8b"], "ref": 199990, "desde": True},
    "hx7c": {"q": "Honor X7c", "debe": ["x7c"], "ref": 169990, "desde": True},
    "hx7e": {"q": "Honor X7e", "debe": ["x7e"], "no": ["plus"], "ref": 149990, "desde": True},
    "hx7ep": {"q": "Honor X7e Plus", "debe": ["x7e plus"], "ref": 169990, "desde": True},
    "hx6d": {"q": "Honor X6d 5G", "debe": ["x6d"], "ref": 149990, "desde": True},
    "hx5c": {"q": "Honor X5c", "debe": ["x5c"], "no": ["plus"], "ref": 89990, "desde": True},
    "hx5cp": {"q": "Honor X5c Plus", "debe": ["x5c plus"], "ref": 109990, "desde": True},
    "hm8l": {"q": "Honor Magic8 Lite", "debe": ["magic8 lite"], "ref": 329990, "desde": True},
    "hm7l": {"q": "Honor Magic7 Lite", "debe": ["magic7 lite"], "ref": 279990, "desde": True},
    "h600el": {"q": "Honor 600 Elite", "debe": ["600 elite"], "ref": 199990, "desde": True},
    "h600s": {"q": "Honor 600 Smart", "debe": ["600 smart"], "ref": 179990, "desde": True},
    "h600e": {"q": "Honor 600e", "debe": ["600e"], "ref": 599990, "desde": True},
    "or13f": {"q": "Oppo Reno13 F", "debe": ["reno", "13 f"], "ref": 299990, "desde": True},
    "or14f": {"q": "Oppo Reno14 F", "debe": ["reno", "14 f"], "ref": 349990, "desde": True},
    "oa5": {"q": "Oppo A5 5G", "debe": ["oppo a5"], "no": ["pro", "a5x", "a5s", "a5i"], "ref": 199990, "desde": True},
    "oa6p": {"q": "Oppo A6 Pro 5G", "debe": ["a6 pro"], "ref": 299990, "desde": True},
    "oa6x": {"q": "Oppo A6X 5G", "debe": ["a6x"], "ref": 179990, "desde": True},
    "vy04": {"q": "vivo Y04", "debe": ["y04"], "ref": 89990, "desde": True},
    "vy19s": {"q": "vivo Y19s", "debe": ["y19s"], "ref": 119990, "desde": True},
    "vv50": {"q": "vivo V50", "debe": ["v50"], "no": ["lite", "v50e"], "ref": 449990, "desde": True},
    "vv50l": {"q": "vivo V50 Lite", "debe": ["v50 lite"], "ref": 279990, "desde": True},
    "vv70": {"q": "vivo V70", "debe": ["v70"], "no": ["fe", "lite", "elite"], "ref": 549990, "desde": True},
    "vv70fe": {"q": "vivo V70 FE", "debe": ["v70 fe"], "ref": 429990, "desde": True},
    "vv80l": {"q": "vivo V80 Lite", "debe": ["v80 lite"], "ref": 329990, "desde": True},
    "hn13": {"q": "Huawei Nova 13", "debe": ["nova 13"], "no": ["pro"], "ref": 399990, "desde": True},
    "hn14p": {"q": "Huawei Nova 14 Pro", "debe": ["nova 14 pro"], "ref": 599990, "desde": True},
    "hn15m": {"q": "Huawei Nova 15 Max", "debe": ["nova 15 max"], "ref": 349990, "desde": True},
    "ts50": {"q": "Tecno Spark 50", "debe": ["spark 50"], "no": ["pro"], "ref": 149990, "desde": True},
    "tc50u": {"q": "Tecno Camon 50 Ultra", "debe": ["camon 50 ultra"], "ref": 399990, "desde": True},
    "tpc2": {"q": "Tecno Pova Curve 2", "debe": ["pova curve 2"], "ref": 299990, "desde": True},
    "ih60pp": {"q": "Infinix Hot 60 Pro+", "debe": ["hot 60 pro+"], "ref": 229990, "desde": True},
    "in50s": {"q": "Infinix Note 50S", "debe": ["note 50s"], "ref": 279990, "desde": True},
    "is10": {"q": "Infinix Smart 10", "debe": ["smart 10"], "no": ["plus", "hd"], "ref": 79990, "desde": True},
    "zv80m": {"q": "ZTE Blade V80 Max", "debe": ["v80 max"], "ref": 129990, "desde": True},
    "nn3gt": {"q": "ZTE nubia Neo 3 GT", "debe": ["neo 3 gt"], "ref": 249990, "desde": True},
    "ef70":  {"st": "edge 70 fusion", "q": "Motorola Edge 70 Fusion 256GB", "debe": ["edge 70 fusion"], "gb": "256", "ref": 399990},
    "rma7":  {"st": "redmi a7", "q": "Xiaomi Redmi A7 64GB", "debe": ["redmi a7"], "no": ["pro"], "gb": "64", "ref": 119990},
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


def rango_ok(precio, m):
    """Descarta precios muy lejos del de referencia (otro modelo, accesorio o error).
    Si la referencia es un precio «desde» anotado a mano, el margen es más amplio porque puede estar desactualizado."""
    ref = m.get("ref")
    if not ref:
        return True
    # Arriba el margen es amplio: se quieren todas las tiendas, aunque vendan más caro (v10.6).
    lo, hi = (0.5, 2.5) if m.get("desde") else (0.55, 2.0)
    return lo * ref <= precio <= hi * ref


# Publicaciones que SoloTodo da como disponibles, pero la tienda muestra "Agotado" (revisadas a mano).
# 00019594977104: iPhone 16 Pro en Lider, no está a la venta según Seboshi (28 dic 2026).
# 00693216936385: Oppo A5 Pro en Lider a $170.000 redondos (28 dic 2026), sin poder comprobar que quede.
# 00040005109155: Xiaomi 15T con reloj en Lider, agotado el 25 dic 2026.
PUBLICACIONES_MALAS = ("00040005109155", "00693255444898", "00693216936385", "00019594977104")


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
        if not almacenamiento_ok(titulo, m.get("gb")):
            continue
        if not rango_ok(precio, m):
            continue
        url = it.get("product_link") or it.get("link") or ""
        if tienda not in por_tienda or precio < por_tienda[tienda]["price"]:
            por_tienda[tienda] = {"store": tienda, "price": int(round(precio)), "url": url, "date": hoy}
    return sorted(por_tienda.values(), key=lambda o: o["price"])


def candidatas(data, m):
    """Miniaturas de Google Shopping de los resultados que corresponden al modelo."""
    urls = []
    for it in data.get("shopping_results", []):
        t = norm(it.get("title", ""))
        if all(p in t for p in m["debe"]) and not any(x in t for x in EXCLUIR + m.get("no", [])) \
                and almacenamiento_ok(it.get("title", ""), m.get("gb")):
            for u in [it.get("thumbnail")] + list(it.get("thumbnails") or [])[:2]:
                if u and u not in urls:
                    urls.append(u)
    return urls[:8]


def unidades(im):
    """Cuántos celulares hay en la foto y qué proporción ancho/alto tiene el contenido (sin el margen blanco).
    Un celular solo mide ~0,4 a 0,6 de ancho/alto; varios juntos (abanico, frente y espalda separados) dan más."""
    g = im.convert("L")
    caja = g.point(lambda v: 255 if v < 238 else 0).getbbox()
    if not caja:
        return 0, 0
    bw, bh = caja[2] - caja[0], caja[3] - caja[1]
    m = g.point(lambda v: 255 if v < 238 else 0).crop(caja)
    m.thumbnail((200, 200))
    w, h = m.size
    datos = list(m.getdata())
    col = [sum(1 for y in range(h) if datos[y * w + x]) for x in range(w)]
    umbral, hueco = max(2, h * 0.02), max(3, w * 0.05)
    tramos, ini = [], -1
    for x in range(w + 1):
        on = x < w and col[x] > umbral
        if on and ini < 0:
            ini = x
        if not on and ini >= 0:
            if tramos and ini - tramos[-1][1] < hueco:
                tramos[-1][1] = x - 1
            else:
                tramos.append([ini, x - 1])
            ini = -1
    grandes = sum(1 for a, b in tramos if b - a + 1 >= w * 0.12)
    return grandes, bw / bh


def un_solo_celular(im, plegable=False):
    n, r = unidades(im)
    return n == 1 and 0.3 <= r <= (1.9 if plegable else 0.9)


def evaluar(im, plegable=False):
    """Puntaje de 0 a 1 de qué tan parecida es a una foto limpia de tienda: un celular, fondo blanco liso."""
    w, h = im.size
    if w < 80 or h < 80 or not (0.4 <= w / h <= (2.0 if plegable else 1.35)):
        return 0
    if not un_solo_celular(im, plegable):
        return 0
    px = im.convert("RGB").load()
    borde = [px[x, 0] for x in range(0, w, 3)] + [px[x, h - 1] for x in range(0, w, 3)] \
        + [px[0, y] for y in range(0, h, 3)] + [px[w - 1, y] for y in range(0, h, 3)]
    blanco = sum(1 for p in borde if min(p) >= 236) / len(borde)
    if blanco < 0.9:
        return 0
    g = im.convert("L").resize((40, 40))
    ocupado = sum(1 for v in g.getdata() if v < 235) / 1600
    if not (0.12 <= ocupado <= 0.78):
        return 0
    return blanco - abs(ocupado - 0.4) * 0.3


def limpiar(im):
    """Recorta el margen blanco y deja la foto a un tamaño parejo, sobre blanco."""
    im = im.convert("RGB")
    caja = Image.eval(im.convert("L"), lambda v: 255 if v < 240 else 0).getbbox()
    if caja:
        mx, my = int((caja[2] - caja[0]) * 0.06) + 2, int((caja[3] - caja[1]) * 0.06) + 2
        caja = (max(0, caja[0] - mx), max(0, caja[1] - my), min(im.width, caja[2] + mx), min(im.height, caja[3] + my))
        im = im.crop(caja)
    im.thumbnail((420, 420))
    return im


def mejor_img(data, m, pid=None):
    """Elige la mejor foto entre los resultados. Con Pillow la descarga, la revisa y la guarda en img/<id>.png
    (así la app la sirve desde el mismo sitio y puede quitarle el fondo). Devuelve la ruta o None."""
    if pid and os.path.exists(f"img/{pid}.png"):  # nunca se pisa una foto que ya existe
        return f"img/{pid}.png"
    cands = candidatas(data, m)
    if not cands:
        return None
    if Image is None or not pid:
        return cands[0]
    mejor, mp = None, 0
    for u in cands:
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                im = Image.open(io.BytesIO(r.read()))
                im.load()
        except Exception:
            continue
        p = evaluar(im)
        if p > mp:
            mejor, mp = im, p
    if mejor is None:
        print(f"    {pid}: ninguna foto limpia entre {len(cands)}")
        return None
    os.makedirs("img", exist_ok=True)
    sin_fondo(limpiar(mejor)).save(f"img/{pid}.png", optimize=True)
    return f"img/{pid}.png"


def foto_local(url, pid):
    """Baja la foto de SoloTodo, la revisa (un solo celular, fondo blanco) y la guarda en img/<id>.png. None si no sirve."""
    if os.path.exists(f"img/{pid}.png"):  # nunca se pisa una foto que ya existe
        return f"img/{pid}.png"
    if Image is None:
        return None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
            im = Image.open(io.BytesIO(r.read()))
            im.load()
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            fondo = Image.new("RGBA", im.size, (255, 255, 255, 255))
            fondo.alpha_composite(im)
            im = fondo.convert("RGB")
    except Exception:
        return None
    if evaluar(im) <= 0:
        n, r = unidades(im)
        print(f"    {pid}: foto de SoloTodo descartada ({n} celulares, proporción {r:.2f}, {im.size[0]}x{im.size[1]})")
        return None
    os.makedirs("img", exist_ok=True)
    sin_fondo(limpiar(im)).save(f"img/{pid}.png")
    bordes_suaves(f"img/{pid}.png")
    webp_de(f"img/{pid}.png")
    return f"img/{pid}.png"


def bordes_suaves(png):
    """Borde del celular con transparencia gradual y sin el halo blanco del fondo,
    para que en modo oscuro no se vea dentado. Necesita numpy y scipy; si no están, no hace nada."""
    try:
        import numpy as np
        from scipy import ndimage as ndi
        from PIL import ImageFilter
    except Exception:
        return
    try:
        im = Image.open(png).convert("RGBA")
        a = np.asarray(im).astype(np.float32)
        rgb, al = a[..., :3], a[..., 3]
        obj = al > 8
        if obj.sum() < 100:
            return
        core = ndi.binary_erosion(obj, iterations=3)
        band = obj & ~core
        w = ndi.gaussian_filter(core.astype(np.float32), 4.0)
        F = np.stack([ndi.gaussian_filter(rgb[..., c] * core, 4.0) for c in range(3)], -1) / np.maximum(w, 1e-4)[..., None]
        F = np.where(w[..., None] > 1e-3, F, rgb)
        den = np.maximum(255.0 - F, 1.0)
        est = np.clip((255.0 - rgb) / den, 0, 1)
        peso = (den > 25).astype(np.float32)
        alfa_b = np.where(peso.sum(-1) > 0, (est * peso).sum(-1) / np.maximum(peso.sum(-1), 1), 1.0)
        nueva = np.where(band, alfa_b, obj.astype(np.float32))
        aa = np.maximum(nueva, 1e-3)[..., None]
        lim = np.clip((rgb - (1 - aa) * 255.0) / aa, 0, 255)
        rgb2 = np.where(band[..., None] & (nueva[..., None] > 0.02), lim, rgb)
        alfa = Image.fromarray((np.clip(nueva, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
        Image.fromarray(np.dstack([rgb2.astype(np.uint8), np.asarray(alfa)]), "RGBA").save(png)
    except Exception as e:
        print(f"    no se pudieron suavizar los bordes de {png} ({e})")


def webp_de(png):
    """Copia liviana en WebP (la web y la app usan esta; la PNG queda de respaldo)."""
    if Image is None:
        return
    destino = png[:-4] + ".webp"
    try:
        with Image.open(png) as im:
            im.load()
            if max(im.size) > 800:
                r = 800 / max(im.size)
                im = im.resize((round(im.size[0] * r), round(im.size[1] * r)), Image.LANCZOS)
            im.save(destino, "WEBP", quality=82, method=6)
    except Exception as e:
        print(f"    no se pudo crear {destino} ({e})")


def sin_fondo(im):
    """Quita el fondo blanco que toca los bordes (queda transparente) y recorta al celular.
    Así la foto se ve bien sobre fondo gris o en modo oscuro."""
    from PIL import ImageChops, ImageDraw
    rgb = im.convert("RGB")
    w, h = rgb.size
    r, g, b = rgb.split()
    minimo = ImageChops.darker(ImageChops.darker(r, g), b)
    marca = minimo.point(lambda v: 255 if v >= 236 else 0)
    for x, y in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]:
        if marca.getpixel((x, y)) == 255:
            ImageDraw.floodfill(marca, (x, y), 128)
    alfa = marca.point(lambda v: 0 if v == 128 else 255)
    out = rgb.convert("RGBA")
    out.putalpha(alfa)
    caja = alfa.getbbox()
    if caja:
        m = int(0.03 * (caja[3] - caja[1]))
        out = out.crop((max(0, caja[0] - m), max(0, caja[1] - m), min(w, caja[2] + m), min(h, caja[3] + m)))
    return out


# Fotos elegidas a mano (frente y espalda, de frente): el script no las revisa ni las cambia
FOTOS_A_MANO = {"g06", "s25u", "iair", "pm8p", "rn15", "a07", "g35", "s22p", "rma7", "ef70", "a17l", "zfl8", "a07l",
               "pf9u", "pf9p", "pf8u", "pf8p", "x15u", "x14t", "rn17", "rn14pp", "rn14", "ra7p", "r17", "r17l", "r15c", "r14c", "i17e", "i16pm", "a55", "a16", "a08", "a06",
               "hx6d", "hx5cp", "hx5c", "hm8l", "hm7l", "hm7p", "h600e", "h600p", "h600", "h4s", "h4l", "h400", "rzf", "rz70u", "rz50", "e50f", "g04", "e14", "gmax",
               "oa5", "or14f", "or13f", "np3al", "np3a", "np3ap", "np3", "hx8c", "hx8b", "hx7e", "hx7c",
               "hn15m", "hn14p", "hn13", "vv80l", "vv70fe", "vv70", "vv50l", "vv50", "vy19s", "vy04", "oa6x", "oa6p",
               "x8p", "nn3gt", "zv80m", "is10", "in50s", "ih60pp", "tpc2", "tc50u", "ts50",
               "px8pm",
               "h600s", "rn17p", "s24u",
               "x18p", "x18pm", "ms27", "msig", "g17", "e15",
               "g67", "g47", "rz70", "hp20a", "vy05", "vy11d", "vy31", "hny74", "hp80", "nn5gt", "oa5p", "i16p", "hmx7"}


# MSF Sale (importadora). Desde diciembre de 2026 su sitio y su publicación en Falabella rechazan la revisión
# automática (error 403), así que ya no se consultan: lo que se vea a mano va en OFERTAS_MANO.
MSF = {}
# Ofertas vistas a mano en la tienda. Se muestran 2 días después de "date" y luego desaparecen solas.
DIAS_MANO = 2
OFERTAS_MANO = {
    "x500": [{"store": "Falabella (vendido por MSF Sale)", "price": 1459990, "card": 1399990, "cardName": "CMR Falabella",
              "url": "https://www.falabella.com/falabella-cl/product/160230072/vivo-x500-pro-max-512gb-version-global/160230073",
              "date": "2026-12-26"}],
}


def ofertas_mano(pid, hoy):
    return [dict(o) for o in OFERTAS_MANO.get(pid, []) if 0 <= (hoy - date.fromisoformat(o["date"])).days <= DIAS_MANO]


MSF_TIENDA = "MSF Sale (importado)"
# Importados que además venden tiendas chilenas (más caros): se muestran todas las ofertas juntas
MSF_Y_TIENDAS = set()


def html_de(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "es-CL,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "ignore")


def a_pesos(v):
    """'1599990.00' -> 1599990 ; '$1.599.990' -> 1599990"""
    t = str(v).strip()
    if re.fullmatch(r"\d+(\.\d{1,2})?", t):
        return int(float(t))
    d = re.sub(r"[^\d]", "", t.split(",")[0])
    return int(d) if d else None


def precio_msf(html):
    """(precio, disponible) desde la ficha de MSF Sale (WooCommerce). Prueba, en orden: datos estructurados,
    la etiqueta meta de precio y el bloque de precio visible (si hay oferta, el precio rebajado)."""
    precio, disp = None, None
    for bloque in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(bloque.strip())
        except Exception:
            continue
        nodos = data.get("@graph", [data]) if isinstance(data, dict) else data
        for n in nodos if isinstance(nodos, list) else [nodos]:
            if not isinstance(n, dict) or "Product" not in str(n.get("@type")):
                continue
            ofs = n.get("offers")
            for o in (ofs if isinstance(ofs, list) else [ofs]):
                if not isinstance(o, dict):
                    continue
                v = o.get("price") or o.get("lowPrice")
                ps = o.get("priceSpecification")
                if not v and isinstance(ps, list) and ps and isinstance(ps[0], dict):
                    v = ps[0].get("price")
                if v and not precio:
                    precio = a_pesos(v)
                av = str(o.get("availability") or "")
                if av:
                    disp = "InStock" in av or "PreOrder" in av
    if not precio:
        m = re.search(r'product:price:amount["\'][^>]*content=["\']([\d.,]+)', html, re.I) or \
            re.search(r'content=["\']([\d.,]+)["\'][^>]*product:price:amount', html, re.I)
        if m:
            precio = a_pesos(m.group(1))
    if not precio:
        m = re.search(r'<p[^>]*class=["\'][^"\']*\bprice\b[^"\']*["\'][^>]*>(.*?)</p>', html, re.S | re.I)
        if m:
            montos = re.findall(r'woocommerce-Price-amount[^>]*>.*?([\d.]{5,})', m.group(1), re.S)
            if montos:
                precio = a_pesos(montos[-1])  # con oferta, el último es el precio rebajado
    if disp is None:
        disp = not re.search(r'class=["\'][^"\']*\boutofstock\b|>\s*(Agotado|Sin existencias)\s*<', html, re.I)
    if precio and not (50_000 <= precio <= 5_000_000):
        precio = None
    return precio, disp


def fotos_msf(url):
    """Direcciones de las fotos de la ficha de MSF Sale (la principal y la galería), de mayor a menor prioridad."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "es-CL,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=40) as r:
        html = r.read().decode("utf-8", "ignore")
    urls = []
    pats = [r'property=["\']og:image["\'][^>]*content=["\']([^"\']+)', r'content=["\']([^"\']+)["\'][^>]*property=["\']og:image',
            r'data-large_image=["\']([^"\']+)', r'data-src=["\']([^"\']+\.(?:jpg|jpeg|png|webp))', r'src=["\']([^"\']+/wp-content/uploads/[^"\']+\.(?:jpg|jpeg|png|webp))']
    for pat in pats:
        for u in re.findall(pat, html, re.I):
            for v in (re.sub(r"-\d+x\d+(\.\w+)$", r"\1", u), u):  # primero la de tamaño completo, luego la que trae la ficha
                if v.startswith("http") and v not in urls:
                    urls.append(v)
    return urls[:12]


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
    8015: "ABC",
    # Tiendas oficiales de las marcas (agregadas el 14 de diciembre de 2026)
    223: "Samsung", 225: "Samsung (Mercado Libre)", 6365: "Apple", 8411: "Xiaomi",
    281: "Huawei", 3362: "Motorola",
    23: "MacOnline",  # iPhone; agregada el 1 de enero de 2027 (13.78)
}
# Vendedores externos dentro de Falabella, Paris y Ripley: solo cuentan si quien vende es la propia marca del celular
# (ej.: MOTOROLA vendiendo un Motorola en Falabella). Los demás vendedores siguen fuera. (13.76)
VITRINAS = {8147: "Falabella", 8148: "Paris", 8510: "Ripley"}
MARCAS_VITRINA = {"SAMSUNG": ("samsung", "galaxy"), "XIAOMI": ("xiaomi", "redmi", "poco"), "MOTOROLA": ("motorola", "moto"),
                  "HONOR": ("honor",), "HUAWEI": ("huawei",), "OPPO": ("oppo",), "VIVO": ("vivo",), "APPLE": ("iphone", "apple")}


def tienda_de(e, modelo):
    """Nombre de la tienda de una oferta de SoloTodo, o None si no se usa."""
    sid = e.get("store_id")
    if sid not in VITRINAS:
        return TIENDAS_SOLOTODO.get(sid)
    vende = re.sub(r"\s+(CHILE|OFICIAL|STORE)$", "", (e.get("seller") or "").strip().upper())
    return VITRINAS[sid] if (modelo or "").lower().split(" ")[0] in MARCAS_VITRINA.get(vende, ()) else None


# Nombre del precio "oferta" de cada tienda en SoloTodo: casi siempre es pagando con la tarjeta de la tienda.
TARJETA = {"Falabella": "CMR Falabella", "Lider": "Tarjeta Lider BCI", "Tottus": "CMR Falabella", "Sodimac": "CMR Falabella",
           "Paris": "Tarjeta Cencosud", "Ripley": "Tarjeta Ripley", "Hites": "Tarjeta Hites", "La Polar": "Tarjeta La Polar",
           "ABC": "Tarjeta ABC"}
# En las operadoras el precio "oferta" suele ser con portabilidad o plan, no pagando por transferencia: no se usa.
SIN_OFERTA = {"Entel", "Movistar", "Claro", "WOM"}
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


def texto_st(m):
    """Texto que se busca en SoloTodo: el campo "st" o, si no existe, la búsqueda "q" sin 5G/4G/LTE."""
    return m.get("st") or re.sub(r"\b(5g|4g|lte)\b", " ", norm(m["q"])).strip()


def productos_solotodo(m):
    """Productos de SoloTodo (cada color es uno distinto) que calzan con el modelo."""
    data = st_get(f"/categories/{CATEGORIA_CELULARES}/browse/", {"search": texto_st(m), "page_size": 50})
    vistos = {}
    for bucket in data.get("results", []):
        for entrada in bucket.get("product_entries", []):
            prod = entrada.get("product") or {}
            if prod.get("id") and nombre_ok(prod.get("name", ""), m):
                vistos[prod["id"]] = prod
    return list(vistos.values())


DESCONOCIDAS = {}  # store_id -> modelos nuevos y disponibles que vende una tienda que no está en TIENDAS_SOLOTODO


def tiendas_desconocidas():
    """Muestra en el registro las tiendas fuera de la lista que venden algún modelo, con su nombre en SoloTodo."""
    if not DESCONOCIDAS:
        return
    print("Tiendas que no están en la lista (revisar si agregarlas a TIENDAS_SOLOTODO):")
    for sid, d in sorted(DESCONOCIDAS.items(), key=lambda x: -len(x[1]["modelos"])):
        try:
            nombre = st_get(f"/stores/{sid}/", {}).get("name", "?")
        except Exception:
            nombre = "?"
        print(f"  TIENDA {sid} = {nombre}: {len(d['modelos'])} modelos, ej. {', '.join(sorted(d['modelos'])[:4])} | {d['ejemplo'][:90]}")


def color_de(nombre):
    """Color desde el nombre de SoloTodo, p. ej. «Samsung Galaxy S26 (256 GB / 12 GB / Navy)» -> «Navy»."""
    m = re.search(r"\(([^()]*)\)\s*$", nombre or "")
    if not m:
        return None
    partes = [x.strip() for x in m.group(1).split("/")]
    partes = [x for x in partes if x and not re.search(r"\d\s*(gb|tb)\b|^\d", x, re.I) and not re.search(r"\b(5g|4g|lte|dual sim|esim)\b", x, re.I)]
    return partes[-1] if partes else None


COLORES_TXT = ["azul marino", "verde menta", "negro", "blanco", "azul", "verde", "rosado", "rosa", "morado", "violeta",
               "lavanda", "gris", "plata", "plateado", "dorado", "celeste", "grafito", "titanio", "crema", "beige",
               "naranjo", "naranja", "rojo", "amarillo", "menta", "black", "white", "blue", "green", "pink", "purple",
               "violet", "lavender", "gray", "grey", "silver", "gold", "graphite", "titanium", "cream", "orange", "red",
               "yellow", "mint", "navy"]


def color_en_texto(txt):
    """Color dentro del nombre que pone la tienda («Celular Galaxy S26 256GB Azul» -> «Azul»), si no viene en SoloTodo."""
    t = " " + re.sub(r"[^a-záéíóúñ ]", " ", (txt or "").lower()) + " "
    for c in COLORES_TXT:
        if f" {c} " in t:
            return c.capitalize()
    return None


def ofertas_solotodo(m, hoy):
    """Devuelve (ofertas, foto, ids, colores) del modelo según SoloTodo. Una oferta por tienda, la más barata.
    colores: los colores que hoy están a la venta nuevos en alguna tienda de la lista."""
    productos = productos_solotodo(m)
    foto = list(dict.fromkeys(p["picture_url"] for p in productos if p.get("picture_url")))[:6]  # una por color
    por_tienda = {}
    colores = {}
    for prod in productos:
        data = st_get("/products/available_entities/", {"ids": prod["id"]})
        for res in data.get("results", []):
            if (res.get("product") or {}).get("id") != prod["id"]:
                continue
            for e in res.get("entities", []):
                tienda = tienda_de(e, m.get("q"))
                reg = e.get("active_registry") or {}
                if not tienda:  # tienda fuera de la lista: se anota para revisarla (ver tiendas_desconocidas)
                    if e.get("condition") == NUEVO and reg.get("is_available") and not e.get("cell_plan_name") \
                            and not reg.get("cell_monthly_payment"):
                        d = DESCONOCIDAS.setdefault(e.get("store_id"), {"modelos": set(), "ejemplo": ""})
                        d["modelos"].add(m.get("q", ""))
                        d["ejemplo"] = d["ejemplo"] or (e.get("external_url") or "")
                    continue
                if e.get("condition") != NUEVO or e.get("is_visible") is False:
                    continue
                if any(x in (e.get("external_url") or "") for x in PUBLICACIONES_MALAS):
                    continue
                if e.get("cell_plan_name") or reg.get("cell_monthly_payment") or not reg.get("is_available"):
                    continue
                try:
                    precio = int(round(float(reg["normal_price"])))
                except (KeyError, TypeError, ValueError):
                    continue
                if not rango_ok(precio, m):
                    continue
                c = color_de(prod.get("name")) or color_en_texto(e.get("name"))
                if c:
                    colores.setdefault(c.lower(), c)
                if tienda not in por_tienda or precio < por_tienda[tienda]["price"]:
                    o = {"store": tienda, "price": precio, "url": e.get("external_url") or "", "date": hoy}
                    gb = re.search(r"\((\d+) ?(GB|TB)\b", prod.get("name") or "")
                    if gb:  # almacenamiento: la ficha avisa si una tienda solo tiene una versión más grande
                        o["gb"] = int(gb[1]) * (1024 if gb[2] == "TB" else 1)
                        if o["gb"] > 4096:  # a veces la fuente anota "512 TB": son GB
                            o["gb"] //= 1024
                    # Precio con la tarjeta de la tienda (o pagando por transferencia), si es más bajo que el normal
                    try:
                        oferta = int(round(float(reg.get("offer_price") or 0)))
                    except (TypeError, ValueError):
                        oferta = 0
                    if tienda not in SIN_OFERTA and oferta and precio * 0.5 <= oferta <= precio * 0.99:
                        o["card"] = oferta
                        o["cardName"] = TARJETA.get(tienda, "transferencia")
                    por_tienda[tienda] = o
    ids = sorted(p["id"] for p in productos)
    return sorted(por_tienda.values(), key=lambda o: o["price"]), foto, ids, sorted(colores.values())



# ---------------------------------------------------------------- Mercado Libre (solo tiendas oficiales)
# Se activa solo si existen ML_CLIENT_ID y ML_CLIENT_SECRET (secrets de GitHub). Si no, se omite sin error.
# Solo equipos nuevos vendidos por tiendas oficiales (Motorola, Samsung, Xiaomi, etc.), nunca vendedores comunes.
# El precio guardado es el precio publicado; los cupones no se cuentan (son aparte, como los precios con tarjeta).
ML_API = "https://api.mercadolibre.com"
ML_TIENDA = "Mercado Libre"
ML_PAUSA = 0.4
ML_ESTADO = {"token": None, "ruta": "search", "errores": 0}


def ml_token():
    cid = os.environ.get("ML_CLIENT_ID", "").strip()
    sec = os.environ.get("ML_CLIENT_SECRET", "").strip()
    if not cid or not sec:
        return None
    datos = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": cid,
                                    "client_secret": sec}).encode()
    req = urllib.request.Request(f"{ML_API}/oauth/token", data=datos, method="POST",
                                 headers={"Accept": "application/json",
                                          "Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r).get("access_token")
    except Exception as e:
        print(f"Mercado Libre: no se pudo obtener el permiso ({e})")
        return None


def ml_get(ruta, params=None):
    url = f"{ML_API}{ruta}" + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {ML_ESTADO['token']}",
                                               "Accept": "application/json",
                                               "User-Agent": "CeluJusto-precios/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    finally:
        time.sleep(ML_PAUSA)


def ml_texto(m):
    return re.sub(r"\b(5g|4g|lte)\b", " ", m.get("q", ""), flags=re.I).strip()


def ml_oferta_valida(titulo, precio, oficial, condicion, m):
    """Tienda oficial, nuevo, el modelo correcto (palabras y capacidad) y precio razonable."""
    if not oficial or (condicion and condicion != "new"):
        return False
    if not precio or not nombre_ok(titulo or "", m):
        return False
    return rango_ok(precio, m)


def ml_por_busqueda(m, hoy):
    data = ml_get("/sites/MLC/search", {"q": ml_texto(m), "condition": "new",
                                        "official_store": "all", "limit": 50})
    mejor = None
    for it in data.get("results", []):
        try:
            precio = int(round(float(it.get("price") or 0)))
        except (TypeError, ValueError):
            continue
        if not ml_oferta_valida(it.get("title"), precio, it.get("official_store_id"), it.get("condition"), m):
            continue
        if mejor is None or precio < mejor["price"]:
            mejor = {"store": ML_TIENDA, "price": precio, "url": it.get("permalink") or "", "date": hoy}
    return mejor


def ml_por_catalogo(m, hoy):
    """Respaldo si la búsqueda general está cerrada: productos del catálogo y sus publicaciones."""
    data = ml_get("/products/search", {"status": "active", "site_id": "MLC", "q": ml_texto(m)})
    mejor = None
    for prod in (data.get("results") or [])[:6]:
        if not nombre_ok(prod.get("name", ""), m):
            continue
        try:
            items = ml_get(f"/products/{prod['id']}/items")
            ML_ESTADO["negados"] = 0
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):  # Mercado Libre no deja ver los precios: a la tercera seguida se deja de insistir
                ML_ESTADO["negados"] = ML_ESTADO.get("negados", 0) + 1
                if ML_ESTADO["negados"] >= 3:
                    print("  Mercado Libre: no entrega precios con este permiso, se omite por esta pasada")
                    ML_ESTADO["token"] = None
                    return mejor
            continue
        except Exception:
            continue
        for it in items.get("results", []):
            try:
                precio = int(round(float(it.get("price") or 0)))
            except (TypeError, ValueError):
                continue
            if not ml_oferta_valida(prod.get("name"), precio, it.get("official_store_id"), it.get("condition"), m):
                continue
            if mejor is None or precio < mejor["price"]:
                mejor = {"store": ML_TIENDA, "price": precio,
                         "url": f"https://www.mercadolibre.cl/p/{prod['id']}", "date": hoy}
    return mejor


def ofertas_ml(m, hoy):
    """Lista con la oferta más barata de una tienda oficial en Mercado Libre (o vacía)."""
    if not ML_ESTADO["token"] or m.get("solo_img") or ML_ESTADO["errores"] >= 8:
        return []
    for _ in range(2):
        try:
            o = ml_por_busqueda(m, hoy) if ML_ESTADO["ruta"] == "search" else ml_por_catalogo(m, hoy)
            return [o] if o else []
        except urllib.error.HTTPError as e:
            if e.code in (401, 403) and ML_ESTADO["ruta"] == "search":
                print(f"  Mercado Libre: la búsqueda general respondió {e.code}, se usa el catálogo")
                ML_ESTADO["ruta"] = "catalogo"
                continue
            ML_ESTADO["errores"] += 1
            print(f"  Mercado Libre: error {e.code}")
            return []
        except Exception as e:
            ML_ESTADO["errores"] += 1
            print(f"  Mercado Libre: error {e}")
            return []
    return []

# ---------------------------------------------------------------- historial
HIST_TIENDAS = "historial_tiendas.json"
HIST_TARJETA = "historial_tarjeta.json"  # precio con tarjeta más bajo de cada día: [tarjeta, precio, tienda]


def guardar_historial(salida, hoy):
    """Anota el precio más bajo de hoy de cada modelo (solo ofertas con fecha de hoy) y borra lo de más de DIAS_HIST días.
    La app lo usa para decir "Buen precio" o "Esperar" comparando con los últimos 30 días."""
    try:
        with open(HISTORIAL, encoding="utf-8") as f:
            hist = json.load(f)
    except Exception:
        hist = {}
    try:
        with open(HIST_TIENDAS, encoding="utf-8") as f:
            tiendas = json.load(f)
    except Exception:
        tiendas = {}
    try:
        with open(HIST_TARJETA, encoding="utf-8") as f:
            tarj = json.load(f)
    except Exception:
        tarj = {}
    h = hoy.isoformat()
    for pid, ent in salida["phones"].items():
        de_hoy = [o for o in ent.get("offers") or [] if o.get("date") == h and o.get("price")]
        de_hoy = [o for o in de_hoy if "MSF" not in o["store"]] or de_hoy  # el importado no ensucia el historial
        if de_hoy:
            mejor = min(de_hoy, key=lambda o: o["price"])
            hist.setdefault(pid, {})[h] = mejor["price"]
            tiendas.setdefault(pid, {})[h] = [mejor["store"], mejor["price"]]
            # Con tarjeta: solo si queda bajo el precio normal más barato del día
            ct = [o for o in de_hoy if o.get("card") and o.get("cardName") and o["store"] not in SIN_OFERTA
                  and o["price"] * 0.5 <= o["card"] < mejor["price"]]
            if ct:
                t = min(ct, key=lambda o: o["card"])
                tarj.setdefault(pid, {})[h] = [t["cardName"], t["card"], t["store"]]
            else:
                tarj.get(pid, {}).pop(h, None)
    corte = date.fromordinal(hoy.toordinal() - DIAS_HIST).isoformat()
    hist = {pid: {d: p for d, p in dias.items() if d >= corte} for pid, dias in hist.items()}
    hist = {pid: dias for pid, dias in hist.items() if dias}
    with open(HISTORIAL, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=0, sort_keys=True)
    # Tienda del mejor precio de cada día: la ficha muestra dónde estuvo más barato
    tiendas = {pid: {d: x for d, x in dias.items() if d >= corte} for pid, dias in tiendas.items()}
    with open(HIST_TIENDAS, "w", encoding="utf-8") as f:
        json.dump({pid: dias for pid, dias in tiendas.items() if dias}, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    tarj = {pid: {d: x for d, x in dias.items() if d >= corte} for pid, dias in tarj.items()}
    with open(HIST_TARJETA, "w", encoding="utf-8") as f:
        json.dump({pid: dias for pid, dias in tarj.items() if dias}, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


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

    # Revisa las fotos ya guardadas: si alguna muestra varios celulares, se borra y se vuelve a buscar
    intentos = salida.setdefault("img_intentos2", {})
    for pid, ent in salida["phones"].items():
        ruta = str(ent.get("img") or "")
        if ruta.startswith("https://media.solotodo.com"):  # sin revisar: se vuelve a evaluar más abajo
            ent.pop("img", None)
            continue
        # Regla fija: una foto que ya está guardada en img/ NUNCA se revisa, borra ni reemplaza.
        # El script solo busca fotos para los modelos que no tienen ninguna.
        if ruta.startswith("img/") and os.path.exists(ruta.split("?")[0]):
            continue
        if False:
            try:
                with Image.open(ruta) as im0:
                    im0.load()
                    bien = un_solo_celular(im0, MODELOS.get(pid, {}).get("plegable", False))
            except Exception:
                bien = False
            if not bien:
                print(f"  {pid}: la foto guardada muestra varios celulares, se descarta")
                os.remove(ruta)
                ent.pop("img", None)
                intentos[pid] = 0

    # Toda foto PNG de img/ debe tener su copia WebP (más liviana)
    if os.path.isdir("img"):
        for f in sorted(os.listdir("img")):
            if f.endswith(".png") and not os.path.exists("img/" + f[:-4] + ".webp"):
                webp_de("img/" + f)

    # 1) SoloTodo: todos los modelos, todos los días.
    #    "stock" dice si hoy hay al menos una tienda con el equipo nuevo y disponible; la app oculta los que no.
    #    Si SoloTodo falla para un modelo, se deja el "stock" anterior (no se oculta por un error de red).
    sin_precio = []
    bien = mal = 0
    en_tiendas = {}  # ofertas de tiendas chilenas de los modelos que también vende MSF Sale
    ML_ESTADO["token"] = ml_token()
    print("Mercado Libre (tiendas oficiales): " + ("activado" if ML_ESTADO["token"] else "sin ML_CLIENT_ID/ML_CLIENT_SECRET, se omite"))
    print("SoloTodo:")
    for pid, m in MODELOS.items():
        if pid in MSF and pid not in MSF_Y_TIENDAS:  # importados: su precio y stock vienen de MSF Sale (paso 1b)
            continue
        entrada = salida["phones"].setdefault(pid, {})
        try:
            lista, foto, ids, colores = ofertas_solotodo(m, hoy.isoformat())
            if colores:
                entrada["colores"] = colores
            if ids:  # la app usa estos números para pedir el precio en vivo al abrir la ficha
                entrada["st_ids"] = ids
            entrada["stock"] = bool(lista)
            entrada["revisado"] = hoy.isoformat()
            bien += 1
        except Exception as e:
            mal += 1
            print(f"  {pid}: error {e}")
            lista, foto = [], []
        ml = ofertas_ml(m, hoy.isoformat())
        if ml:  # tienda oficial en Mercado Libre: se suma como una tienda más
            lista = sorted([o for o in lista if o["store"] != ML_TIENDA] + ml, key=lambda o: o["price"])
            entrada["stock"] = True
            entrada["revisado"] = hoy.isoformat()
        mano = ofertas_mano(pid, hoy)
        if mano and not m.get("solo_img"):  # vistas a mano en la tienda: se suman como una más
            lista = sorted(lista + mano, key=lambda o: o["price"])
            entrada["stock"] = True
            entrada["revisado"] = hoy.isoformat()
        if pid in MSF_Y_TIENDAS:  # se junta con el precio de MSF Sale en el paso 1b
            en_tiendas[pid] = lista
        if m.get("solo_img"):
            lista = []  # de estos solo se usa la foto y el stock; el precio sigue siendo el de la app
        elif lista:
            entrada["offers"] = lista
            if m.get("desde"):  # sin capacidad fija: es el precio de la versión más barata
                entrada["desde"] = True
            else:
                entrada.pop("desde", None)
        else:
            sin_precio.append(pid)
        if foto and not m.get("sin_foto") and not str(entrada.get("img") or "").startswith("img/"):
            for u in foto:
                loc = foto_local(u, pid)
                if loc:
                    entrada["img"] = loc
                    break
        print(f"  {pid}: {len(lista)} tiendas -> " + ", ".join(f"{o['store']} {o['price']}" for o in lista))

    # 1b) MSF Sale: precio, stock y fotos de los importados (no están en SoloTodo)
    print("MSF Sale (precios y fotos):")
    for pid, url in MSF.items():
        entrada = salida["phones"].setdefault(pid, {})
        try:
            precio, disp = precio_msf(html_de(url))
        except Exception as e:
            print(f"  {pid}: no se pudo leer el precio ({e})")
            precio, disp = None, None
        tiendas = en_tiendas.get(pid, [])
        msf = [{"store": MSF_TIENDA, "price": precio, "url": url, "date": hoy.isoformat()}] if precio and (disp is not False or not tiendas) else []
        if msf or tiendas:
            entrada["offers"] = sorted(msf + tiendas, key=lambda o: o["price"])
            entrada.pop("desde", None)
        if tiendas:  # se vende en tiendas chilenas: hay stock aunque MSF esté agotado
            entrada["stock"] = True
            entrada["revisado"] = hoy.isoformat()
        elif disp is not None and (precio or disp is False):
            entrada["stock"] = bool(disp)
            entrada["revisado"] = hoy.isoformat()
        print(f"  {pid}: precio {precio} · {'disponible' if disp else 'agotado' if disp is False else 'sin dato'}")
        if str(entrada.get("img") or "").startswith("img/"):
            continue
        try:
            cands = fotos_msf(url)
        except Exception as e:
            print(f"  {pid}: no se pudo abrir la ficha ({e})")
            continue
        for u in cands:
            loc = foto_local(u, pid)
            if loc:
                entrada["img"] = loc
                break
        print(f"  {pid}: {len(cands)} fotos en la ficha -> {'guardada' if str(entrada.get('img') or '').startswith('img/') else 'ninguna sirvió'}")

    # 2) SerpApi (opcional): solo para lo que SoloTodo no trajo, con tope diario
    #    Ahora el script corre cada hora: SerpApi se usa solo en la primera pasada del día,
    #    para no gastar más de las 250 búsquedas gratis al mes.
    if not key:
        print("Sin SERPAPI_KEY: se omite el respaldo de Google Shopping.")
    elif salida.get("serpapi_dia") == hoy.isoformat():
        print("SerpApi: ya se usó hoy, se omite.")
    else:
        salida["serpapi_dia"] = hoy.isoformat()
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
                try:
                    lista = ofertas_de(data, m, hoy.isoformat())
                    ya = str(salida["phones"].get(pid, {}).get("img") or "")
                    img = None if (ya.startswith("img/") and os.path.exists(ya.split("?")[0])) else mejor_img(data, m, pid)
                except Exception as e:
                    print(f"  {pid}: error al leer SerpApi ({e})")
                    continue
                print(f"  {pid}: {len(lista)} tiendas, foto {'si' if img else 'no'} -> " + ", ".join(f"{o['store']} {o['price']}" for o in lista))
                entrada = salida["phones"].setdefault(pid, {})
                if lista:  # si no salió nada útil, se conservan las ofertas anteriores
                    entrada["offers"] = lista
                if img:
                    entrada["img"] = img

        # Fotos que faltan o que no se guardaron limpias en img/ (2 intentos por modelo, dentro del mismo tope diario)
        def sin_buena(p):
            im = str(salida["phones"].get(p, {}).get("img") or "")
            return not (im.startswith("img/") and os.path.exists(im.split("?")[0]))
        faltan = [p for p in MODELOS if sin_buena(p) and intentos.get(p, 0) < 2 and not MODELOS[p].get("sin_foto")]
        faltan.sort(key=lambda p: bool(salida["phones"].get(p, {}).get("img")))  # primero los que no tienen ninguna
        for pid in faltan[:max(0, POR_DIA - gastadas)]:
            m = MODELOS[pid]
            intentos[pid] = intentos.get(pid, 0) + 1
            try:
                data = buscar(m["q"], key)
            except Exception as e:
                print(f"  foto {pid}: error {e}")
                continue
            img = mejor_img(data, m, pid)
            print(f"  foto {pid}: {'si' if img else 'no'}")
            if img:
                salida["phones"].setdefault(pid, {})["img"] = img

    tiendas_desconocidas()
    salida["phones"] = {k: v for k, v in salida["phones"].items() if v}
    salida["actualizado"] = hoy.isoformat()
    if bien > mal:  # la hora que muestra la app: solo cambia si la mayoría de los modelos se pudo revisar
        salida["hora"] = datetime.now().isoformat(timespec="minutes")
    print(f"SoloTodo: {bien} modelos revisados, {mal} con error")
    guardar_historial(salida, hoy)
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
