# celu-justo-precios

Precios diarios de celulares en tiendas chilenas para la app Celu Justo.

## Cómo funciona

- `actualizar_precios.py` corre todos los días con GitHub Actions (`.github/workflows/actualizar.yml`) y guarda el resultado en `prices.json` y `historial.json`.
- **Fuente principal: [SoloTodo](https://www.solotodo.cl)**, con su API pública. No necesita clave y consulta todos los modelos cada día.
  - Tiendas: Falabella, Paris, Ripley, Lider, Hites, ABC, La Polar, Tottus, Sodimac, Entel, Movistar, Claro, WOM, Mercado Libre, PC Factory y SP Digital.
- **Respaldo opcional: Google Shopping con SerpApi.** Solo se usa si existe el secret `SERPAPI_KEY`, para los modelos que SoloTodo no trajo, con un máximo de 5 búsquedas al día.
- Si un día no sale nada útil para un modelo, se conservan sus ofertas anteriores (cada oferta trae su fecha).

## Qué trae `prices.json` para cada modelo

Los campos de siempre no cambian (`offers` con `store`, `price`, `url`, `date`, e `img`). Los nuevos son opcionales, así que una versión antigua de la app los ignora sin problemas.

| Campo | Qué es |
|---|---|
| `name` | Nombre del modelo, para mostrarlo aunque la app no lo conozca. |
| `offers[].card_price`, `offers[].card_name` | Precio pagando con la tarjeta propia de esa tienda y el nombre de la tarjeta (CMR, Tarjeta Ripley, Tarjeta Cencosud, etc.), si es más bajo que el normal. Solo en multitiendas y supermercados: en operadores el precio especial suele ser con portabilidad, y en tiendas de computación es por transferencia, así que ahí no se guarda. |
| `refurbished` | Mismo formato que `offers`, pero equipos reacondicionados. Solo los que cuestan menos que el nuevo más barato. |
| `plan_offers` | El equipo vendido con plan de operador: `store`, `plan`, `price` (lo que se paga por el equipo), `monthly` (pago mensual que informa la tienda, o `null` si no lo informa), `url`, `date`. |
| `sold_in_chile` | `true` si alguna tienda chilena establecida (no Mercado Libre) lo vende nuevo. Es una pista, no una garantía: los sitios de Falabella, Paris y Ripley también tienen vendedores externos. Si es `false`, conviene avisar que puede ser importado y que hay que revisar bandas, alertas SAE y garantía. |
| `price_stats` | Resumen del historial: `today`, `min_30`, `min_90`, `min_all`, `change_7d` (%), `days`, `since` y `signal`. |

`signal` vale:

- `buen_precio`: el precio de hoy está a 3 % o menos del mínimo de los últimos 90 días.
- `alto`: 5 % o más sobre lo habitual del último mes (típico de las alzas antes de CyberDay o Black Friday).
- `normal`: ninguno de los dos.
- `sin_datos`: menos de 14 días de historial.

`historial.json` guarda, por modelo y por día, `[precio normal más bajo, precio con tarjeta más bajo]`, hasta 400 días. `rellenar_historial.py` lo armó con los precios antiguos del historial de git.

**Cuotas sin interés:** la API de SoloTodo no trae cuántas cuotas ofrece cada tienda, así que no están en los datos.

## Agregar un modelo

En `MODELOS`, dentro de `actualizar_precios.py`:

- `st`: texto que se busca en SoloTodo.
- `debe`: palabras que el nombre tiene que traer.
- `no`: palabras que lo descartan.
- `gb`: almacenamiento.
- `ref` (opcional): precio de referencia; se descartan precios bajo 55 % o sobre 145 % de este valor. Sin `ref`, se descartan los precios muy lejos de la mediana del día.
- `q`: búsqueda para Google Shopping, y nombre que se guarda en `name`.

## Crédito

Los precios vienen de SoloTodo. Antes de publicar la app en la Play Store conviene pedirles permiso y mostrar un link a su sitio.
