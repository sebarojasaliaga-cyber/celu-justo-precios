# celu-justo-precios

Precios diarios de celulares nuevos en tiendas chilenas para la app Celu Justo.

## Cómo funciona

- `actualizar_precios.py` corre todos los días con GitHub Actions (`.github/workflows/actualizar.yml`) y guarda el resultado en `prices.json`.
- **Fuente principal: [SoloTodo](https://www.solotodo.cl)**, con su API pública. No necesita clave y consulta todos los modelos cada día.
  - Tiendas: Falabella, Paris, Ripley, Lider, Hites, ABC, La Polar, Tottus, Sodimac, Entel, Movistar, Claro, WOM, Mercado Libre, PC Factory y SP Digital.
  - Solo equipos nuevos y disponibles, sin plan de operador ni vendedores de marketplace.
  - El precio es el precio normal, no el precio con tarjeta de la tienda.
- **Respaldo opcional: Google Shopping con SerpApi.** Solo se usa si existe el secret `SERPAPI_KEY`, para los modelos que SoloTodo no trajo, con un máximo de 5 búsquedas al día.
- Si un día no sale nada útil para un modelo, se conservan sus ofertas anteriores (cada oferta trae su fecha).
- Cada modelo lleva `stock` (true/false): si ese día alguna tienda lo vende nuevo. La app oculta los que están en false.
- `historial.json` guarda el precio más bajo de cada día (últimos 60 días). La app lo usa para el aviso "Buen precio" / "Esperar".
- `privacidad.html` es la política de privacidad de la app (se ve en GitHub Pages).

## Agregar un modelo

En `MODELOS`, dentro de `actualizar_precios.py`:

- `st`: texto que se busca en SoloTodo.
- `debe`: palabras que el nombre tiene que traer.
- `no`: palabras que lo descartan.
- `gb`: almacenamiento.
- `ref`: precio de referencia; se descartan precios bajo 55 % o sobre 145 % de este valor.
- `q`: búsqueda para Google Shopping.

## Crédito

Los precios vienen de SoloTodo. Antes de publicar la app en la Play Store conviene pedirles permiso y mostrar un link a su sitio.
