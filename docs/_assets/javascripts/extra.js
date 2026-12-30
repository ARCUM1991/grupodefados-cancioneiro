// O body é partilhado pela navegação instantânea: o palco pertence à cifra.
let palcoActual = null;
const terminarPalco = () => palcoActual?.sair({ navegacao: true });
window.addEventListener("popstate", terminarPalco);
window.addEventListener("pagehide", terminarPalco);
window.addEventListener("pageshow", (evento) => {
    if (evento.persisted) prepararPalcoRepertorio();
});
document$.subscribe(() => {
    if (palcoActual && !palcoActual.cifra.isConnected) terminarPalco();
});

// Só as páginas abertas pelo alinhamento podem retomar o palco.
// O parâmetro viaja nas ligações do concerto, nunca nas preferências globais.
function prepararPalcoRepertorio() {
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", prepararPalcoRepertorio, { once: true });
        return;
    }
    const artigo = document.querySelector(".ordem-actuacao")?.closest("article");
    if (!artigo || artigo.querySelector(".palco-nav")) return;
    if (!artigo.querySelector(".cifra-barra__palco, .chords")) {
        // Uma peça instrumental sem cifra continua a ter lugar no alinhamento.
        const aviso = document.createElement("p");
        aviso.className = "palco-sem-cifra";
        aviso.textContent = "Sem cifra disponível.";
        (artigo.querySelector(".musica-accoes, .musica-capa__fim") || artigo.querySelector("h1")).after(aviso);
        barraDaCifra(aviso, null);
    }
    const botao = artigo.querySelector(".cifra-barra__palco");
    if (new URL(location.href).searchParams.get("palco") === "1" && !palcoActual) {
        botao?.click();
        // A navegação instantânea remove a ligação focada. Anunciar a nova
        // posição, sem deixar o foco numa ligação que o pedal possa activar.
        const topo = artigo.querySelector(".palco-nav");
        if (topo && document.activeElement === document.body) {
            topo.tabIndex = -1;
            topo.focus({ preventScroll: true });
        }
    }
}

function activarNavegacaoPalco(cifra) {
    const artigo = cifra.closest("article");
    const nav = artigo?.querySelector(".ordem-actuacao");
    if (!nav) return null;

    const url = new URL(location.href);
    url.searchParams.set("palco", "1");
    history.replaceState(history.state, "", url);

    const topo = nav.cloneNode(true);
    topo.classList.add("palco-nav");
    const titulo = artigo.querySelector("h1").textContent.replace("¶", "").trim();
    const centro = topo.querySelector(".ordem-actuacao__lista");
    centro.querySelector("span").textContent = titulo;
    topo.setAttribute("aria-label", `Modo palco, ${titulo}, ${centro.querySelector("b").textContent}`);
    // O nome acessível inclui o título e a posição exactamente como se lêem.
    const accao = document.createElement("span");
    accao.className = "md-visually-hidden";
    accao.textContent = "Ver repertório";
    centro.append(accao);
    for (const a of topo.querySelectorAll("a[rel]")) {
        a.title = a.lastChild.textContent;
    }
    nav.after(topo);
    const destinos = artigo.querySelectorAll('.ordem-actuacao a[rel="prev"], .ordem-actuacao a[rel="next"]');
    for (const a of destinos) {
        const destino = new URL(a.href);
        destino.searchParams.set("palco", "1");
        a.href = destino;
    }
    return (navegacao) => {
        topo.remove();
        if (!artigo.isConnected) return;
        for (const a of destinos) {
            const destino = new URL(a.href);
            destino.searchParams.delete("palco");
            a.href = destino;
        }
        // A mudança de página deve preservar o modo palco no histórico.
        if (!navegacao) {
            const actual = new URL(location.href);
            actual.searchParams.delete("palco");
            history.replaceState(history.state, "", actual);
        }
    };
}

// Imagens que abrem ampliadas (cartazes, partituras): o plugin glightbox só
// lhes põe o endereço no primeiro carregamento. Com a navegação instantânea do
// tema, as páginas seguintes ficavam com <a class="glightbox"> sem href: tocar
// no cartaz abria o visualizador a carregar para sempre e dava erros. Esta
// subscrição corre antes do lightbox.reload() do plugin (este ficheiro carrega
// antes do script dele), por isso o reload já encontra os endereços.
document$.subscribe(() => {
    document.querySelectorAll("a.glightbox:not([href])").forEach((a) => {
        const img = a.querySelector("img");
        const src = img && (img.dataset.src || img.getAttribute("src"));
        if (src) a.href = new URL(src, location.href).href;
    });
});

function leituraSimples(elemento, texto) {
    elemento.textContent = texto;
    elemento.classList.add("cifra-simples");
    const aviso = document.createElement("div");
    aviso.className = "cifra-aviso";
    aviso.setAttribute("role", "status");
    aviso.textContent = "Leitura simples. Não foi possível carregar o leitor.";
    const tentar = document.createElement("button");
    tentar.type = "button";
    tentar.textContent = "Tentar de novo";
    tentar.addEventListener("click", () => location.reload());
    aviso.append(tentar);
    const artigo = elemento.closest("article");
    const pdf = artigo?.querySelector('.leitor-pdf[data-src*="cifra"]') || artigo?.querySelector(".leitor-pdf[data-src]");
    if (pdf) {
        const descarregar = document.createElement("a");
        descarregar.href = pdf.dataset.src;
        descarregar.download = "";
        descarregar.textContent = "Descarregar PDF";
        descarregar.title = pdf.dataset.titulo || "Documento PDF";
        aviso.append(descarregar);
    }
    elemento.before(aviso);
}

document$.subscribe(() => {
    // MarkdownItChords processing
    // A navegação do repertório é montada por fados.js no mesmo ciclo.
    // Em palco, preparar a cifra antes de o navegador pintar a página normal.
    const preparar = new URLSearchParams(location.search).get("palco") === "1" ? queueMicrotask : setTimeout;
    preparar(() => {
        // Remove <mark> tags from chords that are already highlighted
        document
            .querySelectorAll(".chords mark[data-md-highlight], .diagrams mark[data-md-highlight]")
            .forEach((mark) => {
                const chordRegex = /^\[?[A-G][#b]?(m|dim|aug|sus|maj|min|°)?(7|9|11|13|6)?(b5|#5|b9|#9|add9|add11)?(\/[A-G][#b]?(m|dim|aug|sus|maj|min|°)?)?\]?$/i;

                // Extract the last section of the previous sibling up to the last `[`
                const previousText = mark.previousSibling?.nodeType === Node.TEXT_NODE
                    ? mark.previousSibling.textContent.trim().split('[').pop()
                    : "";

                // Extract the first section of the next sibling up to the first `]`
                const nextText = mark.nextSibling?.nodeType === Node.TEXT_NODE
                    ? mark.nextSibling.textContent.trim().split(']')[0]
                    : "";

                // Combine extracted text with the <mark> text content
                const siblingsText = `[${previousText}${mark.textContent.trim()}${nextText}]`;

                // Check if the combined text exactly matches the chord regex
                if (chordRegex.test(siblingsText)) {
                    mark.replaceWith(...mark.childNodes); // Remove <mark> but keep text
                }
            });

        let md;
        document.querySelectorAll(".chords, .diagrams").forEach((element) => {
            if (element.dataset.fonte !== undefined) return; // já tratado
            // Guarda-se o texto original para poder transpor sem perder nada.
            const texto = element.textContent;
            element.dataset.fonte = element.innerHTML;
            try {
                if (!window.markdownit || !window.markdownItChords) return leituraSimples(element, texto);
                md ||= window.markdownit("commonmark").use(window.markdownItChords);
                element.innerHTML = md.render(element.dataset.fonte);
                if (element.classList.contains("chords")) barraDaCifra(element, md);
                aplicarNotacao(element);
            } catch (erro) {
                console.warn("Leitor de cifra indisponível", erro);
                leituraSimples(element, texto);
            } finally {
                element.classList.add("cifra-pronta");
            }
        });
        aplicarNotacaoGlobal();
        prepararPalcoRepertorio();
    });
});

/* ------------------------------------------------------------------
 * Cifras: transpor o tom e manter o ecrã ligado durante o ensaio
 * ------------------------------------------------------------------ */

const NOTAS_SUSTENIDOS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const NOTAS_BEMOIS = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"];
// Sem preferência no original, usam-se os nomes mais comuns: Eb, Ab e Bb, mas C# e F#.
const NOTAS_COMUNS = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];
// [Am7/G|x02010] -> nota, resto, baixo, diagrama
const ACORDE = /\[([A-G][#b]?)([^\]\/|]*)(?:\/([A-G][#b]?))?(\|[^\]]*)?\]/g;

function transporNota(nota, meiosTons, escala) {
    let i = NOTAS_SUSTENIDOS.indexOf(nota);
    if (i < 0) i = NOTAS_BEMOIS.indexOf(nota);
    if (i < 0) return nota;
    return escala[(((i + meiosTons) % 12) + 12) % 12];
}

function transporCifra(fonte, meiosTons) {
    if (!meiosTons) return fonte;
    // Noutro tom usam-se os nomes habituais (E♭, A♭, B♭; C♯, F♯), não a grafia
    // do tom original: um E7 subido dois meios tons é F♯7, não G♭7.
    const escala = NOTAS_COMUNS;
    return fonte.replace(ACORDE, (_, nota, resto, baixo) => {
        // O diagrama de dedos deixa de valer noutro tom: sai.
        const novoBaixo = baixo ? "/" + transporNota(baixo, meiosTons, escala) : "";
        return `[${transporNota(nota, meiosTons, escala)}${resto}${novoBaixo}]`;
    });
}

// Lê e grava preferências sem falhar em modo privado.
const preferencia = {
    ler(chave, omissao) {
        try {
            const v = localStorage.getItem(chave);
            return v === null ? omissao : v;
        } catch (e) {
            return omissao;
        }
    },
    gravar(chave, valor) {
        try {
            localStorage.setItem(chave, valor);
        } catch (e) {
            /* sem armazenamento: vale só nesta página */
        }
    },
};

const TAMANHOS_LETRA = [0.8, 0.9, 1, 1.1, 1.25, 1.4, 1.6]; // rem (1rem = 20px no tema)
const ICONE = {
    menos: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 11h14v2H5z"/></svg>',
    mais: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z"/></svg>',
    palco: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5h5v2H7v3H5zm9 0h5v5h-2V7h-3zM5 14h2v3h3v2H5zm12 3v-3h2v5h-5v-2z"/></svg>',
    sair: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5h2v5H5V8h3zm6 0h2v3h3v2h-5zM5 14h5v5H8v-3H5zm9 0h5v2h-3v3h-2z"/></svg>',
    ecra: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 7a5 5 0 1 1 0 10 5 5 0 0 1 0-10m0-5 2.39 3.42a7 7 0 0 0-4.78 0zM3.34 7l4.15-.36a7 7 0 0 0-2.39 4.14zM3.36 17l1.75-3.79a7 7 0 0 0 2.39 4.15zM20.65 7l-1.77 3.79a7 7 0 0 0-2.38-4.15zM20.64 17l-4.14.36a7 7 0 0 0 2.38-4.16zM12 22l-2.41-3.44a7 7 0 0 0 4.82 0z"/></svg>',
};

let notacaoAcordes = preferencia.ler("tum-acordes-notacao", "letras");
const NOMES_NOTAS = { C: "Dó", D: "Ré", E: "Mi", F: "Fá", G: "Sol", A: "Lá", B: "Si" };
const nomesOriginais = new WeakMap();

function nomeNaNotacao(acorde) {
    return notacaoAcordes === "solfejo"
        ? acorde.replace(/(^|\/)([A-G])/g, (_, prefixo, nota) => prefixo + NOMES_NOTAS[nota])
        : acorde;
}

// Só os nomes dos acordes: conserva expoentes, diagramas e toda a letra.
function aplicarNotacao(raiz) {
    raiz.querySelectorAll(".chord .name").forEach((nome) => {
        nome.childNodes.forEach((no) => {
            if (no.nodeType !== Node.TEXT_NODE) return;
            if (!nomesOriginais.has(no)) nomesOriginais.set(no, no.textContent);
            no.textContent = nomeNaNotacao(nomesOriginais.get(no));
        });
    });
}

// Elementos sem cifra (capas, cartões, grupos por tom e tabelas de teoria).
function aplicarNotacaoGlobal() {
    aplicarNotacao(document);
    document.querySelectorAll("[data-nota], .lista-musicas__tom, .musica-capa__factos dd").forEach((el) => {
        if (el.matches(".musica-capa__factos dd") && !["Tom", "Cifra em"].includes(el.previousElementSibling?.textContent)) return;
        if (!el.hasAttribute("data-nota")) el.dataset.nota = el.textContent;
        el.textContent = nomeNaNotacao(el.dataset.nota);
        if (el.classList.contains("lista-musicas__tom")) el.style.setProperty("--tom-caracteres", String(el.textContent.length));
    });
    document.querySelectorAll("[data-tom]").forEach((el) => {
        if (!el.hasAttribute("data-tom-original")) el.dataset.tomOriginal = el.dataset.tom;
        el.dataset.tom = nomeNaNotacao(el.dataset.tomOriginal);
    });
}

document$.subscribe(() => {
    // O cabeçalho permanece entre navegações instantâneas; instala uma só vez.
    if (!document.querySelector(".configuracoes")) {
        const modelo = document.querySelector("#configuracoes-modelo");
        const cabecalho = document.querySelector(".md-header__inner");
        if (modelo && cabecalho) {
            cabecalho.insertBefore(modelo.content.cloneNode(true), cabecalho.querySelector("[data-md-component='palette'], .md-search"));
            const painel = cabecalho.querySelector(".configuracoes");
            const select = painel.querySelector("#notacao-acordes");
            select.value = notacaoAcordes === "solfejo" ? "solfejo" : "letras";
            select.addEventListener("change", () => {
                notacaoAcordes = select.value;
                preferencia.gravar("tum-acordes-notacao", notacaoAcordes);
                document.querySelectorAll(".cifra").forEach((c) => c.dispatchEvent(new Event("notacao")));
                aplicarNotacaoGlobal();
            });
            document.addEventListener("click", (e) => {
                if (!painel.contains(e.target)) painel.open = false;
            });
            painel.addEventListener("keydown", (e) => {
                if (e.key === "Escape") {
                    painel.open = false;
                    painel.querySelector("summary").focus();
                }
            });
        }
    }
});

function nomeLegivel(acorde) {
    return nomeNaNotacao(acorde).replace(/b/g, "♭").replace(/#/g, "♯");
}

// Acordes distintos, pela ordem em que aparecem.
function acordesDaFonte(fonte) {
    const vistos = [];
    for (const m of fonte.matchAll(ACORDE)) {
        const nome = m[0].slice(1, -1).split("|")[0];
        if (nome && !vistos.includes(nome)) vistos.push(nome);
    }
    return vistos;
}

// Um nome de acorde escrito sem parênteses rectos, como palavra inteira ("Am",
// "E7", "D/F#"). Só assim: palavras da letra que começam por A–G ("Fico", "E",
// "Dança") não são acordes.
const ACORDE_SOLTO = /(^|\s)[A-G][♭♯#b]?(?:maj|min|m|dim|aug|sus|add|°|º|\+)?\d*(?:\([^)]*\))?(?:\/[A-G][♭♯#b]?)?(?=\s|$)/g;

// Marca secções ("INSTRUMENTAL", "REFRÃO") e linhas só de tempos ("-- -- --").
function marcarEstrutura(cifra) {
    cifra.querySelectorAll("p").forEach((p) => {
        const texto = p.textContent.replace(/\s+/g, " ").trim();
        const temAcordes = p.querySelector(".chord");
        // o texto da linha sem os acordes desenhados (no textContent o nome do
        // acorde fica colado à palavra seguinte: "B7Fico")
        const semAcordes = p.cloneNode(true);
        semAcordes.querySelectorAll(".chord").forEach((c) => c.remove());
        const resto = semAcordes.textContent.replace(/\s+/g, " ").trim();
        if (!temAcordes && texto && texto.length < 40 && texto === texto.toUpperCase() && /[A-ZÀ-Ú]/.test(texto)) {
            p.classList.add("cifra-seccao");
        } else if (texto && /^[-–—\s|‖:.()x0-9]*$/i.test(resto.replace(ACORDE_SOLTO, "$1"))) {
            p.classList.add("cifra-tempos");
            // só acordes, sem tempos ("--") nem outro texto: cada acorde numa casa
            // da mesma largura
            if (temAcordes && !resto) p.classList.add("cifra-so-acordes");
        }
    });
}

// A largura de um símbolo absoluto não participa na quebra da linha. Cada
// acorde e a parte da palavra a que pertence passam a formar uma unidade.
// O navegador mede o maior dos dois mesmo ao rodar ou mudar de tamanho.
function agruparAcordes(cifra) {
    cifra.querySelectorAll("p:not(.cifra-tempos) .chord:not(.diagram)").forEach((acorde) => {
        const grupo = document.createElement("span");
        grupo.className = "cifra-silaba";
        const texto = acorde.nextSibling;
        acorde.before(grupo);
        grupo.append(acorde);
        if (texto?.nodeType === Node.TEXT_NODE) {
            const parte = texto.data.match(/^\S+/)?.[0];
            if (parte) {
                if (parte.length < texto.length) texto.splitText(parte.length);
                grupo.append(texto);
            }
        }
    });
}

// Alternativa por teclado para conteúdos excepcionais, como diagramas.
function verificarLarguraCifra(cifra) {
    if (!cifra.isConnected || !cifra.classList.contains("cifra")) return;
    if (cifra.scrollWidth > cifra.clientWidth) {
        cifra.tabIndex = 0;
        cifra.setAttribute("role", "region");
        cifra.setAttribute("aria-label", "Cifra com deslocação horizontal");
    } else {
        cifra.removeAttribute("tabindex");
        cifra.removeAttribute("role");
        cifra.removeAttribute("aria-label");
    }
}

function barraDaCifra(cifra, md) {
    const semCifra = md === null;
    if (!semCifra && !/\[[A-G]/.test(cifra.dataset.fonte)) return;
    // Exemplos dentro de caixas recolhidas (ex.: guia de contribuição): só o aspecto.
    if (cifra.closest("details")) {
        marcarEstrutura(cifra);
        return;
    }
    if (!semCifra) cifra.classList.add("cifra");
    // O tom escolhido fica guardado por música.
    const chaveTom = "tum-tom:" + location.pathname;
    let meiosTons = Number(preferencia.ler(chaveTom, "0")) || 0;
    let bloqueio = null;
    let emPalco = false;
    let tamanho = Number(preferencia.ler("tum-cifra-tamanho", "2"));
    // Só a actuação deste separador partilha o tamanho escolhido em palco.
    const actuacao = new URLSearchParams(location.search).get("actuacao");
    const chavePalco = actuacao && "gf-palco-letra:" + actuacao;

    const botao = (html, titulo, classe = "") => {
        const b = document.createElement("button");
        b.type = "button";
        b.innerHTML = html;
        b.title = titulo;
        b.setAttribute("aria-label", titulo);
        if (classe) b.className = classe;
        return b;
    };
    const grupo = (rotulo) => {
        const g = document.createElement("div");
        g.className = "cifra-barra__grupo";
        g.setAttribute("role", "group");
        g.setAttribute("aria-label", rotulo);
        return g;
    };
    // Acordes da música, por cima da cifra
    const lista = document.createElement("div");
    lista.className = "cifra-acordes";
    lista.setAttribute("role", "group");
    lista.setAttribute("aria-label", "Acordes desta música");

    // Barra de ferramentas: fica presa ao fundo do ecrã enquanto se lê a cifra
    const barra = document.createElement("div");
    barra.className = "cifra-barra";
    barra.setAttribute("role", "group");
    barra.setAttribute("aria-label", "Ferramentas da cifra");

    const gTom = grupo("Tom");
    const descer = botao(ICONE.menos, "Descer meio tom");
    const tom = botao("", "Repor tom original", "cifra-barra__valor cifra-barra__tom");
    tom.setAttribute("aria-live", "polite");
    const subir = botao(ICONE.mais, "Subir meio tom");
    gTom.append(descer, tom, subir);

    const gLetra = grupo("Tamanho da letra");
    const menor = botao('<span aria-hidden="true">A</span>', "Letra mais pequena", "cifra-barra__a-menor");
    const maior = botao('<span aria-hidden="true">A</span>', "Letra maior", "cifra-barra__a-maior");
    gLetra.append(menor, maior);

    const gPalco = grupo("Modo palco");
    const rotuloPalco = semCifra ? "Modo palco" : "Modo palco com letra maior e deslocamento automático opcional";
    const palco = botao(ICONE.palco, rotuloPalco, "cifra-barra__palco");
    palco.setAttribute("aria-pressed", "false");
    gPalco.append(palco);

    const gAuto = grupo("Auto-scroll");
    gAuto.classList.add("cifra-barra__auto");
    const iconeTocar = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>';
    const iconePausa = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 5h4v14H6zm8 0h4v14h-4z"/></svg>';
    const auto = botao(iconeTocar, "Iniciar auto-scroll", "cifra-barra__auto-toggle");
    auto.setAttribute("aria-pressed", "false");
    const velocidade = document.createElement("input");
    velocidade.type = "range";
    velocidade.min = "0.25";
    velocidade.max = "3";
    velocidade.step = "0.25";
    velocidade.value = String(Math.min(3, Math.max(0.25, Number(preferencia.ler("gf-auto-scroll", "1")) || 1)));
    velocidade.setAttribute("aria-label", "Velocidade do auto-scroll");
    const valorVelocidade = document.createElement("span");
    valorVelocidade.className = "cifra-barra__auto-velocidade";
    const ajustarVelocidade = () => {
        valorVelocidade.textContent = Number(velocidade.value).toLocaleString("pt-PT") + "×";
        velocidade.setAttribute("aria-valuetext", valorVelocidade.textContent);
        preferencia.gravar("gf-auto-scroll", velocidade.value);
    };
    velocidade.addEventListener("input", ajustarVelocidade);
    ajustarVelocidade();
    gAuto.append(auto, velocidade, valorVelocidade);
    const estadoEcra = document.createElement("span");
    estadoEcra.className = "cifra-barra__ecra";
    estadoEcra.setAttribute("role", "status");
    barra.append(gTom, gLetra, gPalco, gAuto, estadoEcra);

    let autoActivo = false;
    let frameAuto = 0;
    let ultimoFrame = null;
    let posicaoAuto = 0;
    const pararAuto = () => {
        autoActivo = false;
        cancelAnimationFrame(frameAuto);
        ultimoFrame = null;
        auto.innerHTML = iconeTocar;
        auto.setAttribute("aria-pressed", "false");
        auto.setAttribute("aria-label", auto.title = "Iniciar auto-scroll");
    };
    const avancarAuto = (agora) => {
        if (!autoActivo || !emPalco || !cifra.isConnected || document.hidden) return pararAuto();
        if (ultimoFrame !== null) {
            const delta = Math.min(agora - ultimoFrame, 100) / 1000;
            const limite = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
            posicaoAuto = Math.min(limite, posicaoAuto + delta * 12 * Number(velocidade.value));
            window.scrollTo({ top: posicaoAuto, behavior: "instant" });
            if (posicaoAuto >= limite) return pararAuto();
        }
        ultimoFrame = agora;
        frameAuto = requestAnimationFrame(avancarAuto);
    };
    auto.addEventListener("click", () => {
        if (autoActivo) return pararAuto();
        if (!emPalco) return;
        autoActivo = true;
        posicaoAuto = window.scrollY;
        ultimoFrame = null;
        auto.innerHTML = iconePausa;
        auto.setAttribute("aria-pressed", "true");
        auto.setAttribute("aria-label", auto.title = "Pausar auto-scroll");
        frameAuto = requestAnimationFrame(avancarAuto);
    });
    const actualizarTamanho = () => {
        tamanho = Math.min(Math.max(tamanho, 0), TAMANHOS_LETRA.length - 1);
        cifra.style.setProperty("--cifra-tamanho", TAMANHOS_LETRA[tamanho] + "rem");
        requestAnimationFrame(() => verificarLarguraCifra(cifra));
        menor.disabled = tamanho === 0;
        maior.disabled = tamanho === TAMANHOS_LETRA.length - 1;
        if (!emPalco) preferencia.gravar("tum-cifra-tamanho", String(tamanho));
        else if (chavePalco && !semCifra) {
            try { sessionStorage.setItem(chavePalco, String(tamanho)); }
            catch { /* armazenamento indisponível */ }
        }
    };
    const actualizar = () => {
        const fonte = transporCifra(cifra.dataset.fonte, meiosTons);
        cifra.innerHTML = md.render(fonte);
        marcarEstrutura(cifra);
        agruparAcordes(cifra);
        aplicarNotacao(cifra);
        requestAnimationFrame(() => verificarLarguraCifra(cifra));
        const acordes = acordesDaFonte(fonte);
        lista.innerHTML = "";
        acordes.forEach((a) => {
            const s = document.createElement("span");
            s.textContent = nomeLegivel(a);
            lista.append(s);
        });
        const base = cifra.dataset.tomBase;
        const tomAtual = base ? transporCifra(`[${base}]`, meiosTons).slice(1, -1) : acordes[0];
        const primeiro = tomAtual ? nomeLegivel(tomAtual) : "";
        tom.innerHTML = "";
        tom.append(primeiro);
        if (meiosTons !== 0) {
            const desvio = document.createElement("small");
            desvio.textContent = `${meiosTons > 0 ? "+" : "−"}${Math.abs(meiosTons)}`;
            tom.append(desvio);
        }
        const distancia = Math.abs(meiosTons);
        const desvio = distancia ? `${distancia} ${distancia === 1 ? "meio tom" : "meios tons"} ${meiosTons > 0 ? "acima" : "abaixo"} do original. ` : "";
        if (!base) {
            const estimativa = document.createElement("span");
            estimativa.className = "cifra-barra__estimado";
            estimativa.textContent = "Est.";
            tom.append(" ", estimativa);
        }
        tom.title = (base ? "" : "Tom estimado. ") + desvio + "Repor tom original";
        tom.setAttribute("aria-label", `${tom.textContent}, ${tom.title}`);
        tom.classList.toggle("cifra-barra__tom--mudado", meiosTons !== 0);
    };

    if (!semCifra) cifra.addEventListener("notacao", actualizar);

    const mudarTom = (delta) => {
        meiosTons = ((meiosTons + delta + 6 + 12) % 12) - 6; // entre −6 e +5
        preferencia.gravar(chaveTom, String(meiosTons));
        actualizar();
    };
    descer.addEventListener("click", () => mudarTom(-1));
    subir.addEventListener("click", () => mudarTom(1));
    tom.addEventListener("click", () => {
        meiosTons = 0;
        preferencia.gravar(chaveTom, "0");
        actualizar();
    });
    menor.addEventListener("click", () => {
        tamanho--;
        actualizarTamanho();
    });
    maior.addEventListener("click", () => {
        tamanho++;
        actualizarTamanho();
    });

    // O navegador pode recusar o pedido ou revogá-lo a meio da leitura.
    const semBloqueio = "O ecrã pode apagar-se";
    let sessao = null;
    const pedirEcra = async () => {
        if (bloqueio) return;
        const actual = sessao;
        estadoEcra.textContent = "A tentar manter o ecrã ligado…";
        try {
            if (!navigator.wakeLock) {
                estadoEcra.textContent = semBloqueio;
                return;
            }
            const pedido = await navigator.wakeLock.request("screen");
            if (actual !== sessao || !cifra.isConnected || bloqueio) {
                await pedido.release();
                return;
            }
            bloqueio = pedido;
            estadoEcra.textContent = "Ecrã mantido ligado";
            pedido.addEventListener("release", () => {
                if (bloqueio !== pedido) return;
                bloqueio = null;
                estadoEcra.textContent = semBloqueio;
            }, { once: true });
        } catch {
            if (actual === sessao && !bloqueio) estadoEcra.textContent = semBloqueio;
        }
    };

    // Modo palco: é a própria página que esconde os restantes elementos.
    let esquemaAntes = null;
    let tamanhoAntes = null;
    let limparNavegacao = null;
    const sairDoPalco = ({ navegacao = false } = {}) => {
        if (!emPalco) return;
        pararAuto();
        emPalco = false;
        limparNavegacao?.(navegacao);
        limparNavegacao = null;
        if (palcoActual?.cifra === cifra) palcoActual = null;
        document.body.classList.remove("palco");
        if (esquemaAntes !== null) document.body.setAttribute("data-md-color-scheme", esquemaAntes);
        if (tamanhoAntes !== null) {
            tamanho = tamanhoAntes;
            actualizarTamanho();
        }
        palco.innerHTML = ICONE.palco;
        palco.setAttribute("aria-pressed", "false");
        palco.setAttribute("aria-label", palco.title = rotuloPalco);
        sessao.abort();
        sessao = null;
        if (bloqueio) bloqueio.release().catch(() => {});
        bloqueio = null;
        estadoEcra.textContent = "";
        if (!navegacao && cifra.isConnected) (semCifra ? palco : cifra).scrollIntoView({ block: "start" });
    };
    const entrarNoPalco = () => {
        terminarPalco();
        palcoActual = { cifra, sair: sairDoPalco };
        emPalco = true;
        limparNavegacao = activarNavegacaoPalco(cifra);
        esquemaAntes = document.body.getAttribute("data-md-color-scheme");
        tamanhoAntes = tamanho;
        document.body.setAttribute("data-md-color-scheme", "slate");
        document.body.classList.add("palco");
        tamanho = Math.min(tamanho + 2, TAMANHOS_LETRA.length - 1);
        if (chavePalco) {
            try {
                const anterior = sessionStorage.getItem(chavePalco);
                if (anterior !== null && Number.isInteger(+anterior)) tamanho = Number(anterior);
            } catch { /* usar o aumento habitual */ }
        }
        actualizarTamanho();
        palco.innerHTML = ICONE.sair;
        palco.setAttribute("aria-pressed", "true");
        palco.setAttribute("aria-label", palco.title = "Sair do modo palco");
        sessao = new AbortController();
        const { signal } = sessao;
        window.addEventListener("keydown", tecladoPalco, { signal });
        // O gesto manual tem prioridade sobre o avanço automático.
        window.addEventListener("wheel", pararAuto, { signal, passive: true });
        window.addEventListener("touchmove", pararAuto, { signal, passive: true });
        document.addEventListener("visibilitychange", () => {
            if (document.hidden) pararAuto();
            else pedirEcra();
        }, { signal });
        pedirEcra();
        window.scrollTo(0, 0);
    };
    palco.addEventListener("click", (e) => {
        if (emPalco) return sairDoPalco();
        entrarNoPalco();
        // Com o dedo ou o rato, o foco sai do botão: um pedal que envie espaço
        // vira a página em vez de carregar em "Sair". Com o teclado (detail 0),
        // o foco fica, e Enter ou espaço voltam a sair.
        if (e.detail > 0) palco.blur();
    });

    // Teclado e pedais (os pedais de virar página enviam setas ou espaço):
    // no palco, avançam ou recuam quase um ecrã.
    // Enter e espaço num botão ou ligação com foco (o "Sair", o tom) fazem o
    // que o botão faz; as setas viram sempre a página. Quem pediu menos
    // movimento no sistema vê o salto sem animação.
    const calmo = window.matchMedia("(prefers-reduced-motion: reduce)");
    const tecladoPalco = (e) => {
        if (e.key === "Escape") {
            e.preventDefault();
            sairDoPalco();
            palco.focus({ preventScroll: true });
            return;
        }
        if (e.target instanceof HTMLElement && e.target.matches("input, textarea, select")) return;
        if (e.target === cifra && ["ArrowLeft", "ArrowRight"].includes(e.key)) return;
        // Deixar linhas em comum entre páginas, mesmo com as duas barras fixas.
        const topo = document.querySelector(".palco-nav")?.offsetHeight || 0;
        const fundo = barra.offsetHeight + (parseFloat(getComputedStyle(barra).bottom) || 0);
        const salto = Math.max(1, Math.round((window.innerHeight - topo - fundo) * 0.9));
        const movimento = calmo.matches ? "auto" : "smooth";
        const activa = e.target instanceof HTMLElement && e.target.matches("button, a[href], summary");
        if ((e.key === " " || e.key === "Enter") && activa) return;
        if (["ArrowDown", "ArrowRight", "PageDown", "ArrowUp", "ArrowLeft", "PageUp", " ", "Enter"].includes(e.key)) pararAuto();
        if (["ArrowDown", "ArrowRight", "PageDown", " ", "Enter"].includes(e.key)) {
            e.preventDefault();
            window.scrollBy({ top: salto, behavior: movimento });
        } else if (["ArrowUp", "ArrowLeft", "PageUp"].includes(e.key)) {
            e.preventDefault();
            window.scrollBy({ top: -salto, behavior: movimento });
        }
    };

    let espera = 0;
    window.addEventListener("resize", () => {
        clearTimeout(espera);
        espera = setTimeout(() => cifra.isConnected && verificarLarguraCifra(cifra), 150);
    });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => verificarLarguraCifra(cifra));

    // A lista de acordes, a cifra e a barra ficam num bloco só: a barra é
    // "sticky" dentro dele e só aparece enquanto a cifra está no ecrã (antes,
    // presa ao artigo inteiro, tapava o topo da página nos telemóveis pequenos).
    const bloco = document.createElement("div");
    bloco.className = "cifra-bloco";
    cifra.before(bloco);
    if (semCifra) {
        gTom.remove();
        gLetra.remove();
        gAuto.remove();
        barra.setAttribute("aria-label", "Modo palco");
        bloco.append(cifra, barra);
        return;
    }
    bloco.append(lista, cifra, barra);
    if ((cifra.dataset.fonte.match(/\n\s*\n/g) || []).length > 24) cifra.classList.add("cifra--longa");
    actualizarTamanho();
    actualizar();
}
