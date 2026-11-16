document$.subscribe(() => {
    // MarkdownItChords processing
    setTimeout(() => {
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


        const md = window.markdownit("commonmark").use(window.markdownItChords);

        // Process elements with the "chords" class
        document.querySelectorAll(".chords, .diagrams").forEach((element) => {
            if (element.dataset.fonte !== undefined) return; // já tratado
            // Guarda-se o texto original para poder transpor sem perder nada.
            element.dataset.fonte = element.innerHTML;
            element.innerHTML = md.render(element.dataset.fonte);
            if (element.classList.contains("chords")) barraDaCifra(element, md);
            // Até aqui a cifra estava escondida (ver extra.css): aparece já desenhada.
            element.classList.add("cifra-pronta");
        });
    }, 0); // Wait for the page to load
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
const VELOCIDADES = [12, 20, 30, 42, 58, 80]; // píxeis por segundo
const ICONE = {
    menos: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 11h14v2H5z"/></svg>',
    mais: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z"/></svg>',
    rolar: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.14v14l11-7z"/></svg>',
    parar: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zm6 0h4v14h-4z"/></svg>',
    ecra: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 7a5 5 0 1 1 0 10 5 5 0 0 1 0-10m0-5 2.39 3.42a7 7 0 0 0-4.78 0zM3.34 7l4.15-.36a7 7 0 0 0-2.39 4.14zM3.36 17l1.75-3.79a7 7 0 0 0 2.39 4.15zM20.65 7l-1.77 3.79a7 7 0 0 0-2.38-4.15zM20.64 17l-4.14.36a7 7 0 0 0 2.38-4.16zM12 22l-2.41-3.44a7 7 0 0 0 4.82 0z"/></svg>',
};

function nomeLegivel(acorde) {
    return acorde.replace(/b/g, "♭").replace(/#/g, "♯");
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

// Marca secções ("INSTRUMENTAL", "REFRÃO") e linhas só de tempos ("-- -- --").
function marcarEstrutura(cifra) {
    cifra.querySelectorAll("p").forEach((p) => {
        const texto = p.textContent.replace(/\s+/g, " ").trim();
        const temAcordes = p.querySelector(".chord");
        if (!temAcordes && texto && texto.length < 40 && texto === texto.toUpperCase() && /[A-ZÀ-Ú]/.test(texto)) {
            p.classList.add("cifra-seccao");
        } else if (/^[-–—\s|.()x0-9]+$/i.test(texto.replace(/[A-G][♭♯]?\S*/g, ""))) {
            p.classList.add("cifra-tempos");
        }
    });
}

// Acordes seguidos muito próximos sobrepõem-se (a letra é proporcional):
// afasta-se o seguinte o suficiente para caberem lado a lado.
function afastarAcordes(cifra) {
    cifra.querySelectorAll(".chord").forEach((c) => (c.style.marginLeft = ""));
    cifra.querySelectorAll("p:not(.cifra-tempos)").forEach((p) => {
        let fimAnterior = -Infinity;
        let topoAnterior = null;
        p.querySelectorAll(".chord:not(.diagram) .inner").forEach((inner) => {
            const r = inner.getBoundingClientRect();
            // noutra linha visual (texto que quebrou): recomeça
            if (topoAnterior !== null && Math.abs(r.top - topoAnterior) > 4) fimAnterior = -Infinity;
            const folga = fimAnterior + 6 - r.left;
            if (folga > 0) {
                const acorde = inner.closest(".chord");
                acorde.style.marginLeft = folga + "px";
                const r2 = inner.getBoundingClientRect();
                fimAnterior = r2.right;
                topoAnterior = r2.top;
            } else {
                fimAnterior = r.right;
                topoAnterior = r.top;
            }
        });
    });
}

function barraDaCifra(cifra, md) {
    if (!/\[[A-G]/.test(cifra.dataset.fonte)) return;
    // Exemplos dentro de caixas recolhidas (ex.: guia de contribuição): só o aspecto.
    if (cifra.closest("details")) {
        marcarEstrutura(cifra);
        return;
    }
    cifra.classList.add("cifra");
    let meiosTons = 0;
    let bloqueio = null;
    let tamanho = Number(preferencia.ler("tum-cifra-tamanho", "2"));
    let velocidade = Number(preferencia.ler("tum-cifra-velocidade", "2"));
    let rolando = false;
    let ultimo = 0;
    let resto = 0;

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
    const valor = (classe) => {
        const o = document.createElement("output");
        o.className = "cifra-barra__valor " + classe;
        o.setAttribute("aria-live", "polite");
        return o;
    };

    // Acordes da música, por cima da cifra
    const lista = document.createElement("div");
    lista.className = "cifra-acordes";
    lista.setAttribute("aria-label", "Acordes desta música");

    // Barra de ferramentas: fica presa ao fundo do ecrã enquanto se lê a cifra
    const barra = document.createElement("div");
    barra.className = "cifra-barra";
    barra.setAttribute("role", "toolbar");
    barra.setAttribute("aria-label", "Ferramentas da cifra");

    const gTom = grupo("Tom");
    const descer = botao(ICONE.menos, "Descer meio tom");
    const tom = valor("cifra-barra__tom");
    const subir = botao(ICONE.mais, "Subir meio tom");
    gTom.append(descer, tom, subir);

    const gLetra = grupo("Tamanho da letra");
    const menor = botao('<span aria-hidden="true">A</span>', "Letra mais pequena", "cifra-barra__a-menor");
    const maior = botao('<span aria-hidden="true">A</span>', "Letra maior", "cifra-barra__a-maior");
    gLetra.append(menor, maior);

    const gRolar = grupo("Rolar automaticamente");
    const rolar = botao(ICONE.rolar, "Rolar automaticamente", "cifra-barra__rolar");
    rolar.setAttribute("aria-pressed", "false");
    const lento = botao(ICONE.menos, "Rolar mais devagar", "cifra-barra__vel");
    const rapido = botao(ICONE.mais, "Rolar mais depressa", "cifra-barra__vel");
    const vel = valor("cifra-barra__vel-valor");
    gRolar.append(rolar, lento, vel, rapido);

    barra.append(gTom, gLetra, gRolar);

    const actualizarTamanho = () => {
        tamanho = Math.min(Math.max(tamanho, 0), TAMANHOS_LETRA.length - 1);
        cifra.style.setProperty("--cifra-tamanho", TAMANHOS_LETRA[tamanho] + "rem");
        requestAnimationFrame(() => afastarAcordes(cifra));
        menor.disabled = tamanho === 0;
        maior.disabled = tamanho === TAMANHOS_LETRA.length - 1;
        preferencia.gravar("tum-cifra-tamanho", String(tamanho));
    };
    const actualizarVelocidade = () => {
        velocidade = Math.min(Math.max(velocidade, 0), VELOCIDADES.length - 1);
        vel.textContent = `${velocidade + 1}/${VELOCIDADES.length}`;
        vel.setAttribute("aria-label", `Velocidade ${velocidade + 1} de ${VELOCIDADES.length}`);
        lento.disabled = velocidade === 0;
        rapido.disabled = velocidade === VELOCIDADES.length - 1;
        preferencia.gravar("tum-cifra-velocidade", String(velocidade));
    };
    const actualizar = () => {
        const fonte = transporCifra(cifra.dataset.fonte, meiosTons);
        cifra.innerHTML = md.render(fonte);
        marcarEstrutura(cifra);
        requestAnimationFrame(() => afastarAcordes(cifra));
        const acordes = acordesDaFonte(fonte);
        lista.innerHTML = "";
        acordes.forEach((a) => {
            const s = document.createElement("span");
            s.textContent = nomeLegivel(a);
            lista.append(s);
        });
        const primeiro = acordes[0] ? nomeLegivel(acordes[0]) : "";
        tom.innerHTML = "";
        tom.append(primeiro);
        if (meiosTons !== 0) {
            const desvio = document.createElement("small");
            desvio.textContent = `${meiosTons > 0 ? "+" : "−"}${Math.abs(meiosTons)}`;
            tom.append(desvio);
        }
        tom.title = meiosTons === 0 ? "Tom original" : `${Math.abs(meiosTons)} ${Math.abs(meiosTons) === 1 ? "meio tom" : "meios tons"} ${meiosTons > 0 ? "acima" : "abaixo"} do original`;
        tom.setAttribute("aria-label", `Tom: ${primeiro}. ${tom.title}`);
        tom.classList.toggle("cifra-barra__tom--mudado", meiosTons !== 0);
    };

    const mudarTom = (delta) => {
        meiosTons = ((meiosTons + delta + 6 + 12) % 12) - 6; // entre −6 e +5
        actualizar();
    };
    descer.addEventListener("click", () => mudarTom(-1));
    subir.addEventListener("click", () => mudarTom(1));
    tom.addEventListener("click", () => {
        meiosTons = 0;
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
    lento.addEventListener("click", () => {
        velocidade--;
        actualizarVelocidade();
    });
    rapido.addEventListener("click", () => {
        velocidade++;
        actualizarVelocidade();
    });

    // Manter o ecrã ligado enquanto se rola (onde o browser deixar)
    const pedirEcra = async () => {
        if (!("wakeLock" in navigator) || bloqueio) return;
        try {
            bloqueio = await navigator.wakeLock.request("screen");
            bloqueio.addEventListener("release", () => (bloqueio = null));
        } catch (e) {
            bloqueio = null;
        }
    };
    const largarEcra = () => {
        if (bloqueio) bloqueio.release();
        bloqueio = null;
    };

    const passo = (agora) => {
        if (!rolando || !cifra.isConnected) return pararRolar();
        if (ultimo) {
            resto += ((agora - ultimo) / 1000) * VELOCIDADES[velocidade];
            const inteiro = Math.floor(resto);
            if (inteiro) {
                window.scrollBy(0, inteiro);
                resto -= inteiro;
            }
            const fim = cifra.getBoundingClientRect().bottom <= window.innerHeight - barra.offsetHeight;
            if (fim) return pararRolar();
        }
        ultimo = agora;
        requestAnimationFrame(passo);
    };
    const comecarRolar = () => {
        rolando = true;
        ultimo = 0;
        resto = 0;
        rolar.innerHTML = ICONE.parar;
        rolar.setAttribute("aria-pressed", "true");
        rolar.setAttribute("aria-label", "Parar de rolar");
        rolar.title = "Parar de rolar";
        barra.classList.add("cifra-barra--rolando");
        pedirEcra();
        requestAnimationFrame(passo);
    };
    function pararRolar() {
        rolando = false;
        rolar.innerHTML = ICONE.rolar;
        rolar.setAttribute("aria-pressed", "false");
        rolar.setAttribute("aria-label", "Rolar automaticamente");
        rolar.title = "Rolar automaticamente";
        barra.classList.remove("cifra-barra--rolando");
        largarEcra();
    }
    rolar.addEventListener("click", () => (rolando ? pararRolar() : comecarRolar()));
    // Quem mexe na página com o dedo ou a roda toma o controlo: o rolamento pára.
    ["wheel", "touchstart", "keydown"].forEach((ev) =>
        window.addEventListener(ev, (e) => {
            if (rolando && !barra.contains(e.target)) pararRolar();
        }, { passive: true })
    );
    document.addEventListener("visibilitychange", () => {
        if (!document.hidden && rolando) pedirEcra();
    });

    let espera = 0;
    window.addEventListener("resize", () => {
        clearTimeout(espera);
        espera = setTimeout(() => cifra.isConnected && afastarAcordes(cifra), 150);
    });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => afastarAcordes(cifra));

    cifra.before(lista);
    cifra.after(barra);
    if ((cifra.dataset.fonte.match(/\n\s*\n/g) || []).length > 24) cifra.classList.add("cifra--longa");
    actualizarTamanho();
    actualizarVelocidade();
    actualizar();
}
