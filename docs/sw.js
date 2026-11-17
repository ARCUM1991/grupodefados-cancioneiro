/*
 * Service worker do Manual do Ensaiador: o que já foi aberto continua a abrir
 * sem rede (as salas de ensaio nem sempre a têm).
 *
 *  - páginas, CSS, JavaScript e índice de pesquisa: primeiro a rede (para
 *    estarem sempre actuais), e a cópia guardada se a rede falhar ou demorar;
 *  - imagens e letras: primeiro a cópia guardada;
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

const redePrimeiro = async (pedido) => {
  const controlo = new AbortController();
  const relogio = setTimeout(() => controlo.abort(), ESPERA_MS);
  try {
    const resposta = await fetch(pedido, { signal: controlo.signal });
    clearTimeout(relogio);
    return await guardar(pedido, resposta);
  } catch (erro) {
    clearTimeout(relogio);
    const guardada = await caches.match(pedido, { ignoreSearch: true });
    if (guardada) return guardada;
    if (pedido.mode === "navigate") {
      const inicio = await caches.match(self.registration.scope);
      if (inicio) return inicio;
      return new Response(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">' +
          "<title>Sem rede</title><body style=\"font:16px system-ui;padding:2rem\">" +
          "<h1>Sem rede</h1><p>Esta página ainda não foi guardada neste telemóvel. Volta a tentar quando tiveres rede.</p>",
        { headers: { "Content-Type": "text/html; charset=utf-8" } }
      );
    }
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
  const estatico = /\.(?:png|jpe?g|webp|svg|gif|ico|woff2?)$/i.test(url.pathname);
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
