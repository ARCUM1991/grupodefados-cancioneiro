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
    // Mantém-se a grafia da cifra: bemóis ou sustenidos, se o original os usar.
    const escala = /\[[A-G]b/.test(fonte)
        ? NOTAS_BEMOIS
        : /\[[A-G]#/.test(fonte)
          ? NOTAS_SUSTENIDOS
          : NOTAS_COMUNS;
    return fonte.replace(ACORDE, (_, nota, resto, baixo) => {
        // O diagrama de dedos deixa de valer noutro tom: sai.
        const novoBaixo = baixo ? "/" + transporNota(baixo, meiosTons, escala) : "";
        return `[${transporNota(nota, meiosTons, escala)}${resto}${novoBaixo}]`;
    });
}

function barraDaCifra(cifra, md) {
    if (!/\[[A-G]/.test(cifra.dataset.fonte)) return;
    let meiosTons = 0;
    let bloqueio = null;

    const barra = document.createElement("div");
    barra.className = "cifra-barra";
    barra.setAttribute("role", "group");
    barra.setAttribute("aria-label", "Ferramentas da cifra");

    const botao = (texto, titulo) => {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = texto;
        b.title = titulo;
        b.setAttribute("aria-label", titulo);
        return b;
    };
    const descer = botao("−", "Descer meio tom");
    const subir = botao("+", "Subir meio tom");
    const tom = document.createElement("output");
    tom.className = "cifra-barra__tom";
    tom.setAttribute("aria-live", "polite");
    const repor = botao("Tom original", "Voltar ao tom original");
    repor.className = "cifra-barra__texto";

    const actualizar = () => {
        cifra.innerHTML = md.render(transporCifra(cifra.dataset.fonte, meiosTons));
        tom.textContent = meiosTons === 0
            ? "Tom original"
            : `${meiosTons > 0 ? "+" : "−"}${Math.abs(meiosTons)} ${Math.abs(meiosTons) === 1 ? "meio tom" : "meios tons"}`;
        repor.hidden = meiosTons === 0;
    };
    const mudar = (delta) => {
        meiosTons = ((meiosTons + delta + 6 + 12) % 12) - 6; // entre −6 e +5
        actualizar();
    };
    descer.addEventListener("click", () => mudar(-1));
    subir.addEventListener("click", () => mudar(1));
    repor.addEventListener("click", () => { meiosTons = 0; actualizar(); });
    barra.append(descer, tom, subir, repor);

    // Manter o ecrã ligado (para ler a cifra enquanto se toca), onde o browser deixar.
    if ("wakeLock" in navigator) {
        const ecra = botao("Manter o ecrã ligado", "Impedir que o ecrã se apague nesta página");
        ecra.className = "cifra-barra__texto cifra-barra__ecra";
        ecra.setAttribute("aria-pressed", "false");
        const pedir = async () => {
            try {
                bloqueio = await navigator.wakeLock.request("screen");
                ecra.setAttribute("aria-pressed", "true");
                bloqueio.addEventListener("release", () => {
                    if (!document.hidden) ecra.setAttribute("aria-pressed", "false");
                });
            } catch (e) {
                ecra.setAttribute("aria-pressed", "false");
            }
        };
        ecra.addEventListener("click", () => {
            if (ecra.getAttribute("aria-pressed") === "true") {
                bloqueio && bloqueio.release();
                bloqueio = null;
                ecra.setAttribute("aria-pressed", "false");
            } else {
                pedir();
            }
        });
        // O browser liberta o bloqueio quando a página sai de vista: repõe-se ao voltar.
        document.addEventListener("visibilitychange", () => {
            if (!document.hidden && cifra.isConnected && ecra.getAttribute("aria-pressed") === "true") pedir();
        });
        barra.append(ecra);
    }

    cifra.before(barra);
    actualizar();
}
