/*
 * Interacções da biblioteca de material:
 *  - escolha de instrumento na página de uma música (fica guardada);
 *  - filtro do índice de músicas, enquanto se escreve.
 */
(() => {
  // Pasta das imagens dos vídeos, relativa a este ficheiro (funciona em
  // qualquer sub-caminho em que o site esteja publicado).
  if (!window.__capasVideos && document.currentScript) {
    window.__capasVideos = new URL("../images/videos/", document.currentScript.src).href;
  }
  if (window.__bibliotecaIniciada) return;
  window.__bibliotecaIniciada = true;

  const CHAVE = "tum-instrumento";
  const CHAVE_NOME = "tum-instrumento-nome";
  const ler = (chave = CHAVE) => {
    try {
      return localStorage.getItem(chave) || "";
    } catch (e) {
      return "";
    }
  };
  // O instrumento que a pessoa toca (ou o naipe das vozes) e o nome que se
  // mostra. Escolhe-se nas configurações do cabeçalho; nas músicas vem
  // escolhido o material dele.
  const guardar = (valor, nome) => {
    try {
      if (valor) localStorage.setItem(CHAVE, valor);
      else localStorage.removeItem(CHAVE);
      if (valor && nome) localStorage.setItem(CHAVE_NOME, nome);
      else localStorage.removeItem(CHAVE_NOME);
    } catch (e) {
      /* sem armazenamento (modo privado): não fica guardado */
    }
  };
  // A âncora do endereço (#tablatura, #original...), já descodificada. Um
  // endereço mal escrito (#%E0%A4%A) dá "" em vez de partir o resto da página.
  const ancoraDoEndereco = () => {
    try {
      return decodeURIComponent(location.hash.slice(1));
    } catch (e) {
      return "";
    }
  };

  // Quem toca cajón ou pandeireta cai na percussão, se a música não tiver o seu.
  const PERCUSSAO = ["percussao", "cajon", "pandeiretas"];

  // "O instrumento que tocas": a escolha que fica guardada.
  function meuInstrumento(el) {
    const escolha = el.querySelector("select");
    const nota = el.querySelector(".meu-instrumento__nota");
    if (!escolha) return;
    escolha.value = ler();
    if (escolha.value !== ler()) escolha.value = ""; // guardado de uma versão antiga
    // com um instrumento escolhido, a caixa fica marcada (extra.css)
    const marcar = () => el.classList.toggle("meu-instrumento--escolhido", !!escolha.value);
    marcar();
    escolha.addEventListener("change", () => {
      const opcao = escolha.selectedOptions[0];
      guardar(escolha.value, opcao ? opcao.textContent : "");
      marcar();
      document.querySelectorAll(".naipe__meu").forEach((marca) => marca.remove());
      document.querySelectorAll(".escolha-instrumento, .lista-musicas").forEach((grupo) => grupo.dispatchEvent(new Event("instrumento")));
      soAsVozes();
      accaoDoNaipe();
      paginaInicialPessoal();
      if (nota) {
        nota.textContent = escolha.value
          ? `Guardado: nas músicas vem escolhido ${opcao.textContent}.`
          : "Sem instrumento: nas músicas vem escolhido o primeiro.";
      }
    });
  }

  // Uma ligação para um painel inteiro (#guias-acordeao) mostra-o a partir dos
  // botões dos instrumentos, para se ver qual ficou escolhido; uma ligação para
  // dentro do painel (um naipe, #tablatura) vai direita ao sítio.
  const destinoDaAncora = (alvo) =>
    (alvo?.matches(".por-instrumento") &&
      alvo.parentElement.querySelector(".escolha-instrumento")) ||
    alvo;

  // Página da música, "Por instrumento": um painel por instrumento (ou naipe)
  // e só um à vista. Vem escolhido o que a pessoa toca; trocar aqui vale só
  // para esta visita (a escolha guardada muda em "O instrumento que tocas").
  function escolhaDeInstrumento(grupo) {
    const botoes = [...grupo.querySelectorAll("button")];
    const paineis = [...grupo.parentElement.querySelectorAll(".por-instrumento")];
    const chaves = botoes.map((b) => b.dataset.instrumento);
    let meu = ler();
    let nomeMeu = ler(CHAVE_NOME);

    // O pedido; senão o mesmo instrumento (outro naipe das vozes, outra
    // percussão); senão o primeiro.
    const escolher = (pedido) =>
      chaves.find((c) => c === pedido) ||
      (pedido && chaves.find((c) => c.split("-")[0] === pedido.split("-")[0])) ||
      (PERCUSSAO.includes(pedido) && chaves.find((c) => PERCUSSAO.includes(c))) ||
      chaves[0];

    const nota = document.createElement("p");
    nota.className = "escolha-instrumento__aviso";
    grupo.after(nota);
    const actualizarPreferencia = () => {
      meu = ler();
      nomeMeu = ler(CHAVE_NOME);
      const meuBotao = meu.startsWith("vozes-") ? "vozes" : meu;
      botoes.forEach((b) => {
        const escolhido = !!meu && b.dataset.instrumento === meuBotao;
        b.classList.toggle("escolha-instrumento__meu", escolhido);
        if (escolhido) b.title = meu.startsWith("vozes-") ? "O teu naipe está aqui" : "O instrumento que tocas";
        else b.removeAttribute("title");
      });
      const temOMeu = !meu || chaves.includes(meu) || Boolean(marcarONaipe(meu));
      nota.textContent = !temOMeu && nomeMeu ? `Esta música não tem material de ${nomeMeu}.` : "";
      nota.hidden = !nota.textContent;
    };
    actualizarPreferencia();

    const aplicar = (instrumento) => {
      const activo = escolher(instrumento);
      botoes.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.instrumento === activo)));
      paineis.forEach((p) => {
        p.hidden = p.dataset.instrumento !== activo;
      });
      return activo;
    };

    // Uma ligação para dentro de um painel (#guias-bandolim da página
    // Instrumentos, #percussao, #tablatura) abre esse painel e leva até lá.
    const daLigacao = () => {
      const id = ancoraDoEndereco();
      const alvo = id ? document.getElementById(id) : null;
      const painel = alvo?.closest(".por-instrumento");
      if (!painel) return false;
      aplicar(painel.dataset.instrumento);
      destinoDaAncora(alvo).scrollIntoView({ block: "start" });
      return true;
    };

    grupo.addEventListener("instrumento", () => {
      actualizarPreferencia();
      aplicar(meu);
    });
    botoes.forEach((b) => b.addEventListener("click", () => aplicar(b.dataset.instrumento)));
    window.addEventListener("hashchange", daLigacao);
    if (!daLigacao()) aplicar(meu);
  }

  // O naipe de quem canta (escolhido em "O instrumento que tocas"), marcado
  // "· o teu" a seguir ao nome, antes do "¶" do título. Devolve o título.
  function marcarONaipe(meu) {
    const naipe = meu.startsWith("vozes-") ? document.getElementById(`guias-${meu}`) : null;
    if (naipe && !naipe.querySelector(".naipe__meu")) {
      const marca = document.createElement("span");
      marca.className = "naipe__meu";
      marca.textContent = " · o teu";
      naipe.firstChild ? naipe.firstChild.after(marca) : naipe.append(marca);
    }
    return naipe;
  }

  // Página da música só com vozes: não há botões para escolher, mas o naipe
  // da pessoa é marcado, como quando há botões. A página não desce sozinha até
  // ele: abre no cabeçalho, e a acção do naipe na barra de acções leva lá.
  function soAsVozes() {
    marcarONaipe(ler());
  }

  // Página Instrumentos: ao abrir um instrumento, quem ainda não o tem
  // guardado pode guardá-lo ali mesmo (as músicas passam a abrir com o
  // material dele). Usa a escolha do cimo da página, que guarda e avisa.
  function ofertaDoInstrumento(det) {
    const escolha = document.getElementById("meu-instrumento-escolha");
    const chave = det.dataset.instrumento;
    if (!escolha || !chave) return;
    const opcoes = [...escolha.options].filter((o) =>
      chave === "vozes" ? o.value.startsWith("vozes-") : o.value === chave,
    );
    if (!opcoes.length) return;
    const caixa = document.createElement("p");
    caixa.className = "instrumento__guardar";
    const mostrar = () => {
      const meu = ler();
      caixa.hidden = opcoes.some((o) => o.value === meu);
    };
    caixa.append(chave === "vozes" ? "Cantas num destes naipes? " : "");
    opcoes.forEach((o) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent =
        chave === "vozes"
          ? o.textContent
          : chave === "estandartes"
            ? "Levo o estandarte"
            : `Toco ${o.textContent.toLowerCase()}`;
      b.addEventListener("click", () => {
        escolha.value = o.value;
        escolha.dispatchEvent(new Event("change"));
        caixa.textContent = `Guardado: nas músicas vem escolhido ${o.textContent}.`;
        caixa.hidden = false;
      });
      caixa.append(b, " ");
    });
    caixa.setAttribute("role", "status");
    det.querySelector("summary").after(caixa);
    escolha.addEventListener("change", mostrar);
    mostrar();
  }

  // Filtro da lista dos festivais: procura sem ligar a acentos e botões por
  // década (com a descrição de cada um, quando a tem).
  function filtroDosFestivais(filtro) {
    const campo = filtro.querySelector(".filtro-musicas__texto");
    const vazio = filtro.querySelector(".filtro-musicas__vazio");
    const descricao = filtro.querySelector(".filtro-musicas__descricao");
    const botoes = [...filtro.querySelectorAll(".filtro-musicas__estados button")];
    const ambito = filtro.parentElement;
    const itens = [...ambito.querySelectorAll("[data-procura]")];
    if (!campo || !itens.length) return;
    const tabela = ambito.querySelector("table.indice-festivais, .lista-festivais");
    let estado = "";

    const aplicar = () => {
      const termos = paraProcura(campo.value).split(" ").filter(Boolean);
      itens.forEach((i) => {
        i.hidden = !(termos.every((t) => (i.dataset.procura || "").includes(t)) && (!estado || i.dataset.estado === estado));
      });
      const visiveis = ambito.querySelectorAll("[data-procura]:not([hidden])").length;
      vazio.hidden = visiveis > 0;
      if (tabela) tabela.hidden = visiveis === 0;
    };

    campo.addEventListener("input", aplicar);
    botoes.forEach((b) =>
      b.addEventListener("click", () => {
        estado = b.dataset.estado;
        botoes.forEach((o) => o.setAttribute("aria-pressed", String(o === b)));
        if (descricao) {
          descricao.textContent = b.dataset.descricao || "";
          descricao.hidden = !b.dataset.descricao;
        }
        comTransicao(aplicar);
      })
    );
    aplicar();
  }

  // Ao carregar num botão, a lista troca com uma transição curta (onde o
  // browser souber e o sistema não pedir menos movimento). Ao escrever, não.
  const comTransicao = (fn) => {
    const calmo = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (document.startViewTransition && !calmo) document.startViewTransition(fn);
    else fn();
  };

  // Lista de músicas por tom ou A–Z, com pesquisa e filtros combinados.
  // Igual a navegacao.sem_acentos (Python), que faz o data-procura dos quadrados:
  // sem acentos e com a pontuação trocada por espaços, para «Tank!» ou
  // «Amor, vida» escritos tal como estão encontrarem a música.
  const paraProcura = (texto) =>
    texto
      .normalize("NFKD")
      .replace(/[^\x00-\x7f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9 ]+/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  // Uma data completa compara-se com a data da actuação. Os números soltos
  // de um título ou de um local não devem criar coincidências acidentais.
  function dataDaProcura(texto) {
    const partes = texto.trim().match(/^(\d{1,2}|\d{4})[./-](\d{1,2})[./-](\d{1,2}|\d{4})$/);
    if (!partes) return "";
    const [a, mes, b] = partes.slice(1);
    const [ano, dia] = a.length === 4 ? [a, b] : [b, a];
    return ano.length === 4 && dia.length <= 2 ? [ano, mes.padStart(2, "0"), dia.padStart(2, "0")].join("-") : "";
  }

  // O Material substitui history.state ao rolar. Manter a pesquisa por entrada
  // do histórico, sem a gravar nas preferências nem a incluir no URL partilhado.
  const chaveVisita = () => window.navigation?.currentEntry?.key || location.href;
  let visitas;
  try { visitas = new Map(JSON.parse(sessionStorage.getItem("gf-lista-musicas"))); }
  catch { visitas = new Map(); }
  let regresso = performance.getEntriesByType("navigation")[0]?.type === "back_forward";
  window.addEventListener("popstate", () => { regresso = true; }, true);

  function listaDeMusicas(el) {
    const raiz = document.documentElement;
    const ordens = [...el.querySelectorAll(".lista-musicas__ordens button")];
    const ordemActual = () => raiz.dataset.ordemMusicas === "tom" ? "tom" : "az";
    const caixas = [...el.querySelectorAll(".lista-musicas__procura input")];
    const tipos = [...el.querySelectorAll(".lista-musicas__tipos button")];
    const descricao = el.querySelector(".lista-musicas__descricao");
    const vazio = el.querySelector(".lista-musicas__vazio");
    const remover = vazio.querySelector(".lista-musicas__remover");
    const resultado = el.querySelector(".lista-musicas__resultado");
    const vistas = [...el.querySelectorAll(".lista-musicas__vista")];
    const quadrados = [...el.querySelectorAll(".lista-musicas__quadrado")];
    const material = el.querySelector(".lista-musicas__material");
    const formato = el.querySelector(".lista-musicas__formato");
    const instrumento = el.querySelector(".lista-musicas__instrumento");
    const resumo = material.querySelector("summary span");
    const marcarInstrumento = () => {
      for (const opcao of instrumento.options) {
        opcao.dataset.nome ||= opcao.textContent;
        const meu = opcao.value && opcao.value === ler();
        opcao.textContent = opcao.dataset.nome + (meu ? " · o meu" : "");
      }
    };
    marcarInstrumento();
    el.addEventListener("instrumento", marcarInstrumento);
    let tipo = "";
    let anuncio = 0;

    // A barra só leva borda e sombra quando está presa ao topo (extra.css).
    const barra = el.querySelector(".lista-musicas__barra");
    if (barra) {
      const presa = () => {
        if (!barra.isConnected) return window.removeEventListener("scroll", presa);
        const topo = parseFloat(getComputedStyle(barra).top) || 0;
        const presa_ = barra.getBoundingClientRect().top <= topo + 0.5;
        barra.classList.toggle("lista-musicas__barra--presa", presa_);
        // no telemóvel, o navegador das letras só aparece depois de passar a faixa
        el.classList.toggle("lista-musicas--a-deslizar", presa_);
      };
      window.addEventListener("scroll", presa, { passive: true });
      presa();
    }

    const aplicar = () => {
      const termos = paraProcura(caixas[0] ? caixas[0].value : "").split(" ").filter(Boolean);
      resumo.textContent = [formato, instrumento].filter((campo) => campo.value)
        .map((campo) => campo.selectedOptions[0].textContent.split(" (")[0]).join(" · ");
      quadrados.forEach((q) => {
        const d = q.dataset;
        q.hidden = !termos.every((t) => d.procura.includes(t))
          || (!!tipo && d.tipo !== tipo && d.genero !== tipo)
          || (!!formato.value && !d.formatos.split(" ").includes(formato.value))
          || (!!instrumento.value && !d.instrumentos.split(" ").includes(instrumento.value));
      });
      vistas.forEach((v) =>
        v.querySelectorAll(".lista-musicas__seccao").forEach((s) => {
          const n = s.querySelectorAll(".lista-musicas__quadrado:not([hidden])").length;
          s.hidden = n === 0;
          const conta = s.querySelector("h2 small");
          if (conta) conta.textContent = `${n} ${n === 1 ? "música" : "músicas"}`;
        })
      );
      // o navegador das letras (A–Z) só leva as letras que ficaram com músicas
      el.querySelectorAll(".lista-musicas__letras a").forEach((a) => {
        const s = document.getElementById(a.hash.slice(1));
        a.hidden = !s || s.hidden;
      });
      const vista = vistas.find((v) => v.dataset.ordem === ordemActual());
      const n = vista ? vista.querySelectorAll(".lista-musicas__quadrado:not([hidden])").length : 0;
      vazio.hidden = n > 0;
      if (!n) remover.textContent = tipo || formato.value || instrumento.value ? "Remover filtros" : "Limpar pesquisa";
      return n;
    };
    // Para quem usa leitor de ecrã: quantas músicas ficaram, depois de parar
    // de escrever (anunciar a cada tecla atropelava o que se está a escrever).
    const anunciar = (n) => {
      clearTimeout(anuncio);
      anuncio = setTimeout(() => {
        if (resultado) resultado.textContent = n ? `${n} ${n === 1 ? "música" : "músicas"}` : vazio.querySelector("p").textContent;
      }, 700);
    };
    const mostrarOrdem = (o) => {
      raiz.dataset.ordemMusicas = o;
      ordens.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.ordem === o)));
      return aplicar();
    };
    ordens.forEach((b) => b.addEventListener("click", () => {
      try { localStorage.setItem("tum-musicas-ordem", b.dataset.ordem); } catch (e) { /* sem armazenamento */ }
      comTransicao(() => anunciar(mostrarOrdem(b.dataset.ordem)));
    }));
    const escolherTipo = (b) => {
      tipo = b.dataset.tipo;
      tipos.forEach((o) => o.setAttribute("aria-pressed", String(o === b)));
      // a descrição está sempre na página: só muda o texto (o leitor de ecrã
      // não anuncia uma região que acabou de aparecer)
      descricao.textContent = b.dataset.descricao || "";
    };

    // As duas caixas (a da faixa, no computador, e a da barra, no telemóvel)
    // dizem sempre o mesmo: quem roda o tablet não perde o que escreveu.
    caixas.forEach((c) =>
      c.addEventListener("input", () => {
        caixas.forEach((o) => o !== c && (o.value = c.value));
        anunciar(aplicar());
      })
    );
    const filtrar = (b) => {
      escolherTipo(b);
      const url = location.pathname + location.search + (tipo ? `#${tipo}` : "");
      history.replaceState(history.state, "", url);
      comTransicao(() => anunciar(aplicar()));
    };
    tipos.forEach((b) => b.addEventListener("click", () => filtrar(b)));
    [formato, instrumento].forEach((campo) => campo.addEventListener("change", () => anunciar(aplicar())));
    const limpar = (tudo) => {
      if (tudo) caixas.forEach((c) => { c.value = ""; });
      formato.value = instrumento.value = "";
      filtrar(tipos[0]);
    };
    el.querySelector(".lista-musicas__limpar").addEventListener("click", () => limpar(true));
    remover.addEventListener("click", () => {
      limpar(!tipo && !formato.value && !instrumento.value);
      caixas.find((c) => c.offsetWidth)?.focus();
    });
    el.addEventListener("click", (evento) => {
      const cartao = evento.target.closest("a.lista-musicas__quadrado");
      if (!cartao || evento.metaKey || evento.ctrlKey || evento.shiftKey || evento.altKey) return;
      const visita = {
        texto: caixas[0].value, tipo, ordem: ordemActual(), formato: formato.value,
        instrumento: instrumento.value, aberto: material.open, href: cartao.href, y: window.scrollY,
      };
      visitas.set(chaveVisita(), visita);
      if (visitas.size > 30) visitas.delete(visitas.keys().next().value);
      // Sem navegação instantânea, o documento é recriado ao voltar.
      try { sessionStorage.setItem("gf-lista-musicas", JSON.stringify([...visitas])); }
      catch { /* armazenamento indisponível */ }
    }, true);
    // O navegador das letras (A–Z), como nos contactos do telemóvel: carregar
    // numa letra e arrastar o dedo para cima ou para baixo vai mudando de letra
    // e deslizando a lista até largar. Uma letra grande mostra onde se vai.
    // O teclado continua a usar as ligações como ligações.
    const letras = el.querySelector(".lista-musicas__letras");
    if (letras) {
      const viva = document.createElement("span");
      viva.className = "lista-musicas__letra-viva";
      viva.setAttribute("aria-hidden", "true");
      letras.after(viva);
      let actual = null;
      const irPara = (evento) => {
        const visiveis = [...letras.querySelectorAll("a:not([hidden])")];
        if (!visiveis.length) return;
        const horizontal = getComputedStyle(letras).flexDirection === "row";
        const posicao = horizontal ? evento.clientX : evento.clientY;
        const limite = horizontal ? "right" : "bottom";
        const a = visiveis.find((x) => posicao < x.getBoundingClientRect()[limite]) || visiveis.at(-1);
        if (a === actual) return;
        actual = a;
        const s = document.getElementById(a.hash.slice(1));
        if (!s) return;
        const margem = parseFloat(getComputedStyle(s).scrollMarginTop) || 0;
        window.scrollTo({ top: s.getBoundingClientRect().top + window.scrollY - margem, behavior: "instant" });
        viva.textContent = a.textContent;
        letras.querySelectorAll("a").forEach((x) => x.classList.toggle("lista-musicas__letra--agora", x === a));
        if (navigator.vibrate) navigator.vibrate(4);
      };
      const largar = () => {
        actual = null;
        el.classList.remove("lista-musicas--a-escolher-letra");
        letras.querySelectorAll(".lista-musicas__letra--agora").forEach((x) => x.classList.remove("lista-musicas__letra--agora"));
      };
      letras.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        e.preventDefault();
        // com o ponteiro preso, o clique final vai para a coluna e não para uma
        // ligação: quem salta é este código, não a navegação do site
        letras.setPointerCapture(e.pointerId);
        el.classList.add("lista-musicas--a-escolher-letra");
        irPara(e);
      });
      letras.addEventListener("pointermove", (e) => {
        if (letras.hasPointerCapture(e.pointerId)) irPara(e);
      });
      letras.addEventListener("pointerup", largar);
      letras.addEventListener("pointercancel", largar);
      letras.addEventListener("lostpointercapture", largar);
      // o clique que vem depois de largar não segue a ligação (já se está lá)
      letras.addEventListener("click", (e) => {
        if (e.detail) e.preventDefault();
      });
    }

    // As ligações directas abrem o filtro escolhido; manter a antiga âncora do CD.
    const ancora = ancoraDoEndereco();
    const visita = regresso && visitas.get(chaveVisita());
    const pedido = visita ? visita.tipo : ancora === "no-cd" ? "cd" : ancora;
    const doPedido = pedido && tipos.find((b) => b.dataset.tipo === pedido);
    if (doPedido) escolherTipo(doPedido);
    if (visita) {
      caixas.forEach((campo) => { campo.value = visita.texto; });
      formato.value = visita.formato;
      instrumento.value = visita.instrumento;
      material.open = visita.aberto;
    }
    mostrarOrdem(visita?.ordem || ordemActual());
    if (visita) requestAnimationFrame(() => {
      if (!el.isConnected) return;
      window.scrollTo({ top: visita.y, behavior: "instant" });
      quadrados.find((q) => q.href === visita.href && q.offsetWidth)?.focus({ preventScroll: true });
    });
  }

  // Na página Músicas, «/» vai para a procura da lista e não para a pesquisa
  // do site («s» e «f» continuam a abri-la). Em captura no document, antes de
  // o tema (que ouve no window) a ver.
  document.addEventListener(
    "keydown",
    (e) => {
      if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey) return;
      const lista = document.querySelector(".lista-musicas");
      const alvo = e.target;
      if (!lista || (alvo instanceof HTMLElement && alvo.closest("input, textarea, select, [contenteditable]"))) return;
      // com a pesquisa do site aberta, o «/» é dela
      if (document.querySelector("[data-md-toggle=search]")?.checked) return;
      const caixa = [...lista.querySelectorAll(".lista-musicas__procura input")].find((c) => c.offsetParent !== null);
      if (!caixa) return;
      e.preventDefault();
      e.stopPropagation();
      caixa.focus();
    },
    true
  );

  // O tema usa etiquetas para alternar as caixas escondidas do cabeçalho.
  // Os botões mantêm esse mecanismo e permitem usar Tab, Enter e Espaço.
  function botaoCabecalho(id, nome, classe) {
    const etiqueta = document.querySelector('.md-header__button[for="' + id + '"]');
    const caixa = document.getElementById(id);
    if (!etiqueta || !caixa) return;
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = etiqueta.className + " " + classe;
    botao.setAttribute("aria-label", nome);
    botao.append(...etiqueta.childNodes);
    botao.addEventListener("click", () => caixa.click());
    etiqueta.replaceWith(botao);
    return botao;
  }

  function menuMovel() {
    const abrir = botaoCabecalho("__drawer", "Abrir menu", "cabecalho-menu");
    if (!abrir) return;
    const caixa = document.getElementById("__drawer");
    const estreito = matchMedia("(max-width: 76.234375em)");
    abrir.setAttribute("aria-haspopup", "dialog");
    abrir.setAttribute("aria-expanded", "false");
    let painel, oculto;
    const fechar = () => {
      if (caixa.checked) caixa.click();
      abrir.focus({ preventScroll: true });
    };
    const sair = (e) => {
      if (e.key === "Escape") {
        e.preventDefault();
        fechar();
      } else if (e.key === "Tab") {
        const alvos = [...painel.querySelectorAll("button, a[href]")].filter(a => a.offsetWidth);
        const primeiro = alvos[0], ultimo = alvos.at(-1);
        if (document.activeElement === (e.shiftKey ? primeiro : ultimo)) {
          e.preventDefault();
          (e.shiftKey ? ultimo : primeiro).focus();
        }
      }
    };
    caixa.addEventListener("change", () => {
      abrir.setAttribute("aria-expanded", String(caixa.checked));
      if (!caixa.checked) {
        document.removeEventListener("keydown", sair);
        if (painel) {
          painel.hidden = oculto;
          painel.removeAttribute("role");
          painel.removeAttribute("aria-modal");
          painel.removeAttribute("aria-label");
        }
        return;
      }
      // A navegação instantânea pode ter substituído o menu lateral.
      painel = document.querySelector(".md-sidebar--primary");
      if (!painel) return;
      oculto = painel.hidden;
      painel.hidden = false;
      painel.setAttribute("role", "dialog");
      painel.setAttribute("aria-modal", "true");
      painel.setAttribute("aria-label", "Menu principal");
      let botao = painel.querySelector(".menu-fechar");
      if (!botao) {
        botao = document.createElement("button");
        botao.type = "button";
        botao.className = "menu-fechar";
        botao.setAttribute("aria-label", "Fechar menu");
        botao.textContent = "×";
        botao.addEventListener("click", fechar);
        painel.querySelector(".md-nav--primary").prepend(botao);
      }
      botao.focus({ preventScroll: true });
      document.addEventListener("keydown", sair);
    });
    estreito.addEventListener("change", () => {
      if (!estreito.matches && caixa.checked) caixa.click();
    });
  }

  // O Material dá a cada rádio o nome da acção inversa. Manter a gestão
  // da preferência pelo tema e expor só a acção que está visível.
  function botaoDeModo() {
    const paleta = document.querySelector('[data-md-component="palette"]');
    if (!paleta || paleta.querySelector("button")) return;
    const etiquetas = [...paleta.querySelectorAll("label[for]")];
    if (etiquetas.length !== 2) return;
    const botao = document.createElement("button");
    botao.type = "button";
    const aviso = document.createElement("span");
    aviso.className = "md-visually-hidden";
    aviso.setAttribute("role", "status");
    const actualizar = () => {
      const etiqueta = etiquetas.find(e => !e.hidden);
      if (!etiqueta) return;
      botao.className = etiqueta.className;
      botao.title = etiqueta.title;
      botao.setAttribute("aria-label", etiqueta.title);
      botao.replaceChildren(etiqueta.querySelector("svg").cloneNode(true));
      botao.onclick = () => {
        etiqueta.control.click();
        aviso.textContent = etiqueta.control.dataset.mdColorScheme === "slate"
          ? "Modo escuro activado." : "Modo claro activado.";
      };
    };
    const observador = new MutationObserver(actualizar);
    for (const etiqueta of etiquetas) {
      etiqueta.control.hidden = true;
      etiqueta.style.display = "none";
      observador.observe(etiqueta, { attributes: true, attributeFilter: ["hidden"] });
    }
    actualizar();
    paleta.append(botao, aviso);
  }

  function acessibilidade() {
    menuMovel();
    botaoDeModo();
    // Nos rotores de títulos e de ligações, separar o título do símbolo ¶.
    document.querySelectorAll("article a.headerlink").forEach(link => {
      const titulo = link.parentElement;
      const copia = titulo.cloneNode(true);
      copia.querySelector(".headerlink").remove();
      const texto = copia.textContent.trim();
      if (!texto) return;
      if (!titulo.hasAttribute("aria-label")) titulo.setAttribute("aria-label", texto);
      link.title = "Ligação permanente para " + texto;
      link.setAttribute("aria-label", link.title);
    });
    const procurar = botaoCabecalho("__search", "Procurar no cancioneiro", "cabecalho-pesquisa");
    const pesquisa = document.querySelector('.md-search[role="dialog"]');
    if (pesquisa) pesquisa.setAttribute("aria-label", "Pesquisa");
    if (procurar && pesquisa) {
      procurar.setAttribute("aria-haspopup", "dialog");
      const caixa = document.getElementById("__search");
      const campo = pesquisa.querySelector(".md-search__input");
      const resultados = pesquisa.querySelector(".md-search__scrollwrap");
      const pequeno = matchMedia("(max-width: 59.984375em)");
      const ajuda = document.createElement("span");
      ajuda.id = "ajuda-pesquisa";
      ajuda.className = "md-visually-hidden";
      ajuda.textContent = "Usa as setas para percorrer os resultados e Escape para fechar.";
      pesquisa.append(ajuda);
      campo.setAttribute("aria-describedby", ajuda.id);
      // O tema consulta o texto ao soltar uma tecla. Colar pelo menu,
      // ditar ou usar um teclado virtual pode só gerar o evento input.
      const actualizarPesquisa = () => campo.dispatchEvent(new KeyboardEvent("keyup"));
      campo.addEventListener("input", (e) => {
        if (!e.isComposing) actualizarPesquisa();
      });
      campo.addEventListener("compositionend", actualizarPesquisa);
      const ajustar = () => {
        campo.tabIndex = pequeno.matches && !caixa.checked ? -1 : 0;
        resultados.inert = !caixa.checked;
      };
      ajustar();
      caixa.addEventListener("change", ajustar);
      pequeno.addEventListener("change", ajustar);
      procurar.addEventListener("click", () => campo.focus());
      pesquisa.querySelector(".md-search-result__meta")?.setAttribute("role", "status");
      pesquisa.addEventListener("keydown", (e) => {
        // Ao premir Shift sozinho, o tema devolve o foco ao campo antes de Tab.
        if (e.key === "Shift" && caixa.checked) e.stopPropagation();
        // O tema fecha a pesquisa com Tab. Deixar percorrer os resultados
        // com Tab e Shift+Tab, incluindo a saída nos dois extremos.
        if (e.key === "Tab" && caixa.checked) {
          const alvos = [campo, ...resultados.querySelectorAll("a[href], summary")].filter(a => a.offsetWidth);
          const indice = alvos.indexOf(document.activeElement);
          if (indice < 0) return;
          const seguinte = alvos[indice + (e.shiftKey ? -1 : 1)];
          e.preventDefault();
          e.stopPropagation();
          if (seguinte) {
            seguinte.focus();
            return;
          }
          // Ao fechar a pesquisa o Safari perde a posição de Tab e volta
          // ao primeiro controlo do cabeçalho. Sair pelo extremo escolhido.
          caixa.click();
          const anterior = procurar.offsetWidth ? procurar : document.querySelector('[data-md-component="palette"] button');
          const proximo = [...document.querySelectorAll(".md-tabs__link")].find(a => a.offsetWidth);
          const destino = (e.shiftKey ? anterior : proximo) || document.querySelector("#conteudo-principal");
          destino?.focus();
        }
        if (e.key === "Escape" && procurar.offsetWidth) {
          requestAnimationFrame(() => procurar.focus({ preventScroll: true }));
        }
      });
      document.addEventListener("focusin", (e) => {
        document.querySelectorAll(".md-header details[open]").forEach((painel) => {
          if (!painel.contains(e.target)) painel.open = false;
        });
      });
    }
    // O tema só inclui a ligação de salto nas páginas com índice.
    const salto = document.querySelector('[data-md-component="skip"]');
    const artigo = document.querySelector("article.md-content__inner");
    if (salto && artigo) {
      artigo.id = "conteudo-principal";
      artigo.tabIndex = -1;
      const link = document.createElement("a");
      link.href = "#conteudo-principal";
      link.className = "md-skip";
      link.textContent = "Ir para o conteúdo";
      link.addEventListener("click", (e) => {
        e.preventDefault();
        // Impedir que a navegação instantânea substitua o artigo já focado.
        e.stopPropagation();
        artigo.focus({ preventScroll: true });
        artigo.scrollIntoView({ block: "start" });
      });
      salto.replaceChildren(link);
    }
    const progresso = document.querySelector('.md-progress[role="progressbar"]');
    if (progresso && !progresso.closest("header")) {
      progresso.setAttribute("aria-label", "A carregar a página");
      // O cabeçalho persiste entre páginas. O tema substitui o elemento main.
      document.querySelector(".md-header")?.append(progresso);
    }
  }

  // O botão "Procurar no manual" da página inicial abre a pesquisa do tema.
  function botaoDePesquisa(botao) {
    botao.addEventListener("click", () => {
      const interruptor = document.querySelector('[data-md-toggle="search"]');
      if (!interruptor) return;
      interruptor.checked = true;
      interruptor.dispatchEvent(new Event("change", { bubbles: true }));
      const campo = document.querySelector(".md-search__input");
      if (campo) campo.focus();
    });
  }

  // -------------------------------------------------------- localizador
  // A caixa da página inicial: encontra músicas, festivais e secções pelo nome,
  // sem ligar a acentos. A última linha passa a procura à pesquisa do site.
  function abrirPesquisa(texto) {
    const interruptor = document.querySelector('[data-md-toggle="search"]');
    if (!interruptor) return;
    interruptor.checked = true;
    interruptor.dispatchEvent(new Event("change", { bubbles: true }));
    const campo = document.querySelector(".md-search__input");
    if (!campo) return;
    campo.focus();
    if (texto) {
      campo.value = texto;
      campo.dispatchEvent(new Event("input", { bubbles: true }));
    }
  }

  function localizador(el) {
    const campo = el.querySelector(".localizador__texto");
    const lista = el.querySelector(".localizador__resultados");
    let dados = [];
    try {
      dados = JSON.parse(el.querySelector(".localizador__dados").textContent);
    } catch (e) {
      return;
    }
    let activo = -1;

    const fechar = () => {
      lista.hidden = true;
      campo.setAttribute("aria-expanded", "false");
      campo.removeAttribute("aria-activedescendant");
      activo = -1;
    };
    const marcar = (i) => {
      const itens = [...lista.querySelectorAll('[role="option"]')];
      activo = (i + itens.length) % itens.length;
      itens.forEach((li, k) => li.setAttribute("aria-selected", String(k === activo)));
      campo.setAttribute("aria-activedescendant", itens[activo].id);
      itens[activo]?.scrollIntoView({ block: "nearest" });
    };
    const desenhar = () => {
      const termos = paraProcura(campo.value).split(" ").filter(Boolean);
      const data = dataDaProcura(campo.value);
      campo.removeAttribute("aria-activedescendant");
      lista.textContent = "";
      if (!termos.length) return fechar();
      // primeiro os que começam pela procura, depois os que a contêm
      const achados = dados
        .filter((d) => data ? d.data === data : termos.every((t) => d.p.includes(t)))
        .sort((a, b) => a.p.startsWith(termos[0]) - b.p.startsWith(termos[0]) ? (b.p.startsWith(termos[0]) ? 1 : -1) : 0)
        .slice(0, 8);
      achados.forEach((d) => {
        const li = document.createElement("li");
        const a = document.createElement("a");
        a.href = d.u;
        const nome = document.createElement("span");
        nome.textContent = d.t;
        const grupo = document.createElement("small");
        grupo.textContent = d.g;
        a.append(nome, grupo);
        li.append(a);
        lista.append(li);
      });
      const li = document.createElement("li");
      li.className = "localizador__tudo";
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = achados.length
        ? `Procurar «${campo.value.trim()}» em todo o repertório`
        : `Nenhuma música nem actuação com esse nome. Procurar «${campo.value.trim()}» em todo o repertório`;
      b.addEventListener("click", () => abrirPesquisa(campo.value.trim()));
      li.append(b);
      lista.append(li);
      [...lista.children].forEach((linha, i) => {
        linha.setAttribute("role", "presentation");
        const opcao = linha.firstElementChild;
        opcao.setAttribute("role", "option");
        opcao.id = `${lista.id}-${i}`;
        opcao.setAttribute("aria-selected", "false");
        opcao.tabIndex = -1;
      });
      lista.hidden = false;
      campo.setAttribute("aria-expanded", "true");
      activo = -1;
    };

    campo.addEventListener("input", desenhar);
    // O teclado virtual reduz a janela visível sem alterar necessariamente 100dvh.
    // Ajustar ao focar ou rodar, sem prender a página quando o utilizador desliza.
    const mostrarSugestoes = () => {
      if (document.activeElement !== campo || !matchMedia("(max-width: 44.99em)").matches) return;
      const janela = window.visualViewport;
      const altura = janela?.height || window.innerHeight;
      const inicio = janela?.offsetTop || 0;
      const caixa = campo.closest("label").getBoundingClientRect();
      const topo = (document.querySelector(".md-header")?.offsetHeight || 0) + 10;
      window.scrollBy({top: caixa.top - inicio - topo, behavior: "instant"});
      lista.style.setProperty("--espaco-sugestoes", Math.max(100, altura - topo - caixa.height - 16) + "px");
    };
    campo.addEventListener("focus", () => {
      desenhar();
      requestAnimationFrame(mostrarSugestoes);
      window.visualViewport?.addEventListener("resize", mostrarSugestoes);
    });
    campo.addEventListener("blur", () => {
      window.visualViewport?.removeEventListener("resize", mostrarSugestoes);
      lista.style.removeProperty("--espaco-sugestoes");
    });
    campo.addEventListener("keydown", (e) => {
      if (lista.hidden) return;
      if (e.key === "ArrowDown") { e.preventDefault(); marcar(activo + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); marcar(activo < 0 ? -1 : activo - 1); }
      else if (e.key === "Escape") { e.preventDefault(); fechar(); }
      else if (e.key === "Tab") fechar();
      else if (e.key === "Enter") {
        e.preventDefault();
        const alvo = lista.children[activo < 0 ? 0 : activo]?.querySelector("a, button");
        if (alvo) alvo.click();
      }
    });
    // O clique deve poder activar a opção antes de a lista fechar.
    lista.addEventListener("mousedown", (e) => e.preventDefault());
    el.addEventListener("focusout", (e) => { if (!el.contains(e.relatedTarget)) fechar(); });
  }

  // ------------------------------------------------------------ YouTube
  // A página mostra só a imagem do vídeo; o leitor do YouTube (pesado, e com
  // rastreio) só carrega quando alguém carrega em reproduzir.
  const ICONE_PLAY =
    '<svg viewBox="0 0 68 48" aria-hidden="true"><path class="fundo" d="M66.5 7.7a8.5 8.5 0 0 0-6-6C55.2.2 34 .2 34 .2s-21.2 0-26.5 1.5a8.5 8.5 0 0 0-6 6C0 13 0 24 0 24s0 11 1.5 16.3a8.5 8.5 0 0 0 6 6C12.8 47.8 34 47.8 34 47.8s21.2 0 26.5-1.5a8.5 8.5 0 0 0 6-6C68 35 68 24 68 24s0-11-1.5-16.3"/><path d="M45 24 27 14v20"/></svg>';

  function contextoDoVideo(el) {
    // o título da secção mais próxima por cima (ex.: "Noite de Espectáculo")
    let n = el;
    while ((n = n.previousElementSibling || n.parentElement)) {
      if (/^H[23]$/.test(n.tagName)) return n.textContent.replace("¶", "").trim();
      if (n.classList && n.classList.contains("md-content__inner")) break;
    }
    return "";
  }

  function videoYoutube(el) {
    const id = el.dataset.id;
    if (!/^[\w-]{6,}$/.test(id)) return;
    const pagina = (document.querySelector(".md-content h1")?.textContent || "").replace("¶", "").trim();
    const seccao = contextoDoVideo(el);
    const nome = [pagina, seccao].filter(Boolean).join(", ");

    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "video-youtube__capa";
    botao.setAttribute("aria-label", `Ver o vídeo${nome ? ": " + nome : ""}`);
    const img = document.createElement("img");
    // Imagem servida pelo próprio site (tools/capas_youtube.py), em 640 e 1280 de largura:
    // o browser escolhe a que o ecrã precisa. Se faltar, a do YouTube.
    const doYoutube = `https://i.ytimg.com/vi/${id}/hqdefault.jpg`;
    const base = window.__capasVideos;
    if (base) {
      img.srcset = `${base}${id}.jpg 640w, ${base}${id}-1280.jpg 1280w`;
      img.sizes = "(min-width: 76.25em) 47rem, 100vw";
    }
    img.src = base ? `${base}${id}.jpg` : doYoutube;
    img.addEventListener(
      "error",
      () => {
        img.removeAttribute("srcset");
        if (!img.src.includes("i.ytimg.com")) img.src = doYoutube;
      },
      { once: true }
    );
    img.alt = "";
    img.loading = "lazy";
    img.decoding = "async";
    img.width = 1280;
    img.height = 720;
    botao.append(img);
    botao.insertAdjacentHTML("beforeend", ICONE_PLAY);

    const ligacao = el.querySelector("a");
    if (ligacao) {
      ligacao.className = "video-youtube__ligacao";
      ligacao.textContent = "Abrir no YouTube";
      ligacao.target = "_blank";
      ligacao.rel = "noopener";
    }

    botao.addEventListener("click", () => {
      const iframe = document.createElement("iframe");
      iframe.src = `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0&playsinline=1`;
      iframe.title = `Vídeo${nome ? ": " + nome : ""}`;
      iframe.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
      iframe.allowFullscreen = true;
      botao.replaceWith(iframe);
      el.classList.add("video-youtube--a-tocar");
      iframe.focus();
    });
    el.prepend(botao);
  }

  // ------------------------------------------------------------ Spotify
  // O leitor do Spotify pesa meio megabyte de JavaScript e muda de tamanho
  // enquanto carrega. A página mostra um cartão com a mesma altura e só troca
  // pelo leitor quando alguém carrega em ouvir.
  const ICONE_SPOTIFY =
    '<svg class="spotify__logo" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 0a12 12 0 1 0 0 24 12 12 0 0 0 0-24Zm5.5 17.3a.75.75 0 0 1-1 .25c-2.85-1.74-6.45-2.14-10.68-1.17a.75.75 0 1 1-.33-1.46c4.63-1.06 8.6-.6 11.77 1.34.36.22.47.69.25 1.04Zm1.47-3.27a.94.94 0 0 1-1.29.31c-3.27-2-8.24-2.59-12.1-1.42a.94.94 0 1 1-.54-1.8c4.4-1.33 9.88-.68 13.62 1.62.44.27.58.85.31 1.29Zm.13-3.4C15.18 8.3 8.7 8.08 4.95 9.22a1.13 1.13 0 1 1-.66-2.16c4.3-1.3 11.46-1.05 15.98 1.63a1.13 1.13 0 0 1-1.17 1.94Z"/></svg>';
  const ICONE_OUVIR =
    '<svg class="spotify__play" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12"/><path d="M9.5 7.5v9l7-4.5z"/></svg>';

  function leitorSpotify(el) {
    const id = el.dataset.id;
    const tipo = el.dataset.tipo || "track";
    if (!/^[A-Za-z0-9]{10,}$/.test(id) || !/^(track|album|playlist)$/.test(tipo)) return;
    const titulo = el.dataset.titulo || (document.querySelector(".md-content h1")?.textContent || "").replace("¶", "").trim();

    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "spotify__capa";
    botao.innerHTML =
      ICONE_SPOTIFY +
      `<span class="spotify__texto"><span class="spotify__titulo"></span><span class="spotify__sub"></span></span>` +
      ICONE_OUVIR;
    botao.querySelector(".spotify__titulo").textContent = titulo || "Spotify";
    // data-rotulo: o texto do botão quando o cartão é só um botão (página Discografia)
    botao.querySelector(".spotify__sub").textContent = el.dataset.rotulo || "Ouvir no Spotify";
    if (el.dataset.rotulo && titulo) botao.setAttribute("aria-label", `${el.dataset.rotulo} — ${titulo}`);

    const ligacao = el.querySelector("a");
    if (ligacao) {
      ligacao.className = "spotify__ligacao";
      ligacao.textContent = "Abrir no Spotify";
      ligacao.target = "_blank";
      ligacao.rel = "noopener";
    }

    botao.addEventListener("click", () => {
      const iframe = document.createElement("iframe");
      iframe.src = `https://open.spotify.com/embed/${tipo}/${id}?utm_source=generator&autoplay=1`;
      iframe.title = `Spotify${titulo ? ": " + titulo : ""}`;
      iframe.allow = "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture";
      botao.replaceWith(iframe);
      if (ligacao) ligacao.remove();
      el.classList.add("spotify--a-tocar");
      iframe.focus();
    });
    el.prepend(botao);
  }

  // ------------------------------------------------- o disco da capa
  // Na capa da música, a gravação mais recente: um botão de ouvir. Até ao
  // primeiro toque nada do Spotify é carregado; ao tocar, a linha do disco dá
  // lugar ao leitor compacto do próprio Spotify (é ele que mostra a capa
  // verdadeira e avisa quando só toca uma amostra), criado pela API de
  // incorporação, que diz também em que ponto vai — para a pausa e a linha de
  // avanço na barra do topo (capaNoTopo).
  const ICONE_TOCAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg>';
  const ICONE_PAUSA = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z"/></svg>';
  let apiSpotify = null; // a API, pedida uma vez por visita
  let gravacao = null; // a gravação posta a tocar: { el, controlador, pausada, posicao, duracao }

  const carregarApiSpotify = () => {
    apiSpotify ||= new Promise((pronta, falhou) => {
      window.onSpotifyIframeApiReady = pronta;
      const s = document.createElement("script");
      s.src = "https://open.spotify.com/embed/iframe-api/v1";
      s.async = true;
      s.onerror = falhou;
      document.head.append(s);
      setTimeout(falhou, 8000);
    });
    apiSpotify.catch(() => {
      apiSpotify = null; // da próxima vez tenta-se outra vez
    });
    return apiSpotify;
  };

  const pausarGuias = () =>
    document.querySelectorAll(".md-content audio, .md-content video").forEach((o) => {
      if (!o.paused) o.pause();
    });

  function tocarGravacao(el, id) {
    const titulo = (document.querySelector("h1.musica-capa__titulo")?.textContent || "").replace("¶", "").trim();
    const nome = `Spotify${titulo ? ": " + titulo : ""}`;
    const alvo = document.createElement("div");
    const aviso = document.createElement("p");
    aviso.className = "musica-capa__a-carregar";
    aviso.setAttribute("role", "status");
    aviso.textContent = "A carregar o leitor do Spotify…";
    el.classList.add("musica-capa__disco--a-tocar");
    el.append(aviso, alvo);
    pausarGuias();
    carregarApiSpotify().then(
      (api) => {
        if (!el.isConnected) return; // entretanto saiu-se da página
        api.createController(alvo, { uri: `spotify:track:${id}`, width: "100%", height: 80 }, (controlador) => {
          const estado = { el, controlador, pausada: true, posicao: 0, duracao: 0, comecou: false };
          gravacao = estado;
          aviso.remove();
          const iframe = el.querySelector("iframe");
          iframe?.setAttribute("title", nome);
          iframe?.focus();
          controlador.addListener("ready", () => controlador.play());
          controlador.addListener("playback_update", (e) => {
            if (gravacao !== estado) return;
            const d = e.data || {};
            // um leitor de cada vez: a gravação a começar pára as guias
            if (estado.pausada && !d.isPaused) pausarGuias();
            estado.pausada = Boolean(d.isPaused);
            estado.posicao = d.position || 0;
            estado.duracao = d.duration || 0;
            estado.comecou ||= !estado.pausada;
            pintarTopo();
          });
        });
      },
      () => {
        // sem a API (bloqueada, sem rede): o leitor do Spotify na mesma, só
        // sem a pausa na barra do topo
        if (!el.isConnected) return;
        const iframe = document.createElement("iframe");
        iframe.src = `https://open.spotify.com/embed/track/${id}?utm_source=generator&autoplay=1`;
        iframe.title = nome;
        iframe.allow = "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture";
        aviso.remove();
        alvo.replaceWith(iframe);
        iframe.focus();
      },
    );
  }

  function discoDaCapa(el) {
    const id = el.dataset.id;
    if (!/^[A-Za-z0-9]{10,}$/.test(id)) return;
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "musica-capa__ouvir";
    botao.setAttribute("aria-label", "Ouvir a gravação");
    botao.innerHTML = ICONE_TOCAR;
    botao.addEventListener("click", () => tocarGravacao(el, id), { once: true });
    const ligacao = el.querySelector('a[href*="open.spotify.com"]');
    if (ligacao) ligacao.replaceWith(botao);
    else el.append(botao);
  }

  // Na barra do site, ao lado do título (que aparece ao deslizar): o tom da
  // música e, depois de a gravação ter sido posta a tocar, a pausa e uma linha
  // fina com o avanço. A barra não muda com a navegação instantânea: ao mudar
  // de página tira-se tudo e pára-se a gravação da página anterior.
  function capaNoTopo() {
    if (gravacao && !gravacao.el.isConnected) {
      try {
        gravacao.controlador.destroy();
      } catch (e) {
        /* o leitor já tinha saído com a página */
      }
      gravacao = null;
    }
    document.querySelectorAll(".capa-topo, .capa-topo__progresso").forEach((e) => e.remove());
    const titulo = document.querySelector("h1.musica-capa__titulo");
    const naBarra = document.querySelector(".md-header__title");
    if (!titulo || !naBarra) return;
    const topo = document.createElement("div");
    topo.className = "capa-topo";
    if (titulo.dataset.tom) {
      const tom = document.createElement("span");
      tom.className = "capa-topo__tom";
      tom.textContent = titulo.dataset.tom;
      // «Tom» ou «Cifra em», como está escrito nos factos
      tom.title = document.querySelector(".musica-capa__factos dt")?.textContent || "Tom";
      topo.append(tom);
    }
    naBarra.after(topo);
    pintarTopo();
  }

  function pintarTopo() {
    const topo = document.querySelector(".capa-topo");
    if (!topo || !gravacao || !gravacao.comecou) return;
    let botao = topo.querySelector(".capa-topo__tocar");
    if (!botao) {
      botao = document.createElement("button");
      botao.type = "button";
      botao.className = "capa-topo__tocar";
      botao.addEventListener("click", () => gravacao?.controlador.togglePlay());
      topo.append(botao);
      const linha = document.createElement("div");
      linha.className = "capa-topo__progresso";
      document.querySelector(".md-header")?.append(linha);
    }
    if (botao.dataset.pausada !== String(gravacao.pausada)) {
      botao.dataset.pausada = String(gravacao.pausada);
      botao.innerHTML = gravacao.pausada ? ICONE_TOCAR : ICONE_PAUSA;
      botao.setAttribute("aria-label", gravacao.pausada ? "Continuar a gravação" : "Pausar a gravação");
    }
    const linha = document.querySelector(".capa-topo__progresso");
    const avanco = gravacao.duracao ? Math.min(1, gravacao.posicao / gravacao.duracao) : 0;
    if (linha) linha.style.transform = `scaleX(${avanco})`;
  }

  // --------------------------------------------- guias de áudio e vídeo
  // Para aprender uma guia: abrandar e repetir. A afinação mantém-se.
  const VELOCIDADES = [0.5, 0.75, 1];

  function controlosDeEstudo(media) {
    const barra = document.createElement("div");
    barra.className = "estudo";
    barra.setAttribute("role", "group");
    barra.setAttribute("aria-label", "Velocidade e repetição");

    const botoes = VELOCIDADES.map((v) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = `${String(v).replace(".", ",")}×`;
      const descricao = v === 1 ? "velocidade normal" : `${v * 100} por cento da velocidade`;
      b.setAttribute("aria-label", `${b.textContent}, ${descricao}`);
      b.setAttribute("aria-pressed", String(v === 1));
      b.addEventListener("click", () => {
        media.playbackRate = v;
        media.preservesPitch = true;
        botoes.forEach((o) => o.setAttribute("aria-pressed", String(o === b)));
      });
      return b;
    });
    const repetir = document.createElement("button");
    repetir.type = "button";
    repetir.className = "estudo__repetir";
    repetir.textContent = "Repetir";
    repetir.setAttribute("aria-pressed", "false");
    repetir.addEventListener("click", () => {
      media.loop = !media.loop;
      repetir.setAttribute("aria-pressed", String(media.loop));
    });
    barra.append(...botoes, repetir);
    media.after(barra);
  }

  function prepararMedia(media) {
    controlosDeEstudo(media);
    // Um leitor de cada vez: ao começar um, os outros param (e a gravação da capa).
    media.addEventListener("play", () => {
      document.querySelectorAll(".md-content audio, .md-content video").forEach((o) => {
        if (o !== media && !o.paused) o.pause();
      });
      if (gravacao && !gravacao.pausada) gravacao.controlador.pause();
    });
    // Vídeos: ao abrir, carrega-se só o primeiro fotograma (mostra a imagem
    // em vez de uma caixa preta, e dá a proporção certa ao leitor).
    const detalhes = media.closest("details");
    if (media.tagName === "VIDEO" && detalhes) {
      const carregar = () => {
        if (!detalhes.open || media.dataset.carregado) return;
        media.dataset.carregado = "1";
        media.preload = "metadata";
        if (media.dataset.src && !media.getAttribute("src")) media.src = media.dataset.src + "#t=0.1";
        else if (!media.src.includes("#t=")) media.src = media.src + "#t=0.1";
      };
      // Um <details> que já vem aberto também dispara "toggle" ao carregar a
      // página (o Safari depois de isto estar ligado): só conta se o vídeo se vê.
      detalhes.addEventListener("toggle", () => media.getClientRects().length && carregar());
      // Aberto de início (painéis de cada instrumento): só quando se vê, para
      // os painéis escondidos não pedirem vídeos.
      if (detalhes.open && "IntersectionObserver" in window) {
        const obs = new IntersectionObserver((entradas) => {
          // o WebKit dá como visível o que está num painel escondido: exigir que esteja desenhado
        if (entradas.some((e) => e.isIntersecting && e.target.getClientRects().length)) {
            obs.disconnect();
            carregar();
          }
        }, { rootMargin: "200px 0px" });
        obs.observe(media);
      } else carregar();
    }
  }

  // ---------------------------------------------- favoritas e recentes
  // Sem contas: fica tudo no browser de cada um. Na página de uma música há uma
  // estrela na capa; a página inicial mostra as favoritas e as abertas há pouco.
  const lerLista = (chave) => {
    try {
      const v = JSON.parse(localStorage.getItem(chave) || "[]");
      return Array.isArray(v) ? v : [];
    } catch (e) {
      return [];
    }
  };
  const gravarLista = (chave, lista) => {
    try {
      localStorage.setItem(chave, JSON.stringify(lista));
    } catch (e) {
      /* sem armazenamento: vale só nesta página */
    }
  };
  const ESTRELA =
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.5 9.7l5.9-.9z"/></svg>';

  function musicaAberta() {
    const titulo = document.querySelector("h1.musica-capa__titulo");
    if (!titulo) return;
    const nome = titulo.textContent.replace("¶", "").trim();
    const url = location.pathname;
    // recentes: esta música passa para o início
    const recentes = lerLista("tum-recentes").filter((m) => m.u !== url);
    recentes.unshift({ t: nome, u: url });
    gravarLista("tum-recentes", recentes.slice(0, 8));

    // a estrela fica na faixa, à direita de «← Músicas» (um botão redondo: o
    // texto é só para quem usa leitor de ecrã)
    const caminho = document.querySelector(".md-content__inner > nav.caminho");
    if (!caminho || caminho.querySelector(".favorita")) return;
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "favorita";
    // nome fixo; o estado diz-se com aria-pressed (o leitor de ecrã lê «Favorita, premido»)
    botao.innerHTML = ESTRELA + "<span>Favorita</span>";
    const pintar = () => {
      const e = lerLista("tum-favoritas").some((m) => m.u === url);
      botao.setAttribute("aria-pressed", String(e));
      botao.title = e ? "Tirar das favoritas" : "Marcar como favorita";
    };
    botao.addEventListener("click", () => {
      const lista = lerLista("tum-favoritas");
      const fora = lista.filter((m) => m.u !== url);
      gravarLista("tum-favoritas", fora.length === lista.length ? [{ t: nome, u: url }, ...lista] : fora);
      pintar();
    });
    pintar();
    caminho.append(botao);
  }

  // Barra de acções da música: quem escolheu o instrumento que toca vê o nome
  // dele em vez de «Por instrumento», e a acção leva direita ao painel dele
  // (se a música o tiver).
  function accaoDoNaipe() {
    const accao = document.querySelector('.musica-accoes a[data-accao="por-instrumento"]');
    if (!accao) return;
    const meu = ler();
    const nome = ler(CHAVE_NOME);
    // o painel dele; quem toca uma percussão tem o material no painel da percussão
    const painel =
      meu && nome && [meu, PERCUSSAO.includes(meu) ? "percussao" : ""].find((c) => c && document.getElementById(`guias-${c}`));
    accao.lastChild.textContent = painel ? nome : "Por instrumento";
    accao.setAttribute("href", painel ? `#guias-${painel}` : "#por-instrumento");
    if (painel && !accao.dataset.ligado) {
      accao.dataset.ligado = "1";
      // Com o endereço já em #guias-…, o browser não avisa a página: abre-se o
      // painel à mão (a pessoa pode ter mudado de instrumento entretanto).
      accao.addEventListener("click", (e) => {
        if (location.hash !== accao.getAttribute("href")) return;
        e.preventDefault();
        window.dispatchEvent(new HashChangeEvent("hashchange"));
      });
    }
  }

  let pedidoDeInstalar = null;
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    pedidoDeInstalar = e;
    paginaInicialPessoal();
  });

  function paginaInicialPessoal() {
    const el = document.querySelector(".pessoal");
    if (!el) return;
    el.textContent = "";
    const grupo = (titulo, lista) => {
      if (!lista.length) return;
      const s = document.createElement("section");
      s.className = "tocadas";
      const h = document.createElement("h2");
      h.textContent = titulo;
      const ul = document.createElement("ul");
      lista.forEach((m) => {
        const li = document.createElement("li");
        const a = document.createElement("a");
        a.href = m.u;
        a.textContent = m.t;
        li.append(a);
        ul.append(li);
      });
      s.append(h, ul);
      el.append(s);
    };
    const favoritas = lerLista("tum-favoritas");
    grupo("As tuas favoritas", favoritas);
    grupo("Abertas há pouco", lerLista("tum-recentes").filter((m) => !favoritas.some((f) => f.u === m.u)).slice(0, 6));

    // Instalar: no Android e no computador o browser deixa pedir; no iPhone é à mão.
    let dispensada = false;
    try { dispensada = localStorage.getItem("tum-instalar") === "nao"; } catch (e) { /* */ }
    const instalada = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
    const iphone = /iPhone|iPad|iPod/.test(navigator.userAgent) && !window.MSStream;
    if (!dispensada && !instalada && (pedidoDeInstalar || iphone)) {
      const dica = document.createElement("p");
      dica.className = "pessoal__instalar";
      const texto = document.createElement("span");
      texto.textContent = pedidoDeInstalar
        ? "Adiciona o Cancioneiro ao ecrã principal para o abrir mais depressa. Para consultar PDF sem rede, descarrega-os antes do ensaio."
        : "No Safari, carrega em Partilhar e depois em «Adicionar ao ecrã principal». Para consultar PDF sem rede, descarrega-os antes do ensaio.";
      dica.append(texto);
      if (pedidoDeInstalar) {
        const sim = document.createElement("button");
        sim.type = "button";
        sim.textContent = "Instalar";
        sim.addEventListener("click", () => {
          pedidoDeInstalar.prompt();
          pedidoDeInstalar = null;
          dica.remove();
        });
        dica.append(sim);
      }
      const nao = document.createElement("button");
      nao.type = "button";
      nao.className = "pessoal__dispensar";
      nao.textContent = "Agora não";
      nao.addEventListener("click", () => {
        try { localStorage.setItem("tum-instalar", "nao"); } catch (e) { /* */ }
        dica.remove();
        el.hidden = !el.children.length;
      });
      dica.append(nao);
      el.append(dica);
    }
    el.hidden = !el.children.length;
  }

  // Capa da página inicial: um botão pára tudo o que mexe (fica guardado).
  function capaAnimada() {
    const capa = document.querySelector(".inicio__capa");
    if (!capa || capa.dataset.ligado) return;
    capa.dataset.ligado = "1";
    const botao = capa.querySelector(".inicio__pausa");
    const aplicar = (parada) => {
      capa.classList.toggle("inicio--parada", parada);
      if (botao) {
        botao.setAttribute("aria-pressed", String(parada));
        const texto = parada ? "Retomar as animações da capa" : "Parar as animações da capa";
        botao.setAttribute("aria-label", texto);
        botao.title = texto;
      }
    };
    let parada = false;
    try { parada = localStorage.getItem("tum-capa-parada") === "1"; } catch (e) { /* */ }
    aplicar(parada);
    if (botao) {
      botao.addEventListener("click", () => {
        parada = !parada;
        try { localStorage.setItem("tum-capa-parada", parada ? "1" : "0"); } catch (e) { /* */ }
        aplicar(parada);
      });
    }
  }

  // Ligação de outra página para uma âncora (em Instrumentos, «Braguesa» de
  // uma música → /musicas/x/#guias-braguesa): com a navegação instantânea, o
  // tema troca a âncora do endereço por uma da página de onde se veio antes de
  // este código correr, e a música abria no topo com o painel errado. Guarda-se
  // a âncora pedida no toque e repõe-se quando a página nova se monta.
  let ancoraPedida = null;
  document.addEventListener(
    "click",
    (e) => {
      const a = e.target.closest?.("a[href]");
      if (!a) return;
      const u = new URL(a.href, location.href);
      ancoraPedida =
        u.origin === location.origin && u.hash && u.pathname !== location.pathname
          ? { caminho: u.pathname, ancora: u.hash }
          : null;
    },
    true,
  );
  function reporAncora() {
    const pedida = ancoraPedida;
    ancoraPedida = null;
    if (pedida && pedida.caminho === location.pathname && location.hash !== pedida.ancora) {
      history.replaceState(history.state, "", pedida.ancora);
    }
  }

  function preparar() {
    reporAncora();
    acessibilidade();
    capaAnimada();
    musicaAberta();
    accaoDoNaipe();
    capaNoTopo();
    document.querySelectorAll(".musica-capa__disco:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      discoDaCapa(el);
    });
    paginaInicialPessoal();
    document.querySelectorAll(".video-youtube:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      videoYoutube(el);
    });
    document.querySelectorAll(".spotify:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      leitorSpotify(el);
    });
    document.querySelectorAll(".md-content audio:not([data-ligado]), .md-content video:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      prepararMedia(el);
    });
    document.querySelectorAll(".inicio__pesquisa:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      botaoDePesquisa(el);
    });
    document.querySelectorAll(".localizador:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      localizador(el);
    });
    document.querySelectorAll(".meu-instrumento:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      meuInstrumento(el);
    });
    document.querySelectorAll(".escolha-instrumento:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      escolhaDeInstrumento(el);
    });
    document.querySelectorAll(".por-instrumento[data-instrumento='vozes']:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      if (!el.parentElement.querySelector(".escolha-instrumento")) soAsVozes();
    });
    document.querySelectorAll("details.instrumento[data-instrumento]:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      ofertaDoInstrumento(el);
    });
    document.querySelectorAll(".filtro-musicas:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      filtroDosFestivais(el);
    });
    document.querySelectorAll(".lista-musicas:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      listaDeMusicas(el);
    });
    document.querySelectorAll(".festivais-anos:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      festivaisPorAno(el);
    });
    manterAncora();
    regresso = false;
  }

  // Quem chega a uma página por um endereço com âncora (#partitura,
  // #por-instrumento...) deve ficar nesse sítio. Mas o browser salta para lá
  // antes de a página acabar de se montar: a cifra é desenhada logo a seguir e
  // fica mais alta, o painel do instrumento guardado troca de lugar. O Chrome
  // corrige isto sozinho; o Safari (iPhone) não, e a âncora ia parar ao meio
  // da cifra. Por isso, nos primeiros segundos e enquanto a pessoa não mexer
  // na página, sempre que a altura muda volta-se a pôr a âncora no topo.
  //
  // Nesses acertos a página às vezes sobe (o próprio Safari, ao voltar à
  // âncora enquanto as imagens chegam, sobe 1 px) e o tema, que mostra
  // «Voltar ao topo» sempre que a página sobe, julgava que era a pessoa: o
  // botão ficava por cima do título a que se queria chegar. Enquanto a
  // âncora está presa, o botão não aparece; depois volta ao normal.
  let largarAncora = null;
  function festivaisPorAno(el) {
    const seccoes = [...el.querySelectorAll(".festivais-anos__seccao")];
    const links = [...el.querySelectorAll(".festivais-anos__nav a")];
    const campo = el.querySelector("input");
    const barra = el.querySelector(".festivais-anos__nav");
    const anoVivo = document.createElement("span");
    anoVivo.className = "festivais-anos__ano-vivo";
    anoVivo.setAttribute("aria-hidden", "true");
    el.append(anoVivo);
    let ponteiro = null;
    let escolhido = null;
    const marcar = (link) => links.forEach((a) => {
      if (a === link) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    });
    const irPara = (y) => {
      const visiveis = links.filter((a) => !a.hidden);
      const link = visiveis.find((a) => y < a.getBoundingClientRect().bottom) || visiveis.at(-1);
      if (!link || link === escolhido) return;
      const seccao = document.getElementById(link.hash.slice(1));
      if (!seccao) return;
      escolhido = link;
      const margem = parseFloat(getComputedStyle(seccao).scrollMarginTop) || 0;
      window.scrollTo({ top: seccao.getBoundingClientRect().top + scrollY - margem, behavior: "instant" });
      anoVivo.textContent = seccao.id.slice(4);
      marcar(link);
    };
    const largar = () => {
      const id = ponteiro;
      ponteiro = null;
      escolhido = null;
      el.classList.remove("festivais-anos--a-escolher");
      if (id !== null && barra.hasPointerCapture(id)) barra.releasePointerCapture(id);
    };
    barra.addEventListener("pointerdown", (e) => {
      if (!e.isPrimary || e.button !== 0) return;
      e.preventDefault();
      ponteiro = e.pointerId;
      barra.setPointerCapture(ponteiro);
      el.classList.add("festivais-anos--a-escolher");
      irPara(e.clientY);
    });
    barra.addEventListener("pointermove", (e) => {
      if (e.pointerId === ponteiro) irPara(e.clientY);
    });
    barra.addEventListener("pointerup", largar);
    barra.addEventListener("pointercancel", largar);
    barra.addEventListener("lostpointercapture", largar);
    // O teclado mantém as âncoras; o gesto já fez a deslocação.
    barra.addEventListener("click", (e) => { if (e.detail) e.preventDefault(); });
    const actuacoes = el.hasAttribute("data-actuacoes");
    let participacao = actuacoes ? "" : "a-concurso";
    const filtros = [...el.querySelectorAll(".festivais-anos__participacao button")];
    const atualizar = () => {
      const termos = paraProcura(campo.value).split(" ").filter(Boolean);
      const data = actuacoes && dataDaProcura(campo.value);
      let total = 0;
      seccoes.forEach((seccao, i) => {
        let n = 0;
        seccao.querySelectorAll("li[data-procura]").forEach((item) => {
          const corresponde = data ? item.dataset.data === data : termos.every((t) => item.dataset.procura.includes(t));
          item.hidden = (participacao && item.dataset.participacao !== participacao) || !corresponde;
          if (!item.hidden) n++;
        });
        seccao.hidden = n === 0;
        links[i].hidden = n === 0;
        const unidade = seccao.id === "ano-arquivo" ? "álbum" : (actuacoes ? (n === 1 ? "actuação" : "actuações") : (n === 1 ? "festival" : "festivais"));
        seccao.querySelector("h2 small").textContent = `${n} ${unidade}`;
        total += n;
      });
      el.querySelector(".festivais-anos__vazio").hidden = total > 0;
      el.querySelector("[role=status]").textContent = termos.length || participacao ? `${total} ${actuacoes ? (total === 1 ? "resultado encontrado" : "resultados encontrados") : (total === 1 ? "festival encontrado" : "festivais encontrados")}` : "";
    };
    campo.addEventListener("input", atualizar);
    filtros.forEach((botao) => botao.addEventListener("click", () => {
      participacao = botao.dataset.participacao;
      filtros.forEach((b) => b.setAttribute("aria-pressed", String(b === botao)));
      atualizar();
    }));
    // O observador acompanha a leitura sem manter listeners de scroll entre páginas.
    const observador = new IntersectionObserver((entradas) => {
      if (!el.isConnected) { observador.disconnect(); return; }
      const atual = entradas.find((entrada) => entrada.isIntersecting && !entrada.target.hidden);
      if (!atual || ponteiro !== null) return;
      marcar(links.find((a) => a.hash === `#${atual.target.id}`));
    }, { rootMargin: "-20% 0px -65% 0px" });
    seccoes.forEach((seccao) => observador.observe(seccao));
    atualizar();
  }

  function manterAncora() {
    largarAncora?.();
    const id = ancoraDoEndereco();
    const alvo = id ? destinoDaAncora(document.getElementById(id)) : null;
    if (!alvo || !("ResizeObserver" in window)) return;
    const gestos = ["touchstart", "wheel", "keydown", "mousedown"];
    const observador = new ResizeObserver(() => alvo.scrollIntoView({ block: "start" }));
    const topo = document.querySelector(".md-top");
    const esconderTopo = new MutationObserver(() => {
      if (topo.hidden) return;
      topo.hidden = true;
      topo.setAttribute("tabindex", "-1");
    });
    if (topo) esconderTopo.observe(topo, { attributes: true, attributeFilter: ["hidden"] });
    const largar = () => {
      observador.disconnect();
      esconderTopo.disconnect();
      gestos.forEach((g) => removeEventListener(g, largar));
      clearTimeout(prazo);
      largarAncora = null;
    };
    const prazo = setTimeout(largar, 3000);
    gestos.forEach((g) => addEventListener(g, largar, { passive: true }));
    observador.observe(document.body);
    largarAncora = largar;
  }

  if (typeof document$ !== "undefined") document$.subscribe(preparar);
  else document.addEventListener("DOMContentLoaded", preparar);
})();
