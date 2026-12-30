/*
 * Página da partitura interactiva (musicas/<música>/partitura/, gerada por
 * hooks/partituras_interactivas.py): a partitura a tocar no browser, com o
 * alphaTab (_assets/vendor/alphatab-<versão>/).
 *
 * A partitura ocupa a página. À volta dela:
 *  - ao lado, as Pistas (o misturador), que se podem esconder: o olho junta a
 *    pista à vista, o nome mostra só essa, S ouve-a sozinha, M tira-a, e cada
 *    uma tem o seu volume. Por cima, três maneiras de ouvir: tudo, só o que
 *    vejo, sem o que vejo;
 *  - por cima, duas barras sempre à mão:
 *     · Estudar: velocidade, tom (meio tom de cada vez: notas, armação, acordes
 *       e som; a tablatura fica com os trastes do original), trecho a repetir (por números de compasso ou
 *       arrastando na partitura), repetir, metrónomo, contagem de entrada;
 *     · Vista: cordas em partitura, tablatura ou as duas (por omissão, as
 *       duas, nas pistas que têm tablatura); página ou linha contínua;
 *       tamanho; imprimir; descarregar;
 *  - em baixo, a barra de transporte: início, tocar, compasso e tempo.
 *  - "Partilhar": uma ligação que abre a página tal como está (pistas, mistura,
 *    volumes, velocidade, tom, trecho): ?ver=bandolim&ouvir=sem&vel=80&tom=2&compassos=12-16
 *
 * No telemóvel não cabem barras: Pistas, Estudar e Vista são três botões por
 * baixo do título, e cada um abre a sua gaveta.
 *
 * O que é de cada aparelho (tamanho, disposição, cordas, pistas escondidas)
 * fica guardado no próprio aparelho e não vai na ligação.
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
  const MODO_OMISSAO = "ambas";
  const OUVIR = [
    ["tudo", "Tudo"],
    ["so", "Só o que vejo"],
    ["sem", "Sem o que vejo"],
  ];
  const DISPOSICOES = [
    ["pagina", "Página"],
    ["linha", "Linha contínua"],
  ];
  // As três partes dos comandos, com o ícone do botão que abre cada uma.
  const PARTES = [
    ["pistas", "Pistas", "opcoes"],
    ["estudar", "Estudar", "metronomo"],
    ["vista", "Vista", "vista"],
  ];
  const VEL_MIN = 30;
  const VEL_MAX = 150;
  // Tom: até meia oitava para cima ou para baixo, em meios-tons.
  const TOM_MAX = 6;
  // Nome do tom pela armação de clave (-7 = sete bemóis ... 7 = sete sustenidos).
  const TOM_MAIOR = ["C♭", "G♭", "D♭", "A♭", "E♭", "B♭", "F", "C", "G", "D", "A", "E", "B", "F♯", "C♯"];
  const TOM_MENOR = ["A♭m", "E♭m", "B♭m", "Fm", "Cm", "Gm", "Dm", "Am", "Em", "Bm", "F♯m", "C♯m", "G♯m", "D♯m", "A♯m"];
  // Os dois tons com esta armação: as partituras raramente dizem se é maior ou menor.
  const nomeDoTom = (armacao) => (TOM_MAIOR[armacao + 7] ? `${TOM_MAIOR[armacao + 7]} / ${TOM_MENOR[armacao + 7]}` : "");
  // Uma sílaba de "letra" que é, toda ela, o nome de um acorde ("Em", "B7", "D/F#").
  const SO_ACORDE = /^[A-G][#b♯♭]?(?:maj|min|m|dim|aug|sus|add|°|º|\+)?\d*(?:\([^)]*\))?(?:\/[A-G][#b♯♭]?)?$/;
  // Subir s meios-tons anda 7·s quintas no ciclo; fica entre seis bemóis e cinco sustenidos.
  const transporArmacao = (armacao, s) => (s ? ((((armacao + 7 * s) % 12) + 18) % 12) - 6 : armacao);
  const NOTAS_SUST = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
  const NOTAS_BEM = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"];
  // O nome de um acorde noutro tom: a nota de base e o baixo ("Am7/G" +2 -> "Bm7/A").
  const transporAcorde = (nome, s, bemois) =>
    !s || !nome
      ? nome
      : nome.replace(/(^|\/)([A-G])([#b♯♭]?)/g, (_, antes, letra, acid) => {
          const i = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }[letra] + (/[#♯]/.test(acid) ? 1 : /[b♭]/.test(acid) ? -1 : 0);
          return antes + (bemois ? NOTAS_BEM : NOTAS_SUST)[(((i + s) % 12) + 12) % 12];
        });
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
    vista:
      "m15.5 14 5 5-1.5 1.5-5-5v-.79l-.27-.28A6.47 6.47 0 0 1 9.5 16 6.5 6.5 0 0 1 3 9.5 6.5 6.5 0 0 1 9.5 3 6.5 6.5 0 0 1 16 9.5c0 1.61-.59 3.09-1.57 4.23l.28.27zm-6 0C12 14 14 12 14 9.5S12 5 9.5 5 5 7 5 9.5 7 14 9.5 14m2.5-4h-2v2H9v-2H7V9h2V7h1v2h2z",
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

  // As alturas das notas, por ordem: duas pistas com a mesma sequência são a
  // mesma música (a pauta e a tablatura do mesmo bandolim, que o MuseScore e o
  // Sibelius exportam como dois instrumentos).
  const assinatura = (track) => {
    const notas = [];
    for (const staff of track.staves)
      for (const bar of staff.bars)
        for (const voice of bar.voices)
          for (const beat of voice.beats) for (const n of beat.notes) notas.push(n.realValue);
    return notas;
  };
  // A mesma música: as mesmas notas, pela mesma ordem. Aceita-se que algumas
  // estejam à oitava (uma passagem em 8va na pauta que a tablatura não tem),
  // desde que nove em cada dez sejam exactamente iguais.
  const mesmaMusica = (a, b) => {
    if (!a.length || a.length !== b.length) return false;
    let iguais = 0;
    for (let i = 0; i < a.length; i++) {
      if (a[i] === b[i]) iguais++;
      else if ((a[i] - b[i]) % 12 !== 0) return false;
    }
    return iguais >= a.length * 0.9;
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
      if (!temTab(t) || !assin[i].length) return;
      const j = tracks.findIndex((u, k) => k !== i && !gemea.has(k) && !temTab(u) && mesmaMusica(assin[k], assin[i]));
      if (j >= 0) {
        gemea.set(j, t);
        usadas.add(i);
      }
    });
    const lista = tracks
      .map((t, i) => ({ track: t, tab: gemea.get(i) || (temTab(t) ? t : null), i, nome: t.name.trim() || `Pista ${i + 1}` }))
      .filter((p) => !usadas.has(p.i));
    // Duas pistas com o mesmo nome (dois "Bandolim", dois "Trompete") ganham número.
    const quantas = {};
    lista.forEach((p) => (quantas[p.nome] = (quantas[p.nome] || 0) + 1));
    const ordem = {};
    lista.forEach((p) => {
      if (quantas[p.nome] < 2) return;
      ordem[p.nome] = (ordem[p.nome] || 0) + 1;
      p.nome = `${p.nome} ${ordem[p.nome]}`;
    });
    const vistos = {};
    return lista.map((p) => {
      let s = slug(p.nome);
      vistos[s] = (vistos[s] || 0) + 1;
      if (vistos[s] > 1) s = `${s}-${vistos[s]}`;
      return { ...p, slug: s };
    });
  }

  /*
   * MusicXML exportado do Sibelius: o alphaTab 1.8 lê-o mal de duas maneiras.
   *  - Cada nota traz <instrument id="…"/>. O alphaTab trata qualquer nota com
   *    essa referência como percussão, e a nota sai sem altura: vê-se na pauta
   *    mas toca a tecla MIDI 0, que não se ouve.
   *  - As partes não dizem que som MIDI usam: tocava tudo como piano, e a
   *    percussão sem som nenhum.
   * Aqui tira-se a referência das notas com altura e dá-se a cada parte um som,
   * pelo nome do instrumento. Os ficheiros do MuseScore já vêm bem e passam
   * sem alterações (devolve o mesmo texto).
   */
  // [o que procurar no som/nome da parte, programa General MIDI (a contar de 1)]
  const SONS_MIDI = [
    [/guitarron/, 26], // o Sibelius chama "guitarrón" à guitarra que acompanha
    [/pluck\.bass|acoustic bass|baixo ac|contrabaixo el|baixo el/, 33],
    [/strings\.contrabass|contrabaixo|contrabass|double bass/, 44],
    [/strings\.cello|violoncel|cello/, 43],
    [/strings\.viola\b|^viola$/, 42],
    [/strings\.violin|violino|violin/, 41],
    [/pluck\.harp|harpa|harp/, 47],
    [/guitar\.nylon|classical guitar|guitarra cl/, 25],
    [/pluck\.|bandolim|mandolin|cavaquinho|braguesa|guitarra|guitar|viola/, 26],
    [/accordion|acorde[aã]o/, 22],
    [/keyboard\.organ|[oó]rg[aã]o|organ/, 20],
    [/wind\.flutes|flauta|flute|piccolo/, 74],
    [/clarinet/, 72],
    [/sax/, 66],
    [/oboe|obo[eé]/, 69],
    [/trumpet|trompete/, 57],
    [/french-horn|horn in|trompa/, 61],
    [/euphonium|euf[oô]nio|bombardino/, 58],
    [/trombone/, 58],
    [/tuba/, 59],
    [/timpani|t[ií]mpanos/, 48],
    [/voice|vocal|ensemble|coro|choir|voz|sopran|alto|tenor|bar[ií]ton|bass|baixo|solista|m[eé]dio/, 53],
    [/piano/, 1],
  ];
  // percussão sem altura: [nome, tecla General MIDI de percussão (a contar de 1)]
  const PERCUSSAO_MIDI = [
    [/bumbo|bombo|bass drum|kick/, 37],
    [/prato|cymbal/, 50],
    [/tri[aâ]ngulo|triangle/, 82],
    [/bell|cowbell|chocalho/, 57],
    [/pandeir|tambourine/, 55],
    [/caj[oó]n|bongo|conga/, 61],
    [/caixa|tarola|snare/, 39],
  ];
  function corrigirMusicXml(texto) {
    const notasComInstrumento = texto.includes("<instrument ");
    const semSomMidi = texto.includes("<score-part") && !texto.includes("<midi-instrument");
    if (!notasComInstrumento && !semSomMidi) return texto;
    const doc = new DOMParser().parseFromString(texto, "application/xml");
    if (doc.querySelector("parsererror") || !doc.querySelector("score-partwise")) return texto;
    let mudou = false;
    const filho = (pai, nome) => [...pai.children].find((c) => c.localName === nome);
    const novo = (nome, conteudo, attrs = {}) => {
      const e = doc.createElement(nome);
      if (conteudo != null) e.textContent = conteudo;
      Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, v));
      return e;
    };
    // que partes são percussão sem altura (só notas <unpitched>)
    const soPercussao = new Set();
    doc.querySelectorAll("score-partwise > part").forEach((parte) => {
      let comAltura = false;
      let semAltura = false;
      parte.querySelectorAll("note").forEach((nota) => {
        if (filho(nota, "pitch")) {
          comAltura = true;
          const ref = filho(nota, "instrument");
          if (ref) {
            ref.remove();
            mudou = true;
          }
        } else if (filho(nota, "unpitched")) semAltura = true;
      });
      if (semAltura && !comAltura) soPercussao.add(parte.getAttribute("id"));
    });
    doc.querySelectorAll("part-list > score-part").forEach((sp) => {
      if (filho(sp, "midi-instrument")) return;
      const id = sp.getAttribute("id");
      let si = filho(sp, "score-instrument");
      if (!si) {
        si = novo("score-instrument", null, { id: `${id}-I1` });
        si.append(novo("instrument-name", (filho(sp, "part-name") || {}).textContent || ""));
        sp.append(si);
      }
      const pista = semAcentos(
        [...si.querySelectorAll("instrument-sound, virtual-name, instrument-name")].map((e) => e.textContent).join(" ") +
          " " +
          ((filho(sp, "part-name") || {}).textContent || "")
      );
      const mi = novo("midi-instrument", null, { id: si.getAttribute("id") });
      if (soPercussao.has(id)) {
        const tecla = (PERCUSSAO_MIDI.find(([re]) => re.test(pista)) || [null, 39])[1];
        mi.append(novo("midi-channel", "10"), novo("midi-unpitched", String(tecla)));
      } else {
        const programa = (SONS_MIDI.find(([re]) => re.test(pista)) || [null, 1])[1];
        mi.append(novo("midi-program", String(programa)));
      }
      sp.append(mi);
      mudou = true;
    });
    return mudou ? new XMLSerializer().serializeToString(doc) : texto;
  }

  // Vai buscar a partitura e, se for MusicXML que precise, corrige-a antes de a dar ao alphaTab.
  async function buscarPartitura(url) {
    const resposta = await fetch(url);
    if (!resposta.ok) throw new Error(`o ficheiro respondeu ${resposta.status}`);
    const dados = new Uint8Array(await resposta.arrayBuffer());
    // texto XML começa por "<" (com ou sem a marca de ordem dos bytes); o resto (Guitar Pro, .mxl) passa como está
    const inicio = dados[0] === 0xef ? 3 : 0;
    if (dados[inicio] !== 0x3c) return dados;
    const texto = new TextDecoder("utf-8").decode(dados);
    const corrigido = corrigirMusicXml(texto);
    return corrigido === texto ? dados : new TextEncoder().encode(corrigido);
  }

  const lista = (texto) => (texto || "").split(",").map((s) => s.trim()).filter(Boolean);

  // Obter os dois recursos antes de instalar os comandos. Uma nova tentativa
  // usa a mesma página, com os parâmetros de estudo e a ligação ao original.
  async function abrirPartitura(raiz, repetir = false) {
    const estado = el("p", { class: "pi__estado", role: "status", tabindex: "-1", texto: "A carregar a partitura…" });
    raiz.replaceChildren(estado);
    if (repetir) estado.focus({ preventScroll: true });
    function falhou() {
      if (!raiz.isConnected || raiz.querySelector(".leitor-recuperar")) return;
      const restaurar = raiz.contains(document.activeElement);
      raiz.replaceChildren(estado);
      estado.textContent = "Não foi possível abrir a partitura. Verifica a ligação e tenta novamente.";
      const tentar = el("button", { type: "button", texto: "Tentar novamente" });
      tentar.addEventListener("click", () => abrirPartitura(raiz, true), { once: true });
      const original = el("a", { href: raiz.dataset.ficheiro, download: true, texto: "Descarregar partitura" });
      raiz.append(el("div", { class: "leitor-recuperar" }, tentar, original));
      if (restaurar) tentar.focus({ preventScroll: true });
    }
    let AT, dados;
    try {
      [AT, dados] = await Promise.all([alphaTabPronto(), buscarPartitura(raiz.dataset.ficheiro)]);
    } catch {
      falhou();
      return;
    }
    if (!raiz.isConnected) return;
    const restaurar = estado === document.activeElement;
    montar(raiz, AT, dados, falhou);
    if (restaurar) raiz.querySelector(".pi__abrir-pistas")?.focus({ preventScroll: true });
  }

  function montar(raiz, AT, dados, falhou) {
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
      // por omissão, partitura e tablatura juntas (nas pistas que a têm)
      modo: umDe(params.get("modo") || prefs.modo, MODOS, MODO_OMISSAO),
      ouvir: umDe(params.get("ouvir"), OUVIR, params.has("solo") || params.has("mudo") ? "manual" : "tudo"),
      solo: new Set(lista(params.get("solo"))),
      mudo: new Set(lista(params.get("mudo"))),
      volume: new Map(lista(params.get("vol")).map((v) => v.split(":")).map(([s, n]) => [s, entre(Number(n) || 0, 0, 100)])),
      vel: entre(Math.round(Number(params.get("vel")) || 100), VEL_MIN, VEL_MAX),
      tom: entre(Math.round(Number(params.get("tom")) || 0), -TOM_MAX, TOM_MAX),
      trecho: trechoPedido ? { de: Number(trechoPedido[1]), ate: Number(trechoPedido[2]) } : null,
      repetir: Boolean(trechoPedido) || params.get("repetir") === "1",
      metronomo: params.get("metro") === "1",
      contagem: params.get("contagem") === "1",
      disposicao: umDe(prefs.disposicao, DISPOSICOES, "pagina"),
      zoom: entre(Number(prefs.zoom) || (window.innerWidth < 600 ? 80 : 100), 50, 160),
      pistasFechadas: Boolean(prefs.pistasFechadas), // no computador: o painel do lado recolhido
      parte: "pistas", // no telemóvel: o que a gaveta mostra
      gaveta: false, // no telemóvel: a gaveta está aberta?
      foco: false,
    };
    // O modo que fica guardado é o que a pessoa escolheu aqui, não o de uma ligação
    // que abriu: sem isto, mudar o tamanho gravava o modo da ligação por cima do dela.
    let modoEscolhido = umDe(prefs.modo, MODOS, undefined);
    const guardarPrefs = () =>
      gravar(
        "tum-partitura",
        JSON.stringify({
          modo: modoEscolhido,
          disposicao: st.disposicao,
          zoom: st.zoom,
          pistasFechadas: st.pistasFechadas,
        })
      );
    let pistas = [];
    let api = null;
    let bpm = 0; // andamento escrito na partitura
    let tomOriginal = null; // { armacao, menor } da partitura, para dizer o tom
    let aTocar = false;
    let compassos = 0;
    const comApi = (f) => (...args) => api && f(...args);

    // --------------------------------------------------------------- esqueleto
    const estado = el("p", { class: "pi__estado", role: "status", texto: "A carregar o leitor…" });
    const idPainel = `pi-painel-${numero}`;

    // Pistas: o misturador, ao lado
    const ouvirGrupo = segmentos("pi__ouvir", "Ouvir", OUVIR, (v) => {
      st.ouvir = v;
      aplicarSom();
    });
    const misturaNota = el("p", { class: "pi__nota", hidden: true, texto: "Mistura feita à mão (S e M)." });
    const listaPistas = el("ul", { class: "pi__lista", "aria-label": "Pistas" });
    const verTodas = botao("pi__ver-todas", { texto: "Ver todas as pistas" });
    const secPistas = el(
      "section",
      { class: "pi__seccao", "data-parte": "pistas" },
      campo("Ouvir", ouvirGrupo, misturaNota),
      el("p", { class: "pi__nota", texto: "O olho junta a pista à vista; o nome mostra só essa. S: só esta. M: sem esta." }),
      listaPistas,
      verTodas,
      el(
        "p",
        { class: "pi__nota pi__teclas" },
        "Teclado: espaço toca e pára; ← → saltam um compasso; + − mudam a velocidade; R repete; M metrónomo; T troca partitura e tablatura; P esconde as pistas; F ecrã inteiro."
      )
    );

    // Estudar: numa barra por cima (no telemóvel, numa gaveta)
    const velCursor = el("input", { type: "range", class: "pi__vel-cursor", min: VEL_MIN, max: VEL_MAX, step: 5, "aria-label": "Velocidade" });
    const velTexto = el("output", { class: "pi__vel-texto" });
    const velAtalhos = el("div", { class: "pi__atalhos-vel" });
    [50, 75, 100].forEach((v) => {
      const b = botao("pb--pequeno", { texto: `${v}%`, "data-vel": v, "aria-pressed": "false" });
      b.addEventListener("click", () => mudarVelocidade(v));
      velAtalhos.append(b);
    });
    const tomMenos = botao("pb--icone", { icone: "menos", rotulo: "Meio tom abaixo" });
    const tomValor = botao("pi__tom-valor", { texto: "Original", rotulo: "Voltar ao tom original" });
    const tomMais = botao("pb--icone", { icone: "mais", rotulo: "Meio tom acima" });
    const tomNota = el("p", { class: "pi__nota", hidden: true });
    const trechoDe = el("input", { type: "number", class: "pi__compasso-campo", min: 1, inputmode: "numeric", "aria-label": "Do compasso" });
    const trechoAte = el("input", { type: "number", class: "pi__compasso-campo", min: 1, inputmode: "numeric", "aria-label": "Ao compasso" });
    const trechoLimpar = botao("pb--icone pb--fantasma pi__trecho-limpar", { icone: "fechar", rotulo: "Limpar o trecho", disabled: true });
    const interruptor = (classe, ic, texto, rotulo) => botao(`pi__interruptor ${classe}`, { icone: ic, texto, rotulo, "aria-pressed": "false" });
    const repetirP = interruptor("pi__repetir", "repetir", "Repetir");
    const metronomoP = interruptor("pi__metronomo", "metronomo", "Metrónomo");
    const contagemP = interruptor("pi__contagem", "contagem", "Contagem", "Contagem de entrada");
    const campoTrecho = campo(
      "Trecho a repetir",
      el(
        "div",
        { class: "pi__trecho" },
        el("label", {}, "Do compasso ", trechoDe),
        el("label", {}, "ao ", trechoAte),
        trechoLimpar
      ),
      el("p", { class: "pi__nota", texto: "Também podes arrastar sobre a partitura para escolher o trecho." })
    );
    campoTrecho.classList.add("pi__campo--trecho");
    const secEstudar = el(
      "section",
      { class: "pi__seccao", "data-parte": "estudar", role: "group", "aria-label": "Estudar" },
      campo("Velocidade", el("div", { class: "pi__vel-linha" }, velCursor, velTexto), velAtalhos),
      campo("Tom", el("div", { class: "pi__tom", role: "group", "aria-label": "Tom" }, tomMenos, tomValor, tomMais), tomNota),
      campoTrecho,
      el("div", { class: "pi__interruptores" }, repetirP, metronomoP, contagemP)
    );

    // Vista: noutra barra por cima (no telemóvel, numa gaveta)
    const modoGrupo = segmentos("pi__modo", "Cordas em", MODOS, (v) => {
      st.modo = v;
      modoEscolhido = v;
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
    const imprimir = botao("pi__accao", { icone: "imprimir", texto: "Imprimir", rotulo: "Imprimir o que está à vista" });
    const descarregar = el(
      "a",
      { class: "pb pi__accao", href: url, download: true },
      icone("descarregar"),
      el("span", { class: "pb__texto", texto: "Descarregar" })
    );
    descarregar.title = "Descarregar a partitura";
    const secVista = el(
      "section",
      { class: "pi__seccao", "data-parte": "vista", role: "group", "aria-label": "Vista" },
      campo("Cordas em", modoGrupo, modoNota),
      campo("Disposição", disposicaoGrupo),
      campo("Tamanho", el("div", { class: "pi__passo" }, zoomMenos, zoomTexto, zoomMais)),
      el("div", { class: "pi__accoes" }, imprimir, descarregar)
    );

    // Os botões que abrem cada parte. No computador só se vê o das pistas, que
    // esconde e mostra o painel do lado; no telemóvel os três, cada um com a sua gaveta.
    const abrir = el("div", { class: "pi__abrir", role: "group", "aria-label": "Pistas e opções" });
    PARTES.forEach(([parte, nome, ic]) => {
      const b = botao(`pi__abrir-${parte}`, { icone: ic, texto: nome, "data-parte": parte, "aria-expanded": "false", "aria-controls": idPainel });
      b.addEventListener("click", () => abrirParte(parte));
      abrir.append(b);
    });
    const tituloPainel = el("h2", { class: "pi__painel-titulo", texto: "Pistas" });
    const fecharPainel = botao("pb--icone pb--fantasma pi__fechar", { icone: "fechar", rotulo: "Esconder as pistas" });
    const painel = el(
      "aside",
      { class: "pi__painel", id: idPainel, "aria-label": "Pistas" },
      el("div", { class: "pi__painel-topo" }, tituloPainel, fecharPainel),
      secPistas
    );
    // em ecrã inteiro o título (e o botão que lá está) fica para trás ao deslizar
    const sairFoco = botao("pb--icone pi__sair-foco", { icone: "focoSair", rotulo: "Sair do ecrã inteiro" });
    const barras = el("div", { class: "pi__barras" }, abrir, sairFoco, secEstudar, secVista);
    // Os caracteres da fonte musical nos SVG não têm leitura isolada.
    // A descrição acompanha as pistas visíveis, sem ocultar os controlos.
    const alvo = el("div", { class: "pi__at", "aria-hidden": "true" });
    const folha = el("div", { class: "pi__folha", role: "img", "aria-label": "Partitura" }, alvo);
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
    const barra = el(
      "div",
      { class: "pi__barra", role: "toolbar", "aria-label": "Leitor" },
      el("div", { class: "pi__transporte" }, inicio, tocar, compassoTexto),
      el("div", { class: "pi__linha-tempo" }, agora, posicao, fim),
      el("div", { class: "pi__tempo", role: "group", "aria-label": "Velocidade" }, velMenos, velValor, velMais),
      el("div", { class: "pi__alternar" }, repetirB, metronomoB, contagemB)
    );
    raiz.append(barras, estado, corpo, barra);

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

    // o mesmo ponto em que o tema passa do menu lateral para o de hambúrguer (extra.css)
    const ecraEstreito = window.matchMedia("(max-width: 76.24em)");
    const estreito = () => ecraEstreito.matches;
    // A gaveta do telemóvel: abre numa parte, ou fecha.
    let origemPainel;
    const mostrarPainel = (sim, parte, origem) => {
      if (parte) st.parte = parte;
      st.gaveta = sim;
      pintar();
      if (sim) {
        origemPainel = origem || abrir.querySelector(`[data-parte="${st.parte}"]`);
        painel.scrollTop = 0;
        fecharPainel.focus({ preventScroll: true });
      } else {
        origemPainel?.focus();
      }
    };
    painel.addEventListener("keydown", (e) => {
      if (!st.gaveta) return;
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        mostrarPainel(false);
      } else if (e.key === "Tab") {
        const botoes = [...painel.querySelectorAll("button:enabled, input:enabled, select:enabled, a[href]")]
          .filter(b => b.offsetWidth);
        const ultimo = botoes.at(-1);
        if (document.activeElement === (e.shiftKey ? fecharPainel : ultimo)) {
          e.preventDefault();
          (e.shiftKey ? ultimo : fecharPainel).focus();
        }
      }
    });
    function abrirParte(parte) {
      if (!estreito()) {
        // no computador o botão das pistas recolhe e mostra o painel do lado
        st.pistasFechadas = !st.pistasFechadas;
        guardarPrefs();
        if (st.pistasFechadas && painel.contains(document.activeElement)) abrir.querySelector(".pi__abrir-pistas").focus();
        return pintar();
      }
      mostrarPainel(!(st.gaveta && st.parte === parte), parte);
    }
    fecharPainel.addEventListener("click", () => {
      if (estreito()) return mostrarPainel(false);
      abrirParte("pistas");
    });
    // Estudar e Vista: no computador são barras por cima; no telemóvel vão para a gaveta.
    const arrumar = () => {
      (estreito() ? painel : barras).append(secEstudar, secVista);
      if (!estreito()) st.gaveta = false;
      pintar();
    };
    ecraEstreito.addEventListener("change", arrumar);

    // ------------------------------------------------------- do estado ao ecrã
    const caladas = () => {
      // quais pistas não se ouvem, com a maneira de ouvir escolhida
      const solo = st.ouvir === "so" ? st.ver : st.ouvir === "manual" ? st.solo : new Set();
      const mudo = st.ouvir === "sem" ? st.ver : st.ouvir === "manual" ? st.mudo : new Set();
      return { solo, mudo };
    };
    function pintar() {
      const { solo, mudo } = caladas();
      // o que está aberto: no computador, o painel das pistas; no telemóvel, uma gaveta
      const largo = !estreito();
      raiz.classList.toggle("pi--painel-aberto", !largo && st.gaveta);
      raiz.classList.toggle("pi--sem-pistas", largo && st.pistasFechadas);
      [secPistas, secEstudar, secVista].forEach((s) => (s.hidden = !largo && s.dataset.parte !== st.parte));
      tituloPainel.textContent = largo ? "Pistas" : PARTES.find(([p]) => p === st.parte)[1];
      painel.setAttribute("aria-label", tituloPainel.textContent);
      const rotuloFechar = largo ? "Esconder as pistas" : "Fechar";
      fecharPainel.title = rotuloFechar;
      fecharPainel.setAttribute("aria-label", rotuloFechar);
      abrir.querySelectorAll("button").forEach((b) => {
        const aberta = largo ? b.dataset.parte === "pistas" && !st.pistasFechadas : st.gaveta && b.dataset.parte === st.parte;
        b.setAttribute("aria-expanded", aberta ? "true" : "false");
      });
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
      // estudar
      velCursor.value = st.vel;
      velCursor.setAttribute("aria-valuetext", `${st.vel}%`);
      const andamento = bpm ? ` (${Math.round((bpm * st.vel) / 100)} bpm)` : "";
      velTexto.textContent = `${st.vel}%${andamento}`;
      velValor.querySelector(".pb__texto").textContent = `${st.vel}%`;
      velValor.setAttribute("aria-label", `${st.vel}%, velocidade`);
      velValor.classList.toggle("pi__vel-valor--mudada", st.vel !== 100);
      velAtalhos.querySelectorAll("button").forEach((b) => premido(b, Number(b.dataset.vel) === st.vel));
      velMenos.disabled = st.vel <= VEL_MIN;
      velMais.disabled = st.vel >= VEL_MAX;
      tomValor.querySelector(".pb__texto").textContent = st.tom ? `${st.tom > 0 ? "+" : "−"}${Math.abs(st.tom)}` : "Original";
      tomValor.setAttribute("aria-label", `${tomValor.textContent}, voltar ao tom original`);
      tomValor.classList.toggle("pi__tom-valor--mudado", st.tom !== 0);
      tomValor.disabled = st.tom === 0;
      tomMenos.disabled = st.tom <= -TOM_MAX;
      tomMais.disabled = st.tom >= TOM_MAX;
      tomNota.hidden = !st.tom || !tomOriginal;
      if (tomOriginal) {
        const de = nomeDoTom(tomOriginal.armacao);
        const para = nomeDoTom(transporArmacao(tomOriginal.armacao, st.tom));
        const tabs = pistas.some((p) => p.tab && st.ver.has(p.slug)) && st.modo !== "partitura";
        tomNota.textContent = `Agora em ${para} (original: ${de}).` + (tabs ? " A tablatura fica com os trastes do original." : "");
        // no computador as notas não cabem na barra: fica a dica no valor
        tomValor.title = st.tom ? `${tomNota.textContent} Toca para voltar ao original.` : "Tom original";
      }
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
      zoomTexto.setAttribute("aria-label", `${st.zoom}%, voltar ao tamanho normal`);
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
      const visiveis = pistas.filter((p) => st.ver.has(p.slug));
      const titulo = raiz.dataset.titulo || document.title;
      const duracao = compassos === 1 ? "1 compasso" : `${compassos} compassos`;
      folha.setAttribute("aria-label", `Partitura de ${titulo}, ${duracao}. ${visiveis.map(p => p.nome).join(", ")}.`);
      visiveis.forEach((p) => {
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

    /*
     * Tom: as notas desenhadas, a armação de clave e os nomes dos acordes mudam
     * na partitura (o modelo do alphaTab guarda o original, que se repõe a 0); o
     * som muda no sintetizador. A tablatura fica com os trastes do original, e os
     * diagramas de acordes escondem-se (as posições dos dedos já não servem).
     * Depois disto é preciso voltar a desenhar.
     */
    const originais = new Map(); // pauta -> o que se muda, como veio na partitura
    const guardarOriginais = (score) => {
      originais.clear();
      tomOriginal = null;
      score.tracks.forEach((t) =>
        t.staves.forEach((pauta) => {
          if (pauta.isPercussion) return;
          const acordes = new Map();
          if (pauta.chords) pauta.chords.forEach((c, id) => acordes.set(id, { nome: c.name, diagrama: c.showDiagram }));
          // Há quem escreva os acordes como "letra" da pauta (Em, Am, B7): se toda a
          // letra da pauta são nomes de acordes, mudam com o tom. Letra a sério
          // (com palavras como "E" ou "A" pelo meio) não se toca.
          const silabas = [];
          pauta.bars.forEach((b) =>
            b.voices.forEach((v) =>
              v.beats.forEach((bt) => (bt.lyrics || []).forEach((l, i) => l && l.trim() && silabas.push({ bt, i, nome: l.trim() })))
            )
          );
          const letraDeAcordes = silabas.length > 0 && silabas.every((x) => SO_ACORDE.test(x.nome)) ? silabas : [];
          originais.set(pauta, {
            mostrar: pauta.displayTranspositionPitch,
            armacoes: pauta.bars.map((b) => b.keySignature),
            acordes,
            letraDeAcordes,
          });
          if (!tomOriginal && pauta.bars.length) tomOriginal = { armacao: pauta.bars[0].keySignature };
        })
      );
    };
    const somDoTom = comApi(() => {
      if (api.score) api.changeTrackTranspositionPitch(api.score.tracks, st.tom);
    });
    const desenhoDoTom = () => {
      const s = st.tom;
      originais.forEach((o, pauta) => {
        pauta.displayTranspositionPitch = o.mostrar - s;
        pauta.bars.forEach((b, i) => (b.keySignature = transporArmacao(o.armacoes[i], s)));
        const bemois = transporArmacao(o.armacoes[0] || 0, s) < 0;
        if (pauta.chords) pauta.chords.forEach((c, id) => {
          const a = o.acordes.get(id);
          if (!a) return;
          c.name = transporAcorde(a.nome, s, bemois);
          c.showDiagram = s ? false : a.diagrama;
        });
        o.letraDeAcordes.forEach((x) => (x.bt.lyrics[x.i] = transporAcorde(x.nome, s, bemois)));
      });
    };
    const mudarTom = comApi((s) => {
      st.tom = entre(s, -TOM_MAX, TOM_MAX);
      desenhoDoTom();
      somDoTom();
      estado.textContent = "A desenhar…";
      api.render();
      pintar();
    });

    /*
     * A página acompanha o cursor enquanto toca. Não se usa o deslize do alphaTab:
     * ele conta que a partitura começa no topo do que desliza, e aqui há o
     * cabeçalho do site, as barras de cima e a de baixo por cima dela (os sistemas
     * ficavam meio escondidos atrás da barra de baixo). Mede-se o que se vê.
     * Só se mexe quando o cursor muda de sítio (de sistema, ou de compasso em
     * linha) e ficou fora da vista, para não lutar com quem desliza à mão.
     */
    let ultimoSitio = "";
    const suave = () => (window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth");
    const acompanhar = () => {
      const cursor = alvo.querySelector(".at-cursor-bar");
      const c = cursor && cursor.getBoundingClientRect();
      if (!c || !c.width || !c.height) return;
      if (st.disposicao === "linha") {
        const f = folha.getBoundingClientRect();
        const sitio = `x${Math.round(c.left - f.left + folha.scrollLeft)}`;
        if (sitio === ultimoSitio) return;
        ultimoSitio = sitio;
        if (c.right > f.right - 8 || c.left < f.left + 8) folha.scrollTo({ left: folha.scrollLeft + c.left - f.left - 24, behavior: suave() });
        return;
      }
      const cima = barras.getBoundingClientRect().bottom;
      const baixo = barra.getBoundingClientRect().top;
      const sitio = `y${Math.round(c.top + window.scrollY)}`;
      if (sitio === ultimoSitio) return;
      ultimoSitio = sitio;
      if (c.bottom > baixo - 8 || c.top < cima + 8) window.scrollTo({ top: window.scrollY + c.top - cima - 16, behavior: suave() });
    };

    const aplicarDisposicao = comApi((desenhar = true) => {
      const linha = st.disposicao === "linha";
      api.settings.display.layoutMode = linha ? AT.LayoutMode.Horizontal : AT.LayoutMode.Page;
      api.settings.display.scale = st.zoom / 100;
      api.updateSettings();
      ultimoSitio = "";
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
      medir();
      pintar();
    };

    // ------------------------------------------------------------- comandos
    verTodas.addEventListener("click", () => {
      pistas.forEach((p) => st.ver.add(p.slug));
      aplicarVista();
    });
    velCursor.addEventListener("input", () => mudarVelocidade(Number(velCursor.value)));
    tomMenos.addEventListener("click", () => mudarTom(st.tom - 1));
    tomMais.addEventListener("click", () => mudarTom(st.tom + 1));
    tomValor.addEventListener("click", () => mudarTom(0));
    velMenos.addEventListener("click", () => mudarVelocidade(st.vel - 5));
    velMais.addEventListener("click", () => mudarVelocidade(st.vel + 5));
    velValor.addEventListener("click", () => {
      // no telemóvel não há − e + na barra: o valor abre a gaveta Estudar, com o cursor
      if (!estreito()) return mudarVelocidade(100);
      mostrarPainel(true, "estudar", velValor);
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
    sairFoco.addEventListener("click", () => focar(false));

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

    // As barras de cima mudam de altura (quebram de linha): o painel do lado e o
    // acompanhar do cursor contam com ela.
    // O cabeçalho do site também: em ecrãs largos traz os separadores do site agarrados.
    const cabecalhoDoSite = document.querySelector(".md-header");
    const medir = () => {
      raiz.style.setProperty("--pi-topo", `${st.foco || !cabecalhoDoSite ? 0 : cabecalhoDoSite.offsetHeight}px`);
      raiz.style.setProperty("--pi-barras", `${barras.offsetHeight}px`);
    };
    const medidor = new ResizeObserver(medir);
    medidor.observe(barras);
    if (cabecalhoDoSite) medidor.observe(cabecalhoDoSite);
    arrumar();

    // ---------------------------------------------------------------- alphaTab
    estado.textContent = "A carregar a partitura…";
    api = new AT.AlphaTabApi(alvo, {
      core: { fontDirectory: `${BASE}font/`, scriptFile: `${BASE}alphaTab.min.js`, tracks: [0] },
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
        // quem acompanha o cursor é o acompanhar(), mais acima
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
        pistas: () => abrirParte("pistas"),
        modo: () => {
          // partitura -> tablatura -> as duas, se alguma pista à vista tiver tablatura
          if (!pistas.some((p) => p.tab && st.ver.has(p.slug))) return;
          const i = MODOS.findIndex(([m]) => m === st.modo);
          st.modo = modoEscolhido = MODOS[(i + 1) % MODOS.length][0];
          guardarPrefs();
          aplicarVista();
        },
        foco: () => focar(!st.foco),
        sairDoFoco: () => st.foco && focar(false),
      },
      limpar: () => {
        ecraEstreito.removeEventListener("change", arrumar);
        medidor.disconnect();
      },
    };
    instancias.push(instancia);
    function erroDeLeitura() {
      if (api.score) {
        estado.textContent = "Não foi possível concluir a operação no leitor.";
        return;
      }
      if (!instancias.includes(instancia)) return;
      if (st.foco) focar(false);
      accoes.remove();
      desmontar(instancia);
      falhou();
    }
    api.error.on(erroDeLeitura);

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
      guardarOriginais(score);
      if (st.tom) desenhoDoTom(); // o tom da ligação
      aplicarVista();
      // Também aqui, e não só em playerReady: os sons podem chegar antes da partitura,
      // e sem isto a tablatura gémea soava por cima da pauta.
      aplicarSom();
      aplicarEstudo();
    });

    let trechoPorAplicar = Boolean(st.trecho);
    api.postRenderFinished.on(() => {
      estado.textContent = api.isReadyForPlayback ? "" : "A carregar os sons…";
      somDoTom();
      // um desenho novo apaga o realce do trecho
      if (st.trecho) realcarTrecho(trechoPorAplicar && api.isReadyForPlayback);
    });
    api.soundFontLoad.on((e) => {
      if (!e.total || api.isReadyForPlayback) return;
      // A percentagem muda muitas vezes por segundo. Anunciar só a operação.
      let progresso = estado.querySelector("span");
      if (!progresso) {
        progresso = el("span", { "aria-hidden": "true" });
        estado.replaceChildren("A carregar os sons… ", progresso);
      }
      progresso.textContent = `${Math.round((e.loaded / e.total) * 100)}%`;
    });
    // O sintetizador esquece a transposição de cada canal quando recebe a música
    // (ou volta ao início): repõe-se ao ficar pronto, depois de cada desenho e ao
    // começar a tocar. Não se usa o evento midiLoaded: no alphaTab 1.8.4, com o
    // sintetizador num worker, ler o MIDI carregado entra num ciclo sem fim.
    api.playerReady.on(() => {
      [inicio, tocar, posicao].forEach((b) => (b.disabled = false));
      estado.textContent = "";
      aplicarSom();
      aplicarEstudo();
      somDoTom();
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
      aTocar = e.state === 1;
      if (aTocar) {
        ultimoSitio = ""; // ao começar, traz o cursor para a vista
        somDoTom();
      }
      mudarIcone(tocar, aTocar ? "pausa" : "tocar");
      tocar.querySelector(".pb__texto").textContent = aTocar ? "Pausa" : "Tocar";
      tocar.classList.toggle("pi__tocar--a-tocar", aTocar);
    });
    let aArrastar = false;
    const mostrarTempo = ms => {
      agora.textContent = tempo(ms);
      posicao.setAttribute("aria-valuetext", `${agora.textContent} de ${fim.textContent}`);
    };
    api.playerPositionChanged.on((e) => {
      fim.textContent = tempo(e.endTime);
      posicao.max = Math.max(1, Math.round(e.endTime));
      if (!aArrastar) {
        mostrarTempo(e.currentTime);
        posicao.value = Math.round(e.currentTime);
      }
      const c = compassoDoTick(e.currentTick);
      compassoTexto.textContent = c ? `Compasso ${c} de ${compassos}` : "";
      if (aTocar) acompanhar();
    });
    posicao.addEventListener("input", () => {
      aArrastar = true;
      mostrarTempo(Number(posicao.value));
    });
    posicao.addEventListener("change", () => {
      api.timePosition = Number(posicao.value);
      aArrastar = false;
    });

    tocar.addEventListener("click", () => api.playPause());
    inicio.addEventListener("click", () => api.stop());

    partilhar.addEventListener("click", async () => {
      const u = new URL(location.href);
      for (const k of [...u.searchParams.keys()]) {
        if (k !== "actuacao" && k !== "ordem") u.searchParams.delete(k);
      }
      const p = u.searchParams;
      p.set("ver", st.ver.size === pistas.length && pistas.length > 1 ? "todos" : [...st.ver].join(","));
      if (st.modo !== MODO_OMISSAO) p.set("modo", st.modo);
      if (st.ouvir === "so" || st.ouvir === "sem") p.set("ouvir", st.ouvir);
      if (st.ouvir === "manual") {
        if (st.solo.size) p.set("solo", [...st.solo].join(","));
        if (st.mudo.size) p.set("mudo", [...st.mudo].join(","));
      }
      if (st.volume.size) p.set("vol", [...st.volume].map(([s, v]) => `${s}:${v}`).join(","));
      if (st.vel !== 100) p.set("vel", st.vel);
      if (st.tom) p.set("tom", st.tom);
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

    // Com tudo à escuta, a partitura entra (já corrigida, se for do Sibelius).
    try { api.load(dados); } catch { erroDeLeitura(); }
  }

  // ------------------------------------------------------------------- teclado
  const instancias = [];
  const actual = () => instancias.find((i) => i.raiz.isConnected);
  document.addEventListener("keydown", (e) => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
    const onde = e.target instanceof Element ? e.target : document.body;
    if (onde.closest("input, select, textarea, [contenteditable], header, .md-sidebar, summary")) return;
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
    else if (e.key === "t" || e.key === "T") c.modo();
    else if (e.key === "p" || e.key === "P") c.pistas();
    else if (e.key === "f" || e.key === "F") c.foco();
    else if (e.key === "Escape" && document.body.classList.contains("pi-foco")) c.sairDoFoco();
    else return;
    e.preventDefault();
  });
  // Sair do ecrã inteiro com Esc (ou pelo browser) repõe o cabeçalho do site.
  document.addEventListener("fullscreenchange", () => {
    const i = actual();
    if (!document.fullscreenElement && i) i.comandos.sairDoFoco();
  });

  // Ao mudar de página (navegação instantânea), o leitor da página anterior pára.
  function desmontar(instancia) {
    instancias.splice(instancias.indexOf(instancia), 1);
    instancia.limpar();
    try { instancia.api.destroy(); } catch { /* já estava desligado */ }
  }

  function preparar() {
    for (const instancia of [...instancias]) {
      if (!instancia.raiz.isConnected) desmontar(instancia);
    }
    if (!actual()) document.body.classList.remove("pi-foco");
    if (!BASE) return;
    document.querySelectorAll(".partitura-interactiva:not([data-ligado])").forEach((raiz) => {
      raiz.dataset.ligado = "1";
      abrirPartitura(raiz);
    });
  }

  if (typeof document$ !== "undefined") document$.subscribe(preparar);
  else document.addEventListener("DOMContentLoaded", preparar);
})();
