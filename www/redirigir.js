// www.celujusto.cl (y http://www) lleva siempre a la misma página en https://celujusto.cl
export default {
  fetch(pedido) {
    const u = new URL(pedido.url);
    return new Response(null, {
      status: 301,
      headers: { Location: 'https://celujusto.cl' + u.pathname + u.search, 'Cache-Control': 'public, max-age=3600' },
    });
  },
};
