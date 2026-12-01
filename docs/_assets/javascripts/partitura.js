/*
 * Página da partitura interactiva (musicas/<música>/partitura/, gerada por
 * hooks/partituras_interactivas.py): a partitura a tocar no browser, com o
 * alphaTab (_assets/vendor/alphatab-<versão>/).
 *
 * A partitura ocupa a página. À volta dela:
 *  - a barra de transporte, presa em baixo: início, tocar, compasso e tempo,
 *    velocidade (− / +), repetir, metrónomo e contagem de entrada;
 *  - um painel com três separadores (ao lado; no telemóvel, uma gaveta):
 *     · Pistas: o misturador. O olho junta a pista à vista, o nome mostra só
 *       essa, S ouve-a sozinha, M tira-a, e cada uma tem o seu volume. Por
 *       cima, três maneiras de ouvir: tudo, só o que vejo, sem o que vejo.
 *     · Estudar: velocidade, trecho a repetir (por números de compasso ou
 *       arrastando na partitura), metrónomo, contagem de entrada.
 *     · Vista: cordas em partitura, tablatura ou as duas; página ou linha
 *       contínua; tamanho; imprimir; descarregar.
 *  - "Partilhar": uma ligação que abre a página tal como está (pistas, mistura,
 *    volumes, velocidade, trecho): ?ver=bandolim&ouvir=sem&vel=80&compassos=12-16
 *
 * O que é de cada aparelho (tamanho, disposição, separador aberto) fica guardado
 * no próprio aparelho e não vai na ligação.
 */
(() => {
  if (window.__partituraIniciada) return;
  window.__partituraIniciada = true;

  const VERSAO = "1.8.4";
  const BASE = document.currentScript
    ? new URL(`../vendor/alphatab-${VERSAO}/`, document.currentScript.src).href
    : null;
  const MODOS = [
    ["partitura", "Partitura"],
    ["tab", "Tablatura"],
    ["ambas", "As duas"],
  ];
  const OUVIR = [
    ["tudo", "Tudo"],
    ["so", "Só o que vejo"],
    ["sem", "Sem o que vejo"],
  ];
  const DISPOSICOES = [
    ["pagina", "Página"],
    ["linha", "Linha contínua"],
  ];
  const SEPARADORES = [
    ["pistas", "Pistas"],
    ["estudar", "Estudar"],
    ["vista", "Vista"],
  ];
  const VEL_MIN = 30;
  const VEL_MAX = 150;
  // "O instrumento que tocas" (biblioteca.js) -> palavra a procurar no nome da pista
  const PALAVRA = { vozes: "voz", guitarras: "guitarra", "contra-baixo": "baixo", pandeiretas: "pandeireta" };
  // Ícones do Material Design (os mesmos do tema), 24 × 24.
  const ICONES = {
    tocar: "M8 5.14v14l11-7z",
    pausa: "M14 19h4V5h-4M6 19h4V5H6z",
    inicio: "M6 18V6h2v12zm3.5-6L18 6v12z",
    repetir: "M17 17H7v-3l-4 4 4 4v-3h12v-6h-2M7 7h10v3l4-4-4-4v3H5v6h2z",
    metronomo:
      "m12 1.75-3.43.92-4.51 16.86c-.03.15-.06.31-.06.47 0 1.11.89 2 2 2h12c1.11 0 2-.89 2-2 0-.16-.03-.32-.06-.47l-1.36-5.11L17 16l.2 1h-3.79l2.84-2.84-1.41-1.41L10.59 17H6.8l3.49-13h3.42l1.46 5.43 1.63-1.64-1.37-5.12zM11.25 5v9.75l1.5-1.5V5zm8.54 2.8-2.83 2.83-.71-.71-1.41 1.42 2.82 2.82 1.42-1.41-.71-.71 2.83-2.83z",
    contagem:
      "M4 17V9H2V7h4v10zm18-2a2 2 0 0 1-2 2h-4v-2h4v-2h-2v-2h2V9h-4V7h4a2 2 0 0 1 2 2v1.5a1.5 1.5 0 0 1-1.5 1.5 1.5 1.5 0 0 1 1.5 1.5zm-8 0v2H8v-4a2 2 0 0 1 2-2h2V9H8V7h4a2 2 0 0 1 2 2v2a2 2 0 0 1-2 2h-2v2z",
    olho: "M12 9a3 3 0 0 0-3 3 3 3 0 0 0 3 3 3 3 0 0 0 3-3 3 3 0 0 0-3-3m0 8a5 5 0 0 1-5-5 5 5 0 0 1 5-5 5 5 0 0 1 5 5 5 5 0 0 1-5 5m0-12.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5s9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5",
    olhoFechado:
      "M11.83 9 15 12.16V12a3 3 0 0 0-3-3zm-4.3.8 1.55 1.55c-.05.21-.08.42-.08.65a3 3 0 0 0 3 3c.22 0 .44-.03.65-.08l1.55 1.55c-.67.33-1.41.53-2.2.53a5 5 0 0 1-5-5c0-.79.2-1.53.53-2.2M2 4.27l2.28 2.28.45.45C3.08 8.3 1.78 10 1 12c1.73 4.39 6 7.5 11 7.5 1.55 0 3.03-.3 4.38-.84l.43.42L19.73 22 21 20.73 3.27 3M12 7a5 5 0 0 1 5 5c0 .64-.13 1.26-.36 1.82l2.93 2.93c1.5-1.25 2.7-2.89 3.43-4.75-1.73-4.39-6-7.5-11-7.5-1.4 0-2.74.25-4 .7l2.17 2.15C10.74 7.13 11.35 7 12 7",
    partilhar:
      "M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81a3 3 0 0 0 3-3 3 3 0 0 0-3-3 3 3 0 0 0-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9a3 3 0 0 0-3 3 3 3 0 0 0 3 3c.79 0 1.5-.31 2.04-.81l7.12 4.15c-.05.21-.08.43-.08.66 0 1.61 1.31 2.91 2.92 2.91s2.92-1.3 2.92-2.91A2.92 2.92 0 0 0 18 16.08",
    opcoes:
      "M8 13c-1.86 0-3.41 1.28-3.86 3H2v2h2.14c.45 1.72 2 3 3.86 3s3.41-1.28 3.86-3H22v-2H11.86c-.45-1.72-2-3-3.86-3m0 6c-1.1 0-2-.9-2-2s.9-2 2-2 2 .9 2 2-.9 2-2 2M19.86 6c-.45-1.72-2-3-3.86-3s-3.41 1.28-3.86 3H2v2h10.14c.45 1.72 2 3 3.86 3s3.41-1.28 3.86-3H22V6zM16 9c-1.1 0-2-.9-2-2s.9-2 2-2 2 .9 2 2-.9 2-2 2",
    imprimir:
      "M18 3H6v4h12m1 5a1 1 0 0 1-1-1 1 1 0 0 1 1-1 1 1 0 0 1 1 1 1 1 0 0 1-1 1m-3 7H8v-5h8m3-6H5a3 3 0 0 0-3 3v6h4v4h12v-4h4v-6a3 3 0 0 0-3-3",
    descarregar: "M5 20h14v-2H5m14-9h-4V3H9v6H5l7 7z",
    mais: "M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6z",
    menos: "M19 13H5v-2h14z",
    fechar: "M19 6.41 17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z",
    foco: "M5 5h5v2H7v3H5zm9 0h5v5h-2V7h-3zm3 9h2v5h-5v-2h3zm-7 3v2H5v-5h2v3z",
    focoSair: "M14 14h5v2h-3v3h-2zm-9 0h5v5H8v-3H5zm3-9h2v5H5V8h3zm11 3v2h-5V5h2v3z",
  };

  // ------------------------------------------------------------------ utilitários
  const semAcentos = (t) =>
    t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
  const slug = (t) => semAcentos(t).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "pista";
  const entre = (v, min, max) => Math.min(max, Math.max(min, v));
  const ler = (chave) => {
    try {
      return localStorage.getItem(chave) || "";
    } catch (e) {
      return "";
    }
  };
  const gravar = (chave, valor) => {
    try {
      localStorage.setItem(chave, valor);
    } catch (e) {
      /* sem armazenamento */
    }
  };
  const lerPrefs = () => {
    try {
      return JSON.parse(ler("tum-partitura") || "{}") || {};
    } catch (e) {
      return {};
    }
  };
  const tempo = (ms) => {
    const s = Math.max(0, Math.floor(ms / 1000));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  };
  const el = (tag, attrs = {}, ...filhos) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "texto") e.textContent = v;
      else if (v !== false && v != null) e.setAttribute(k, v === true ? "" : v);
    }
    filhos.forEach((f) => f && e.append(f));
    return e;
  };
  const premido = (b, sim) => b.setAttribute("aria-pressed", sim ? "true" : "false");
  const icone = (nome) => {
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("class", "pi__svg");
    const caminho = document.createElementNS(NS, "path");
    caminho.setAttribute("d", ICONES[nome]);
    svg.append(caminho);
    return svg;
  };
  const mudarIcone = (b, nome) => b.querySelector("path").setAttribute("d", ICONES[nome]);
  /*
   * Um botão. Com `icone` e `texto`, mostra os dois; só com `icone`, o nome vai
   * no aria-label e no title. `so_icone_estreito`: no telemóvel esconde o texto.
   */
  const botao = (classe, { icone: ic, texto, rotulo, ...attrs } = {}) => {
    const b = el("button", { type: "button", class: `pb ${classe}`, title: rotulo || null, ...attrs });
    if (ic) b.append(icone(ic));
    if (texto) b.append(el("span", { class: "pb__texto", texto }));
    if (!texto || rotulo) b.setAttribute("aria-label", rotulo || texto);
    return b;
  };
  /* Grupo de botões em que só um está escolhido (segmentos). */
  const segmentos = (classe, rotulo, opcoes, aoEscolher) => {
    const g = el("div", { class: `pseg ${classe}`, role: "group", "aria-label": rotulo });
    opcoes.forEach(([valor, nome]) => {
      const b = botao("pseg__opcao", { texto: nome, "data-valor": valor, "aria-pressed": "false" });
      b.addEventListener("click", () => aoEscolher(valor));
      g.append(b);
    });
    return g;
  };
  const marcarSegmento = (g, valor) => g.querySelectorAll("button").forEach((b) => premido(b, b.dataset.valor === valor));
  const campo = (titulo, ...filhos) =>
    el("div", { class: "pi__campo" }, el("span", { class: "pi__campo-titulo", texto: titulo }), ...filhos);

  // Carrega o alphaTab uma vez por visita (a navegação instantânea não recarrega scripts).
  let carregamento = null;
  const alphaTabPronto = () => {
    if (window.alphaTab) return Promise.resolve(window.alphaTab);
    if (!carregamento) {
      carregamento = new Promise((ok, falha) => {
        const s = el("script", { src: `${BASE}alphaTab.min.js` });
        s.onload = () => ok(window.alphaTab);
        s.onerror = () => {
          carregamento = null;
          falha(new Error("não foi possível carregar o leitor de partituras"));
        };
        document.head.append(s);
      });
    }
    return carregamento;
  };

  // Os pitches das notas, por ordem: duas pistas com a mesma sequência são a
  // mesma música (a pauta e a tablatura do mesmo bandolim, que o MuseScore
  // exporta como dois instrumentos).
  const assinatura = (track) => {
    const notas = [];
    for (const staff of track.staves)
      for (const bar of staff.bars)
        for (const voice of bar.voices)
          for (const beat of voice.beats) for (const n of beat.notes) notas.push(n.realValue);
    return notas.join(",");
  };
  const temTab = (track) => track.staves.some((s) => s.isStringed && !s.isPercussion);

  /*
   * Pistas a mostrar: cada instrumento uma vez. Uma pista só de tablatura igual
   * a uma pauta fica "gémea" dessa pauta: não aparece na lista, não soa (soaria
   * a dobrar) e é a ela que se troca no modo tablatura.
   */
  function agrupar(score) {
    const tracks = score.tracks;
    const assin = tracks.map(assinatura);
    const gemea = new Map(); // índice da pauta -> track de tablatura
    const usadas = new Set();
    tracks.forEach((t, i) => {
      if (!temTab(t) || !assin[i]) return;
      const j = tracks.findIndex((u, k) => k !== i && !gemea.has(k) && !temTab(u) && assin[k] === assin[i]);
      if (j >= 0) {
        gemea.set(j, t);
        usadas.add(i);
      }
    });
    const vistos = {};
    return tracks
      .map((t, i) => ({ track: t, tab: gemea.get(i) || (temTab(t) ? t : null), i }))
      .filter((p) => !usadas.has(p.i))
      .map((p) => {
        let s = slug(p.track.name);
        vistos[s] = (vistos[s] || 0) + 1;
        if (vistos[s] > 1) s = `${s}-${vistos[s]}`;
        return { ...p, slug: s, nome: p.track.name.trim() || `Pista ${p.i + 1}` };
      });
  }

  const lista = (texto) => (texto || "").split(",").map((s) => s.trim()).filter(Boolean);

  async function montar(raiz) {
    const params = new URLSearchParams(location.search);
    const url = raiz.dataset.ficheiro;
    const pagina = raiz.closest(".partitura-pagina");
    const prefs = lerPrefs();
    const numero = instancias.length;
    raiz.replaceChildren();
    raiz.classList.add("pi");

    // ------------------------------------------------------------------ estado
    const umDe = (valor, opcoes, omissao) => (opcoes.some(([v]) => v === valor) ? valor : omissao);
    const trechoPedido = /^(\d+)-(\d+)$/.exec(params.get("compassos") || "");
    const st = {
      ver: new Set(), // slugs das pistas à vista
      modo: umDe(params.get("modo") || prefs.modo, MODOS, "partitura"),
      ouvir: umDe(params.get("ouvir"), OUVIR, params.has("solo") || params.has("mudo") ? "manual" : "tudo"),
      solo: new Set(lista(params.get("solo"))),
      mudo: new Set(lista(params.get("mudo"))),
      volume: new Map(lista(params.get("vol")).map((v) => v.split(":")).map(([s, n]) => [s, entre(Number(n) || 0, 0, 100)])),
      vel: entre(Math.round(Number(params.get("vel")) || 100), VEL_MIN, VEL_MAX),
      trecho: trechoPedido ? { de: Number(trechoPedido[1]), ate: Number(trechoPedido[2]) } : null,
      repetir: Boolean(trechoPedido) || params.get("repetir") === "1",
      metronomo: params.get("metro") === "1",
      contagem: params.get("contagem") === "1",
      disposicao: umDe(prefs.disposicao, DISPOSICOES, "pagina"),
      zoom: entre(Number(prefs.zoom) || (window.innerWidth < 600 ? 80 : 100), 50, 160),
      separador: umDe(prefs.separador, SEPARADORES, "pistas"),
      foco: false,
    };
    const guardarPrefs = () =>
      gravar(
        "tum-partitura",
        JSON.stringify({
          modo: st.modo,
          disposicao: st.disposicao,
          zoom: st.zoom,
          separador: st.separador,
        })
      );
    let pistas = [];
    let api = null;
    let AT = null;
    let bpm = 0; // andamento escrito na partitura
    let aAcompanhar = false; // a página já anda atrás do cursor?
    let compassos = 0;
    const comApi = (f) => (...args) => api && f(...args);

    // --------------------------------------------------------------- esqueleto
    const estado = el("p", { class: "pi__estado", role: "status", texto: "A carregar o leitor…" });
    const idPainel = `pi-painel-${numero}`;

    // Separador "Pistas"
    const ouvirGrupo = segmentos("pi__ouvir", "Ouvir", OUVIR, (v) => {
      st.ouvir = v;
      aplicarSom();
    });
    const misturaNota = el("p", { class: "pi__nota", hidden: true, texto: "Mistura feita à mão (S e M)." });
    const listaPistas = el("ul", { class: "pi__lista", "aria-label": "Pistas" });
    const verTodas = botao("pi__ver-todas", { texto: "Ver todas as pistas" });
    const secPistas = el(
      "section",
      { class: "pi__seccao", "data-sep": "pistas" },
      campo("Ouvir", ouvirGrupo, misturaNota),
      el("p", { class: "pi__nota", texto: "O olho junta a pista à vista; o nome mostra só essa. S: só esta. M: sem esta." }),
      listaPistas,
      verTodas
    );

    // Separador "Estudar"
    const velCursor = el("input", { type: "range", class: "pi__vel-cursor", min: VEL_MIN, max: VEL_MAX, step: 5, "aria-label": "Velocidade" });
    const velTexto = el("output", { class: "pi__vel-texto" });
    const velAtalhos = el("div", { class: "pi__atalhos-vel" });
    [50, 75, 100].forEach((v) => {
      const b = botao("pb--pequeno", { texto: `${v}%`, "data-vel": v, "aria-pressed": "false" });
      b.addEventListener("click", () => mudarVelocidade(v));
      velAtalhos.append(b);
    });
    const trechoDe = el("input", { type: "number", class: "pi__compasso-campo", min: 1, inputmode: "numeric", "aria-label": "Do compasso" });
    const trechoAte = el("input", { type: "number", class: "pi__compasso-campo", min: 1, inputmode: "numeric", "aria-label": "Ao compasso" });
    const trechoLimpar = botao("pb--pequeno", { texto: "Limpar", disabled: true });
    const interruptor = (classe, ic, texto) => botao(`pi__interruptor ${classe}`, { icone: ic, texto, "aria-pressed": "false" });
    const repetirP = interruptor("pi__repetir", "repetir", "Repetir");
    const metronomoP = interruptor("pi__metronomo", "metronomo", "Metrónomo");
    const contagemP = interruptor("pi__contagem", "contagem", "Contagem de entrada");
    const secEstudar = el(
      "section",
      { class: "pi__seccao", "data-sep": "estudar", hidden: true },
      campo("Velocidade", el("div", { class: "pi__vel-linha" }, velCursor, velTexto), velAtalhos),
      campo(
        "Trecho a repetir",
        el(
          "div",
          { class: "pi__trecho" },
          el("label", {}, "Do compasso ", trechoDe),
          el("label", {}, "ao ", trechoAte),
          trechoLimpar
        ),
        el("p", { class: "pi__nota", texto: "Também podes arrastar sobre a partitura para escolher o trecho." })
      ),
      el("div", { class: "pi__interruptores" }, repetirP, metronomoP, contagemP),
      el(
        "p",
        { class: "pi__nota pi__teclas" },
        "Teclado: espaço toca e pára; ← → saltam um compasso; + − mudam a velocidade; R repete; M metrónomo."
      )
    );

    // Separador "Vista"
    const modoGrupo = segmentos("pi__modo", "Cordas em", MODOS, (v) => {
      st.modo = v;
      guardarPrefs();
      aplicarVista();
    });
    const modoNota = el("p", { class: "pi__nota", hidden: true });
    const disposicaoGrupo = segmentos("pi__disposicao", "Disposição", DISPOSICOES, (v) => {
      st.disposicao = v;
      guardarPrefs();
      aplicarDisposicao();
    });
    const zoomMenos = botao("pb--icone", { icone: "menos", rotulo: "Mais pequena" });
    const zoomMais = botao("pb--icone", { icone: "mais", rotulo: "Maior" });
    const zoomTexto = botao("pi__zoom-valor", { texto: "100%", rotulo: "Voltar ao tamanho normal" });
    const imprimir = botao("pi__accao", { icone: "imprimir", texto: "Imprimir o que está à vista" });
    const descarregar = el(
      "a",
      { class: "pb pi__accao", href: url, download: true },
      icone("descarregar"),
      el("span", { class: "pb__texto", texto: "Descarregar a partitura" })
    );
    const secVista = el(
      "section",
      { class: "pi__seccao", "data-sep": "vista", hidden: true },
      campo("Cordas em", modoGrupo, modoNota),
      campo("Disposição", disposicaoGrupo),
      campo("Tamanho", el("div", { class: "pi__passo" }, zoomMenos, zoomTexto, zoomMais)),
      el("div", { class: "pi__accoes" }, imprimir, descarregar)
    );

    const separadores = el("div", { class: "pi__separadores", role: "tablist", "aria-label": "Opções" });
    SEPARADORES.forEach(([v, nome]) => {
      const b = el("button", { type: "button", class: "pi__separador", role: "tab", "data-sep": v, id: `${idPainel}-${v}`, texto: nome });
      b.addEventListener("click", () => {
        st.separador = v;
        guardarPrefs();
        pintar();
      });
      separadores.append(b);
    });
    [secPistas, secEstudar, secVista].forEach((s) => {
      s.setAttribute("role", "tabpanel");
      s.setAttribute("aria-labelledby", `${idPainel}-${s.dataset.sep}`);
    });
    const fecharPainel = botao("pb--icone pi__fechar", { icone: "fechar", rotulo: "Fechar" });
    const painel = el(
      "aside",
      { class: "pi__painel", id: idPainel, "aria-label": "Pistas e opções" },
      el("div", { class: "pi__painel-topo" }, separadores, fecharPainel),
      secPistas,
      secEstudar,
      secVista
    );
    const alvo = el("div", { class: "pi__at" });
    const folha = el("div", { class: "pi__folha" }, alvo);
    const corpo = el("div", { class: "pi__corpo" }, painel, folha);

    // Barra de transporte
    const inicio = botao("pb--icone pi__inicio", { icone: "inicio", rotulo: "Voltar ao início", disabled: true });
    const tocar = botao("pb--forte pi__tocar", { icone: "tocar", texto: "Tocar", disabled: true });
    const compassoTexto = el("span", { class: "pi__compasso", texto: "" });
    const agora = el("span", { class: "pi__agora", texto: "0:00" });
    const fim = el("span", { class: "pi__fim", texto: "0:00" });
    const posicao = el("input", { type: "range", class: "pi__posicao", min: 0, max: 1, step: 100, value: 0, disabled: true, "aria-label": "Onde vai a música" });
    const velMenos = botao("pb--icone", { icone: "menos", rotulo: "Mais devagar" });
    const velMais = botao("pb--icone", { icone: "mais", rotulo: "Mais depressa" });
    const velValor = botao("pi__vel-valor", { texto: "100%", rotulo: "Velocidade" });
    const repetirB = botao("pb--icone pi__repetir", { icone: "repetir", rotulo: "Repetir", "aria-pressed": "false" });
    const metronomoB = botao("pb--icone pi__metronomo", { icone: "metronomo", rotulo: "Metrónomo", "aria-pressed": "false" });
    const contagemB = botao("pb--icone pi__contagem", { icone: "contagem", rotulo: "Contagem de entrada", "aria-pressed": "false" });
    const abrirPainel = botao("pi__abrir-painel", { icone: "opcoes", texto: "Pistas", "aria-controls": idPainel, "aria-expanded": "false" });
    const barra = el(
      "div",
      { class: "pi__barra", role: "toolbar", "aria-label": "Leitor" },
      el("div", { class: "pi__transporte" }, inicio, tocar, compassoTexto),
      el("div", { class: "pi__linha-tempo" }, agora, posicao, fim),
      el("div", { class: "pi__tempo", role: "group", "aria-label": "Velocidade" }, velMenos, velValor, velMais),
      el("div", { class: "pi__alternar" }, repetirB, metronomoB, contagemB),
      abrirPainel
    );
    raiz.append(estado, corpo, barra);

    // Acções da página, ao lado do título
    const focoB = botao("pi__foco", { icone: "foco", texto: "Ecrã inteiro" });
    const partilhar = botao("pi__partilhar", { icone: "partilhar", texto: "Partilhar" });
    const textoPartilhar = partilhar.querySelector(".pb__texto");
    const accoes = el("div", { class: "pp__accoes" }, focoB, partilhar);
    const topo = pagina && pagina.querySelector(".pp__topo");
    if (topo) {
      topo.querySelectorAll(".pp__accoes").forEach((a) => a.remove());
      topo.append(accoes);
    } else raiz.prepend(accoes);

    const mostrarPainel = (sim) => {
      raiz.classList.toggle("pi--painel-aberto", sim);
      abrirPainel.setAttribute("aria-expanded", sim ? "true" : "false");
    };
    const estreito = () => window.matchMedia("(max-width: 59.99em)").matches;
    abrirPainel.addEventListener("click", () => mostrarPainel(!raiz.classList.contains("pi--painel-aberto")));
    fecharPainel.addEventListener("click", () => mostrarPainel(false));

    // ------------------------------------------------------- do estado ao ecrã
    const caladas = () => {
      // quais pistas não se ouvem, com a maneira de ouvir escolhida
      const solo = st.ouvir === "so" ? st.ver : st.ouvir === "manual" ? st.solo : new Set();
      const mudo = st.ouvir === "sem" ? st.ver : st.ouvir === "manual" ? st.mudo : new Set();
      return { solo, mudo };
    };
    function pintar() {
      const { solo, mudo } = caladas();
      // separadores
      separadores.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", b.dataset.sep === st.separador ? "true" : "false"));
      [secPistas, secEstudar, secVista].forEach((s) => (s.hidden = s.dataset.sep !== st.separador));
      // pistas
      marcarSegmento(ouvirGrupo, st.ouvir);
      misturaNota.hidden = st.ouvir !== "manual";
      listaPistas.querySelectorAll("li").forEach((li) => {
        const s = li.dataset.pista;
        const aVista = st.ver.has(s);
        li.classList.toggle("pi__pista--a-vista", aVista);
        li.classList.toggle("pi__pista--calada", mudo.has(s) || (solo.size > 0 && !solo.has(s)));
        const olho = li.querySelector(".pi__olho");
        premido(olho, aVista);
        mudarIcone(olho, aVista ? "olho" : "olhoFechado");
        premido(li.querySelector(".pi__solo"), solo.has(s));
        premido(li.querySelector(".pi__mudo"), mudo.has(s));
        li.querySelector(".pi__vol").value = st.volume.has(s) ? st.volume.get(s) : 100;
      });
      verTodas.disabled = pistas.length > 0 && st.ver.size === pistas.length;
      const nomes = pistas.filter((p) => st.ver.has(p.slug)).map((p) => p.nome);
      abrirPainel.title = nomes.length ? `Pistas e opções (à vista: ${nomes.join(", ")})` : "Pistas e opções";
      // estudar
      velCursor.value = st.vel;
      const andamento = bpm ? ` (${Math.round((bpm * st.vel) / 100)} bpm)` : "";
      velTexto.textContent = `${st.vel}%${andamento}`;
      velValor.querySelector(".pb__texto").textContent = `${st.vel}%`;
      velValor.classList.toggle("pi__vel-valor--mudada", st.vel !== 100);
      velAtalhos.querySelectorAll("button").forEach((b) => premido(b, Number(b.dataset.vel) === st.vel));
      velMenos.disabled = st.vel <= VEL_MIN;
      velMais.disabled = st.vel >= VEL_MAX;
      if (document.activeElement !== trechoDe) trechoDe.value = st.trecho ? st.trecho.de : "";
      if (document.activeElement !== trechoAte) trechoAte.value = st.trecho ? st.trecho.ate : "";
      trechoLimpar.disabled = !st.trecho;
      [repetirB, repetirP].forEach((b) => premido(b, st.repetir));
      [metronomoB, metronomoP].forEach((b) => premido(b, st.metronomo));
      [contagemB, contagemP].forEach((b) => premido(b, st.contagem));
      const rotuloRepetir = st.trecho ? `Repetir os compassos ${st.trecho.de} a ${st.trecho.ate}` : "Repetir";
      repetirB.title = rotuloRepetir;
      repetirB.setAttribute("aria-label", rotuloRepetir);
      // vista
      marcarSegmento(modoGrupo, st.modo);
      const algumaTab = pistas.some((p) => p.tab);
      const tabAVista = pistas.some((p) => p.tab && st.ver.has(p.slug));
      modoGrupo.querySelectorAll("button").forEach((b) => (b.disabled = !tabAVista));
      modoNota.hidden = tabAVista || !pistas.length;
      modoNota.textContent = algumaTab
        ? `Das pistas à vista, nenhuma tem tablatura. Têm: ${pistas.filter((p) => p.tab).map((p) => p.nome).join(", ")}.`
        : "Esta partitura não tem tablaturas.";
      marcarSegmento(disposicaoGrupo, st.disposicao);
      zoomTexto.querySelector(".pb__texto").textContent = `${st.zoom}%`;
      zoomMenos.disabled = st.zoom <= 50;
      zoomMais.disabled = st.zoom >= 160;
      folha.classList.toggle("pi__folha--linha", st.disposicao === "linha");
      // ecrã inteiro
      premido(focoB, st.foco);
      mudarIcone(focoB, st.foco ? "focoSair" : "foco");
      focoB.querySelector(".pb__texto").textContent = st.foco ? "Sair do ecrã inteiro" : "Ecrã inteiro";
    }

    // ------------------------------------------------------ do estado ao leitor
    const aplicarSom = comApi(() => {
      const { solo, mudo } = caladas();
      const todas = api.score ? api.score.tracks : [];
      api.changeTrackSolo(todas, false);
      api.changeTrackMute(todas, false);
      const gemeas = pistas.filter((p) => p.tab && p.tab !== p.track).map((p) => p.tab);
      if (gemeas.length) api.changeTrackMute(gemeas, true); // a tablatura repete a pauta
      pistas.forEach((p) => {
        if (solo.has(p.slug)) api.changeTrackSolo([p.track], true);
        if (mudo.has(p.slug)) api.changeTrackMute([p.track], true);
        api.changeTrackVolume([p.track], (st.volume.has(p.slug) ? st.volume.get(p.slug) : 100) / 100);
      });
      pintar();
    });

    const aplicarVista = comApi(() => {
      const mostrar = [];
      pistas
        .filter((p) => st.ver.has(p.slug))
        .forEach((p) => {
          const tab = p.tab;
          if (!tab) return mostrar.push(p.track);
          if (tab === p.track) {
            // a mesma pista tem pauta e tablatura
            tab.staves.forEach((s) => {
              if (!s.isStringed) return;
              s.showStandardNotation = st.modo !== "tab";
              s.showTablature = st.modo !== "partitura";
            });
            return mostrar.push(p.track);
          }
          if (st.modo !== "tab") mostrar.push(p.track);
          if (st.modo !== "partitura") mostrar.push(tab);
        });
      if (!mostrar.length) return;
      estado.textContent = "A desenhar…";
      api.renderTracks(mostrar.sort((a, b) => a.index - b.index));
      // "só o que vejo" e "sem o que vejo" dependem do que está à vista
      aplicarSom();
    });

    const aplicarEstudo = comApi(() => {
      api.playbackSpeed = st.vel / 100;
      api.isLooping = st.repetir;
      api.metronomeVolume = st.metronomo ? 1 : 0;
      api.countInVolume = st.contagem ? 1 : 0;
      pintar();
    });

    const alturaDoTopo = () => {
      const cabecalho = document.querySelector(".md-header");
      return st.foco || !cabecalho ? 0 : cabecalho.offsetHeight;
    };
    const aplicarDisposicao = comApi((desenhar = true) => {
      const linha = st.disposicao === "linha";
      api.settings.display.layoutMode = linha ? AT.LayoutMode.Horizontal : AT.LayoutMode.Page;
      api.settings.display.scale = st.zoom / 100;
      // em linha, é a folha que desliza para os lados; em página, a janela para baixo
      api.settings.player.scrollElement = linha ? folha : "html,body";
      // O alphaTab 1.8 guarda o elemento que desliza na primeira vez que o usa;
      // sem o esquecer aqui, a troca de disposição não mudava quem acompanha o cursor.
      if (api.uiFacade) api.uiFacade._scrollContainer = null;
      api.settings.player.scrollOffsetY = -alturaDoTopo() - 24;
      api.settings.player.scrollOffsetX = -24;
      // A página só acompanha o cursor depois de se carregar em Tocar. Em linha,
      // o cursor fica sempre à esquerda; em página, desliza-se quando ele sai do ecrã.
      api.settings.player.scrollMode = !aAcompanhar ? AT.ScrollMode.Off : linha ? AT.ScrollMode.Continuous : AT.ScrollMode.OffScreen;
      api.updateSettings();
      pintar();
      if (desenhar) {
        estado.textContent = "A desenhar…";
        api.render();
      }
    });

    // Compassos: a lista do alphaTab, pela ordem em que se tocam (com repetições).
    const tabela = () => (api && api.tickCache && api.tickCache.masterBars) || [];
    const indiceDoTick = (tick) => {
      const t = tabela();
      for (let i = 0; i < t.length; i++) if (tick < t[i].end) return i;
      return t.length - 1;
    };
    const compassoDoTick = (tick) => {
      const t = tabela();
      return t.length ? t[indiceDoTick(tick)].masterBar.index + 1 : 0;
    };

    // O trecho no leitor: realça-o na partitura e limita a reprodução a ele.
    const realcarTrecho = comApi((limitar) => {
      if (!st.trecho || !api.tracks.length) return;
      const barras = api.tracks[0].staves[0].bars;
      const b1 = barras[st.trecho.de - 1];
      const b2 = barras[st.trecho.ate - 1];
      if (!b1 || !b2 || !b1.voices[0].beats.length || !b2.voices[0].beats.length) return;
      try {
        api.highlightPlaybackRange(b1.voices[0].beats[0], b2.voices[0].beats[b2.voices[0].beats.length - 1]);
        if (limitar) api.applyPlaybackRangeFromHighlight();
      } catch (e) {
        /* a partitura ainda não está desenhada: volta a tentar-se no próximo desenho */
      }
    });
    const mudarTrecho = (de, ate) => {
      if (!de || !ate) return;
      const a = entre(Math.min(de, ate), 1, compassos || de);
      const b = entre(Math.max(de, ate), 1, compassos || ate);
      st.trecho = { de: a, ate: b };
      st.repetir = true; // quem escolhe um trecho quer ouvi-lo em ciclo
      realcarTrecho(true);
      aplicarEstudo();
    };
    const limparTrecho = comApi(() => {
      st.trecho = null;
      api.playbackRange = null;
      try {
        api.clearPlaybackRangeHighlight();
      } catch (e) {
        /* nada realçado */
      }
      pintar();
    });

    function mudarVelocidade(v) {
      st.vel = entre(Math.round(v / 5) * 5, VEL_MIN, VEL_MAX);
      aplicarEstudo();
    }
    const mudarZoom = (z) => {
      st.zoom = entre(z, 50, 160);
      guardarPrefs();
      aplicarDisposicao();
    };
    const alternar = (chave) => {
      st[chave] = !st[chave];
      aplicarEstudo();
    };
    const saltarCompasso = comApi((passo) => {
      const t = tabela();
      if (!t.length) return;
      const i = indiceDoTick(api.tickPosition);
      // a meio de um compasso, "para trás" volta ao princípio dele
      const aMeio = api.tickPosition > t[i].start + 10;
      const j = entre(passo < 0 && aMeio ? i : i + passo, 0, t.length - 1);
      api.tickPosition = t[j].start;
    });
    const focar = (sim) => {
      st.foco = sim;
      document.body.classList.toggle("pi-foco", sim);
      const raizDoc = document.documentElement;
      if (sim && raizDoc.requestFullscreen) raizDoc.requestFullscreen().catch(() => {});
      else if (!sim && document.fullscreenElement) document.exitFullscreen().catch(() => {});
      aplicarDisposicao(false);
      pintar();
    };

    // ------------------------------------------------------------- comandos
    verTodas.addEventListener("click", () => {
      pistas.forEach((p) => st.ver.add(p.slug));
      aplicarVista();
    });
    velCursor.addEventListener("input", () => mudarVelocidade(Number(velCursor.value)));
    velMenos.addEventListener("click", () => mudarVelocidade(st.vel - 5));
    velMais.addEventListener("click", () => mudarVelocidade(st.vel + 5));
    velValor.addEventListener("click", () => {
      // no telemóvel não há − e + na barra: o valor abre o separador Estudar, com o cursor
      if (!estreito()) return mudarVelocidade(100);
      st.separador = "estudar";
      mostrarPainel(true);
      pintar();
    });
    [trechoDe, trechoAte].forEach((c) =>
      c.addEventListener("change", () => {
        const de = Number(trechoDe.value);
        const ate = Number(trechoAte.value) || de;
        if (!de) return limparTrecho();
        mudarTrecho(de, ate);
      })
    );
    trechoLimpar.addEventListener("click", limparTrecho);
    [repetirB, repetirP].forEach((b) => b.addEventListener("click", () => alternar("repetir")));
    [metronomoB, metronomoP].forEach((b) => b.addEventListener("click", () => alternar("metronomo")));
    [contagemB, contagemP].forEach((b) => b.addEventListener("click", () => alternar("contagem")));
    zoomMenos.addEventListener("click", () => mudarZoom(st.zoom - 10));
    zoomMais.addEventListener("click", () => mudarZoom(st.zoom + 10));
    zoomTexto.addEventListener("click", () => mudarZoom(100));
    imprimir.addEventListener("click", comApi(() => {
      try {
        api.print();
      } catch (e) {
        estado.textContent = "Não foi possível abrir a janela de impressão (o browser bloqueou-a?).";
      }
    }));
    focoB.addEventListener("click", () => focar(!st.foco));

    const linhaDaPista = (p) => {
      const li = el("li", { class: "pi__pista", "data-pista": p.slug });
      const olho = botao("pb--fantasma pi__olho", { icone: "olho", rotulo: `Ver também: ${p.nome}`, "aria-pressed": "false" });
      olho.addEventListener("click", () => {
        if (st.ver.has(p.slug)) {
          if (st.ver.size === 1) return; // fica sempre uma pista à vista
          st.ver.delete(p.slug);
        } else st.ver.add(p.slug);
        aplicarVista();
      });
      const nome = el("button", { type: "button", class: "pi__nome", title: `Ver só: ${p.nome}`, texto: p.nome });
      nome.addEventListener("click", () => {
        st.ver = new Set([p.slug]);
        aplicarVista();
        if (estreito()) mostrarPainel(false);
      });
      const vol = el("input", { type: "range", class: "pi__vol", min: 0, max: 100, step: 5, value: 100, "aria-label": `Volume: ${p.nome}` });
      vol.addEventListener("input", () => {
        const v = Number(vol.value);
        if (v === 100) st.volume.delete(p.slug);
        else st.volume.set(p.slug, v);
        if (api) api.changeTrackVolume([p.track], v / 100);
      });
      li.append(olho, el("div", { class: "pi__pista-meio" }, nome, vol));
      [
        ["solo", "S", "Só esta"],
        ["mudo", "M", "Sem esta"],
      ].forEach(([accao, letra, rotulo]) => {
        const b = botao(`pi__${accao}`, { texto: letra, rotulo: `${rotulo}: ${p.nome}`, "aria-pressed": "false" });
        b.addEventListener("click", () => {
          // a partir de "só/sem o que vejo", a mistura à mão começa do que se está a ouvir
          if (st.ouvir !== "manual") {
            const actual = caladas();
            st.solo = new Set(actual.solo);
            st.mudo = new Set(actual.mudo);
            st.ouvir = "manual";
          }
          const [conjunto, oposto] = accao === "solo" ? [st.solo, st.mudo] : [st.mudo, st.solo];
          if (conjunto.has(p.slug)) conjunto.delete(p.slug);
          else {
            conjunto.add(p.slug);
            oposto.delete(p.slug);
          }
          if (!st.solo.size && !st.mudo.size) st.ouvir = "tudo";
          aplicarSom();
        });
        li.append(b);
      });
      return li;
    };

    pintar();

    // ---------------------------------------------------------------- alphaTab
    try {
      AT = await alphaTabPronto();
    } catch (e) {
      estado.textContent = `Não deu: ${e.message}. Tenta outra vez mais tarde.`;
      return;
    }
    if (!raiz.isConnected) return; // a pessoa já saiu da página
    estado.textContent = "A carregar a partitura…";
    api = new AT.AlphaTabApi(alvo, {
      core: { file: url, fontDirectory: `${BASE}font/`, scriptFile: `${BASE}alphaTab.min.js`, tracks: [0] },
      display: {
        layoutMode: st.disposicao === "linha" ? "Horizontal" : "Page",
        scale: st.zoom / 100,
      },
      player: {
        enablePlayer: true,
        playerMode: "EnabledSynthesizer",
        soundFont: `${BASE}soundfont/sonivox.sf3`,
        enableCursor: true,
        enableUserInteraction: true,
        scrollElement: st.disposicao === "linha" ? folha : "html,body",
        scrollOffsetY: -alturaDoTopo() - 24,
        scrollOffsetX: -24,
        // ao abrir, o alphaTab saltava para o primeiro compasso, por baixo do
        // cabeçalho: só se acompanha o cursor depois de Tocar (aplicarDisposicao)
        scrollMode: "Off",
      },
    });
    const instancia = {
      raiz,
      api,
      comandos: {
        tocar: () => api.isReadyForPlayback && api.playPause(),
        saltar: saltarCompasso,
        velocidade: (d) => mudarVelocidade(st.vel + d),
        repetir: () => alternar("repetir"),
        metronomo: () => alternar("metronomo"),
        sairDoFoco: () => st.foco && focar(false),
      },
    };
    instancias.push(instancia);
    api.error.on((e) => {
      estado.textContent = `Não foi possível abrir a partitura (${(e && e.message) || e}).`;
    });

    api.scoreLoaded.on((score) => {
      pistas = agrupar(score);
      bpm = score.tempo || 0;
      compassos = score.masterBars.length;
      [trechoDe, trechoAte].forEach((c) => (c.max = compassos));
      if (st.trecho && (st.trecho.de > compassos || st.trecho.ate > compassos || st.trecho.de > st.trecho.ate)) st.trecho = null;

      // Que pistas se vêem primeiro: as da ligação, as do instrumento que a pessoa toca, a primeira.
      const pedidas = lista(params.get("ver"));
      const meu = ler("tum-instrumento");
      const palavra = meu && (PALAVRA[meu] || meu.replace(/s$/, ""));
      let ver = pedidas.includes("todos") ? pistas : pistas.filter((p) => pedidas.includes(p.slug));
      if (!ver.length && palavra) ver = pistas.filter((p) => slug(p.nome).includes(palavra));
      if (!ver.length) ver = pistas.slice(0, 1);
      st.ver = new Set(ver.map((p) => p.slug));
      // o que veio na ligação e não existe nesta partitura sai
      const existe = (s) => pistas.some((p) => p.slug === s);
      st.solo = new Set([...st.solo].filter(existe));
      st.mudo = new Set([...st.mudo].filter(existe));
      [...st.volume.keys()].filter((s) => !existe(s)).forEach((s) => st.volume.delete(s));
      if (st.ouvir === "manual" && !st.solo.size && !st.mudo.size) st.ouvir = "tudo";

      listaPistas.replaceChildren(...pistas.map(linhaDaPista));
      aplicarVista();
      // Também aqui, e não só em playerReady: os sons podem chegar antes da partitura,
      // e sem isto a tablatura gémea soava por cima da pauta.
      aplicarSom();
      aplicarEstudo();
    });

    let trechoPorAplicar = Boolean(st.trecho);
    api.postRenderFinished.on(() => {
      estado.textContent = api.isReadyForPlayback ? "" : "A carregar os sons…";
      // um desenho novo apaga o realce do trecho
      if (st.trecho) realcarTrecho(trechoPorAplicar && api.isReadyForPlayback);
    });
    api.soundFontLoad.on((e) => {
      if (e.total) estado.textContent = `A carregar os sons… ${Math.round((e.loaded / e.total) * 100)}%`;
    });
    api.playerReady.on(() => {
      [inicio, tocar, posicao].forEach((b) => (b.disabled = false));
      estado.textContent = "";
      aplicarSom();
      aplicarEstudo();
      if (trechoPorAplicar) {
        realcarTrecho(true);
        trechoPorAplicar = false;
      }
    });
    api.playbackRangeChanged.on((e) => {
      // o trecho escolhido a arrastar (ou apagado com um toque) na partitura
      const r = e.playbackRange;
      if (!r) {
        if (!trechoPorAplicar) st.trecho = null;
      } else if (tabela().length) {
        st.trecho = { de: compassoDoTick(r.startTick), ate: compassoDoTick(Math.max(r.startTick, r.endTick - 1)) };
      }
      pintar();
    });
    api.playerStateChanged.on((e) => {
      const aTocar = e.state === 1;
      if (aTocar && !aAcompanhar) {
        aAcompanhar = true;
        aplicarDisposicao(false);
      }
      mudarIcone(tocar, aTocar ? "pausa" : "tocar");
      tocar.querySelector(".pb__texto").textContent = aTocar ? "Pausa" : "Tocar";
      tocar.classList.toggle("pi__tocar--a-tocar", aTocar);
    });
    let aArrastar = false;
    api.playerPositionChanged.on((e) => {
      fim.textContent = tempo(e.endTime);
      posicao.max = Math.max(1, Math.round(e.endTime));
      if (!aArrastar) {
        agora.textContent = tempo(e.currentTime);
        posicao.value = Math.round(e.currentTime);
      }
      const c = compassoDoTick(e.currentTick);
      compassoTexto.textContent = c ? `Compasso ${c} de ${compassos}` : "";
    });
    posicao.addEventListener("input", () => {
      aArrastar = true;
      agora.textContent = tempo(Number(posicao.value));
    });
    posicao.addEventListener("change", () => {
      api.timePosition = Number(posicao.value);
      aArrastar = false;
    });

    tocar.addEventListener("click", () => api.playPause());
    inicio.addEventListener("click", () => api.stop());

    partilhar.addEventListener("click", async () => {
      const u = new URL(location.href);
      [...u.searchParams.keys()].forEach((k) => u.searchParams.delete(k));
      const p = u.searchParams;
      p.set("ver", st.ver.size === pistas.length && pistas.length > 1 ? "todos" : [...st.ver].join(","));
      if (st.modo !== "partitura") p.set("modo", st.modo);
      if (st.ouvir === "so" || st.ouvir === "sem") p.set("ouvir", st.ouvir);
      if (st.ouvir === "manual") {
        if (st.solo.size) p.set("solo", [...st.solo].join(","));
        if (st.mudo.size) p.set("mudo", [...st.mudo].join(","));
      }
      if (st.volume.size) p.set("vol", [...st.volume].map(([s, v]) => `${s}:${v}`).join(","));
      if (st.vel !== 100) p.set("vel", st.vel);
      if (st.trecho) p.set("compassos", `${st.trecho.de}-${st.trecho.ate}`);
      else if (st.repetir) p.set("repetir", "1");
      if (st.metronomo) p.set("metro", "1");
      if (st.contagem) p.set("contagem", "1");
      u.hash = "";
      const ligacao = u.toString().replace(/%2C/g, ",").replace(/%3A/g, ":");
      const titulo = raiz.dataset.titulo || document.title;
      try {
        if (navigator.share) {
          await navigator.share({ title: `${titulo} - partitura interactiva`, url: ligacao });
          return;
        }
        await navigator.clipboard.writeText(ligacao);
        textoPartilhar.textContent = "Ligação copiada";
      } catch (e) {
        if (e && e.name === "AbortError") return; // a pessoa fechou a folha de partilha
        window.prompt("Copia a ligação:", ligacao);
      }
      setTimeout(() => (textoPartilhar.textContent = "Partilhar"), 2500);
    });
  }

  // ------------------------------------------------------------------- teclado
  const instancias = [];
  const actual = () => instancias.find((i) => i.raiz.isConnected);
  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const onde = e.target instanceof Element ? e.target : document.body;
    if (onde.closest("input, select, textarea, [contenteditable]")) return;
    const i = actual();
    if (!i) return;
    const c = i.comandos;
    // a barra de espaços num botão ou numa ligação já faz o que é dele
    if (e.code === "Space" && !e.repeat && !onde.closest("button, a")) c.tocar();
    else if (e.key === "ArrowLeft") c.saltar(-1);
    else if (e.key === "ArrowRight") c.saltar(1);
    else if (e.key === "+" || e.key === "=") c.velocidade(5);
    else if (e.key === "-") c.velocidade(-5);
    else if (e.key === "r" || e.key === "R") c.repetir();
    else if (e.key === "m" || e.key === "M") c.metronomo();
    else return;
    e.preventDefault();
  });
  // Sair do ecrã inteiro com Esc (ou pelo browser) repõe o cabeçalho do site.
  document.addEventListener("fullscreenchange", () => {
    const i = actual();
    if (!document.fullscreenElement && i) i.comandos.sairDoFoco();
  });

  // Ao mudar de página (navegação instantânea), o leitor da página anterior pára.
  function preparar() {
    for (let i = instancias.length - 1; i >= 0; i--) {
      if (!instancias[i].raiz.isConnected) {
        try {
          instancias[i].api.destroy();
        } catch (e) {
          /* já estava desligado */
        }
        instancias.splice(i, 1);
      }
    }
    if (!actual()) document.body.classList.remove("pi-foco");
    if (!BASE) return;
    document.querySelectorAll(".partitura-interactiva:not([data-ligado])").forEach((raiz) => {
      raiz.dataset.ligado = "1";
      montar(raiz);
    });
  }

  if (typeof document$ !== "undefined") document$.subscribe(preparar);
  else document.addEventListener("DOMContentLoaded", preparar);
})();
