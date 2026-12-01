/*
 * Service worker do Manual do Ensaiador: o que já foi aberto continua a abrir
 * sem rede (as salas de ensaio nem sempre a têm).
 *
 *  - páginas, CSS, JavaScript e índice de pesquisa: primeiro a rede (para
 *    estarem sempre actuais), e a cópia guardada se a rede falhar ou demorar;
 *    sem rede e sem cópia, uma página "Sem rede" que leva à página inicial;
 *  - imagens, letras e o alphaTab com os sons da partitura interactiva
 *    (_assets/vendor/alphatab-<versão>/, com a versão no nome da pasta):
 *    primeiro a cópia guardada;
 *  - o que vem de fora (áudios e partituras no Azure, Spotify, YouTube) não é
 *    guardado: é grande e precisa de rede.
 *
 * As páginas das músicas são guardadas em segundo plano depois da primeira
 * visita (mensagem "aquecer" enviada pelo biblioteca.js), para a cifra de
 * qualquer música abrir sem rede.
 */
const VERSAO = "tum-v1";
const ESPERA_MS = 4000;

self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches
      .keys()
      .then((nomes) => Promise.all(nomes.filter((n) => n !== VERSAO).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

const guardar = async (pedido, resposta) => {
  if (resposta && resposta.ok && resposta.type === "basic") {
    const cache = await caches.open(VERSAO);
    await cache.put(pedido, resposta.clone());
  }
  return resposta;
};

// Página para quando não há rede nem cópia guardada. Não se usa a página
// inicial guardada no lugar da pedida: os caminhos relativos dela partem-se
// noutro endereço e a página aparecia sem estilos.
const semRede = () =>
  new Response(
    '<!doctype html><html lang="pt"><meta charset="utf-8">' +
      '<meta name="viewport" content="width=device-width,initial-scale=1">' +
      "<title>Sem rede - Manual do Ensaiador</title>" +
      "<style>body{font:17px/1.5 system-ui,sans-serif;margin:0;padding:2rem 1.25rem;" +
      "background:#fff;color:#1d1d1f}main{max-width:32rem;margin:auto}" +
      "a{display:inline-block;margin-top:1rem;padding:.75rem 1.1rem;border-radius:2rem;" +
      "background:#a50d26;color:#fff;text-decoration:none}" +
      "@media (prefers-color-scheme:dark){body{background:#17181c;color:#e8e8ea}}</style>" +
      "<main><h1>Sem rede</h1>" +
      "<p>Esta página ainda não foi guardada neste telemóvel. Volta a tentar quando tiveres rede.</p>" +
      "<p>As cifras das músicas que já abriste, as tuas favoritas e as recentes abrem sem rede " +
      "a partir da página inicial. As guias e as partituras precisam de rede.</p>" +
      `<a href="${self.registration.scope}">Ir para a página inicial</a></main>`,
    { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }
  );

const redePrimeiro = async (pedido) => {
  const guardada = await caches.match(pedido, { ignoreSearch: true });
  // Só se desiste de uma rede lenta quando há uma cópia para mostrar; sem
  // cópia, espera-se pela rede, que é melhor do que dizer "sem rede".
  const controlo = new AbortController();
  const relogio = guardada ? setTimeout(() => controlo.abort(), ESPERA_MS) : null;
  try {
    const resposta = await fetch(pedido, { signal: controlo.signal });
    clearTimeout(relogio);
    return await guardar(pedido, resposta);
  } catch (erro) {
    clearTimeout(relogio);
    if (guardada) return guardada;
    if (pedido.mode === "navigate") return semRede();
    throw erro;
  }
};

const cachePrimeiro = async (pedido) => {
  const guardada = await caches.match(pedido);
  return guardada || guardar(pedido, await fetch(pedido));
};

self.addEventListener("fetch", (e) => {
  const pedido = e.request;
  if (pedido.method !== "GET") return;
  const url = new URL(pedido.url);
  if (url.origin !== self.location.origin) return; // Azure, Spotify, YouTube: sem cache
  if (pedido.headers.has("range")) return; // áudio e vídeo aos bocados: directo à rede
  const estatico =
    /\.(?:png|jpe?g|webp|svg|gif|ico|woff2?)$/i.test(url.pathname) || url.pathname.includes("/_assets/vendor/alphatab-");
  e.respondWith(estatico ? cachePrimeiro(pedido) : redePrimeiro(pedido));
});

// Guardar em segundo plano as páginas pedidas (as das músicas), poucas de cada vez.
self.addEventListener("message", (e) => {
  const dados = e.data || {};
  if (dados.tipo !== "aquecer" || !Array.isArray(dados.urls)) return;
  e.waitUntil(
    (async () => {
      const cache = await caches.open(VERSAO);
      const fila = dados.urls.filter((u) => new URL(u, self.location.href).origin === self.location.origin);
      const trabalhar = async () => {
        for (let u = fila.shift(); u; u = fila.shift()) {
          try {
            if (await cache.match(u)) continue;
            const r = await fetch(u);
            if (r.ok) await cache.put(u, r);
          } catch (erro) {
            return; // sem rede: fica para a próxima visita
          }
        }
      };
      await Promise.all([trabalhar(), trabalhar(), trabalhar()]);
    })()
  );
});
