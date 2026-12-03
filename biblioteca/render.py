"""Geração do conteúdo das páginas a partir do catálogo.

Cada função devolve Markdown com blocos de HTML embutidos, para ser
devolvido por uma macro do MkDocs. Todo o texto vindo do catálogo é
escapado.
"""

from __future__ import annotations

import re
import unicodedata

from dataclasses import dataclass, field
from html import escape

import markdown as _markdown

from .catalogo import CAMPOS_FICHA, Catalogo, Ficheiro, Musica
from .navegacao import sem_acentos
from .nomes import slugificar
from .urls import url_ficheiro, url_pagina

ESTADO_NOME = {
    "repertorio": "Em repertório",
    "arquivo": "Arquivo",
    "labs": "Labs",
    "por-classificar": "Por classificar",
}
CLASSIFICACAO_NOME = {
    "original": "Original",
    "arranjo": "Arranjo",
    "versao": "Versão",
    "terceira-parte": "Terceira parte",
    "lab": "Lab",
    "": "Por classificar",
}
CLASSIFICACAO_PLURAL = {
    "original": "Originais",
    "arranjo": "Arranjos",
    "versao": "Versões",
    "terceira-parte": "Terceira parte",
    "lab": "Lab",
    "": "Por classificar",
}
CLASSIFICACAO_DESCRICAO = {
    "original": "Música e letra da Tuna.",
    "arranjo": "Música de outro autor com letra ou arranjo da Tuna.",
    "versao": "Música de outro artista, tocada pela Tuna.",
    "terceira-parte": "Música de convívio, do cancioneiro da 3.ª parte; não vai a palco.",
    "lab": "Em experiência: ainda não é repertório.",
}
# Só no filtro de Músicas (as músicas sem tipo não levam etiqueta).
DESCRICAO_POR_CLASSIFICAR = "Ainda sem tipo: falta dizer se é original, arranjo, versão ou da 3.ª parte."
FICHA_NOME = {
    "tonalidade": "Tonalidade",
    "tempo": "Tempo",
    "musica": "Música",
    "letra": "Letra",
    "arranjo": "Arranjo",
    "estreia": "Estreia",
}
# Naipes das vozes, pela ordem em que aparecem (do mais agudo ao mais grave).
VOZ_NOME = {
    "alto": "Altos",
    "medio-alto": "Médios altos",
    "medio-baixo": "Médios baixos",
    "baixo": "Baixos",
    "": "Outras vozes",
}
EXT_PDF = {"pdf"}
EXT_AUDIO = {"mp3", "m4a", "aac", "wav", "ogg", "oga", "flac"}
EXT_IMAGEM = {"png", "jpg", "jpeg", "gif", "webp"}
# Só os formatos que os browsers tocam; .avi e afins ficam só para descarregar.
EXT_VIDEO = {"mp4", "m4v", "mov", "webm"}


@dataclass
class Contexto:
    """O que as funções precisam de saber sobre o site."""

    raiz_site: str = ""
    paginas: set[str] = field(default_factory=set)  # caminhos .md que existem


def _aviso(titulo: str, texto: str = "") -> str:
    corpo = f"\n    {texto}" if texto else ""
    return f'\n!!! warning "{titulo}"{corpo}\n'


def _estado(m: Musica) -> str:
    nome = ESTADO_NOME.get(m.estado, m.estado)
    return f'<span class="estado estado--{escape(m.estado)}">{escape(nome)}</span>'


def _classificacao(m: Musica) -> str:
    c = m.classificacao
    nome = CLASSIFICACAO_NOME.get(c, c)
    titulo = CLASSIFICACAO_DESCRICAO.get(c, "")
    attr = f' title="{escape(titulo, quote=True)}"' if titulo else ""
    return f'<span class="estado classificacao--{escape(c or "por-classificar")}"{attr}>{escape(nome)}</span>'


_SO_MAIUSCULAS = re.compile(r"\b[A-ZÀ-Ý]{3,}\b")


def titulo_legivel(titulo: str) -> str:
    """Arruma os títulos que são nomes de ficheiro: 'nem-as-paredes-confesso-3',
    '[BAIXOS] Flor e o Espinho', 'DESEJO Viola 1'. Os outros ficam como estão.
    Os acentos vêm compostos (NFC): os nomes de ficheiro do macOS trazem-nos
    decompostos, e "Médios" deixava de ser igual a "Médios"."""
    t = unicodedata.normalize("NFC", titulo).strip().rstrip(".")
    if " " not in t and re.search(r"[-_]", t):
        t = re.sub(r"[-_]+", " ", t)  # nome de ficheiro com hífenes em vez de espaços
    t = re.sub(r"^\[([^\]]+)\]\s*", lambda m: m.group(1).strip() + " · ", t)
    t = _SO_MAIUSCULAS.sub(lambda m: m.group(0).capitalize(), t)
    t = re.sub(r"\s+", " ", t).strip(" ·")
    return (t[:1].upper() + t[1:]) if t else titulo


_ARTIGO = re.compile(r"^(?:a|o|as|os)\s+", re.I)
_SEPARADORES = re.compile(r"\s*[·\-–—_:,()\[\]]+\s*")
# palavras que, sozinhas, não dizem nada sobre o ficheiro
_ENCHIMENTO = {"part", "tab", "guia", "guias", "geral", "completa", "pauta", "vozes", "voz"}


def _chave(palavra: str) -> str:
    """'Médios' -> 'medio': sem acentos, minúsculas e sem plural, para comparar."""
    k = sem_acentos(palavra).replace(" ", "")
    return k[:-1] if len(k) > 3 and k.endswith("s") else k


def titulo_curto(titulo: str, tirar: list[str] | tuple[str, ...] = (), quando_vazio: str = "") -> str:
    """O título de um ficheiro sem o que já está escrito por cima: o nome da
    música, o do instrumento, o do naipe. "Flor e o Espinho - Bandolim" no
    painel do bandolim de "A Flor e o Espinho" fica vazio, e passa a
    ``quando_vazio`` ("Guia"); "Amor a Portugal bandolim 2" fica "Guia 2".
    Sem ``tirar``, é o título legível de sempre."""
    legivel = titulo_legivel(titulo)
    if not tirar:
        return legivel
    palavras = [p for p in _SEPARADORES.sub(" ", legivel).split() if p]
    chaves = [_chave(p) for p in palavras]
    frases = set()
    for nome in tirar:
        for variante in (nome, _ARTIGO.sub("", nome)):
            ks = tuple(_chave(p) for p in _SEPARADORES.sub(" ", variante).split() if _chave(p))
            if ks:
                frases.add(ks)
                frases.add(("".join(ks),))  # "Contra-baixo" também como "Contrabaixo"
    fora = [False] * len(palavras)
    for frase in sorted(frases, key=len, reverse=True):
        n = len(frase)
        for i in range(len(chaves) - n + 1):
            if not any(fora[i : i + n]) and tuple(chaves[i : i + n]) == frase:
                fora[i : i + n] = [True] * n
    if not any(fora):
        return legivel  # nada repetido: fica como está, com a pontuação
    resto = [p for p, f in zip(palavras, fora) if not f]
    # sem o que se tirou, "part" ou "tab" sozinhos não dizem nada: "Guia 1"
    essencial = [p for p in resto if _chave(p) not in _ENCHIMENTO]
    if all(re.fullmatch(r"\d+", p) for p in essencial):
        if not quando_vazio:
            return legivel
        return f"{quando_vazio} {' '.join(essencial)}".strip()
    texto = " ".join(resto)
    return texto[:1].upper() + texto[1:]


def _item(cat: Catalogo, f: Ficheiro, tirar: list[str] | tuple[str, ...] = (), quando_vazio: str = "") -> str:
    url = escape(url_ficheiro(cat.config, f.caminho), quote=True)
    if quando_vazio == "Guia" and f.extensao in EXT_PDF:
        quando_vazio = "Partitura"  # uma "guia" em PDF é uma pauta: não confundir com o áudio
    elif quando_vazio == "Guia" and f.extensao in EXT_IMAGEM:
        quando_vazio = "Imagem"
    titulo = escape(titulo_curto(f.titulo, tirar, quando_vazio))
    ext = f.extensao
    descarregar = (
        f'<a class="ficheiro__descarregar" href="{url}" download '
        f'title="Descarregar {titulo}">Descarregar{" " + ext.upper() if ext else ""}</a>'
    )
    etiqueta = f'<span class="ficheiro__formato">{escape(ext.upper())}</span>' if ext else ""
    if ext in EXT_PDF:
        return (
            f'<details class="ficheiro ficheiro--pdf"><summary>{titulo}{etiqueta}</summary>'
            f'<div class="leitor-pdf" data-src="{url}" data-titulo="{titulo}"></div>'
            f"<p>{descarregar}</p></details>"
        )
    if ext in EXT_AUDIO:
        return (
            f'<figure class="ficheiro ficheiro--audio"><figcaption>{titulo}</figcaption>'
            f'<audio controls preload="none" controlslist="noremoteplayback" src="{url}"></audio>'
            f"{descarregar}</figure>"
        )
    if ext in EXT_VIDEO:
        return (
            f'<details class="ficheiro ficheiro--video"><summary>{titulo}{etiqueta}</summary>'
            f'<video controls preload="none" playsinline src="{url}"></video>'
            f"<p>{descarregar}</p></details>"
        )
    if ext in EXT_IMAGEM:
        return (
            f'<details class="ficheiro ficheiro--imagem"><summary>{titulo}{etiqueta}</summary>'
            f'<p><img loading="lazy" src="{url}" alt="{titulo}"></p>'
            f"<p>{descarregar}</p></details>"
        )
    return f'<p class="ficheiro ficheiro--outro"><span>{titulo}</span> {descarregar}</p>'


def _itens(
    cat: Catalogo, ficheiros: list[Ficheiro], tirar: list[str] | tuple[str, ...] = (), quando_vazio: str = ""
) -> str:
    return "\n".join(_item(cat, f, tirar, quando_vazio) for f in ficheiros)


def _por_instrumento(cat: Catalogo, ficheiros: list[Ficheiro]) -> list[tuple[str, list[Ficheiro]]]:
    """Agrupa pela ordem de instrumentos.yaml; desconhecidos e sem instrumento no fim."""
    grupos: dict[str, list[Ficheiro]] = {}
    for f in ficheiros:
        grupos.setdefault(f.instrumento or "", []).append(f)
    ordem = [s for s in cat.instrumentos if s in grupos]
    ordem += sorted(s for s in grupos if s and s not in cat.instrumentos)
    if "" in grupos:
        ordem.append("")
    return [(s, grupos[s]) for s in ordem]


def _grupos_de_guias(cat: Catalogo, ficheiros: list[Ficheiro]) -> list[tuple[str, str, list[Ficheiro]]]:
    """(chave, nome, ficheiros) por instrumento; as vozes separadas por naipe.

    A chave serve de âncora (``#guias-<chave>``): ``bandolim``, ``vozes-baixo``…
    """
    grupos: list[tuple[str, str, list[Ficheiro]]] = []
    for instr, fs in _por_instrumento(cat, ficheiros):
        if instr != "vozes":
            grupos.append((instr, cat.instrumentos.get(instr, instr or "Outros"), fs))
            continue
        for voz, nome in VOZ_NOME.items():
            daquela = [f for f in fs if (f.voz or "") == voz]
            if daquela:
                grupos.append((f"vozes-{voz}" if voz else "vozes", nome, daquela))
    return grupos


def _musica(cat: Catalogo, slug: str | None) -> Musica | str:
    if not slug:
        return _aviso(
            "Página sem música associada",
            "Esta macro só funciona em páginas de música, ou com o slug indicado.",
        )
    m = cat.musicas.get(slug)
    if m is None:
        return _aviso(
            "Música em falta no catálogo",
            f"Não existe `catalogo/musicas/{escape(slug)}.yaml`.",
        )
    return m


# ---------------------------------------------------------------- por música


def ficha(cat: Catalogo, slug: str | None) -> str:
    m = _musica(cat, slug)
    if isinstance(m, str):
        return m
    # O tom, o tempo, os créditos (música, letra, arranjo) e a classificação já estão
    # na capa da página. A estreia fica aqui por extenso: a capa só mostra o ano.
    linhas = []
    if m.estado != "por-classificar":
        linhas.append(f"<tr><th>Estado</th><td>{_estado(m)}</td></tr>")
    for campo in CAMPOS_FICHA:
        if campo in ("tonalidade", "tempo", "musica", "letra", "arranjo"):
            continue
        if campo in m.ficha:
            # o valor é Markdown de uma linha (pode ter links): converte-se aqui,
            # porque o Markdown dentro de uma tabela HTML não é processado pelo site
            valor = _markdown.markdown(str(m.ficha[campo])).strip()
            if valor.startswith("<p>") and valor.endswith("</p>") and valor.count("<p>") == 1:
                valor = valor[3:-4]
            linhas.append(f"<tr><th>{FICHA_NOME[campo]}</th><td>{valor}</td></tr>")
    if not linhas:
        return "\n<!--ficha-->\n"  # marca o sítio (a cifra entra antes), sem tabela vazia
    return '\n<table class="ficha">\n' + "\n".join(linhas) + "\n</table>\n"


def material(cat: Catalogo, slug: str | None) -> str:
    m = _musica(cat, slug)
    if isinstance(m, str):
        return m
    seccoes: list[tuple[str, str, str]] = []  # (título, âncora, html)
    notas: list[str] = []
    da_musica = [m.titulo, *m.nomes_alternativos]  # já está no título da página

    por_tipo: dict[str, list[Ficheiro]] = {}
    for f in m.ficheiros:
        por_tipo.setdefault(f.tipo, []).append(f)

    # O que é de um instrumento (guias, e partituras ou tablaturas com instrumento)
    # vai para "Por instrumento" (material_por_instrumento); aqui fica o material geral.
    if por_tipo.get("partitura"):
        gerais = [f for f in por_tipo["partitura"] if not _e_de_um_instrumento(f)]
        if gerais:
            seccoes.append(("Partitura", "partitura", _itens(cat, gerais, da_musica, "Partitura completa")))
    if por_tipo.get("audio"):
        seccoes.append(("Áudio", "audio", _itens(cat, por_tipo["audio"], da_musica, "Gravação")))
    if por_tipo.get("outro"):
        seccoes.append(("Outros ficheiros", "outros-ficheiros", _itens(cat, por_tipo["outro"])))

    if not m.ficheiros:
        notas.append('\n!!! info "Ainda sem material no manual"\n')
    if m.drive:
        itens = "\n".join(f"    - `{d}`" for d in m.drive)
        notas.append(
            '\n??? note "Há mais material na Drive"\n'
            "    Estas pastas da Drive ainda não foram passadas para o manual:\n\n"
            f"{itens}\n"
        )
    if not seccoes and not notas:
        return ""  # só há material de instrumentos: fica todo em "Por instrumento"
    if not seccoes:
        return "\n## Material\n" + "".join(notas)
    if len(seccoes) == 1:
        # um só tipo: "Partitura" em vez de "Material" › "Partitura"
        titulo, ancora, html = seccoes[0]
        return f"\n## {titulo} {{#{ancora}}}\n\n{html}\n" + "".join(notas)
    corpo = "".join(f"\n### {titulo} {{#{ancora}}}\n\n{html}\n" for titulo, ancora, html in seccoes)
    return "\n## Material\n" + corpo + "".join(notas)


def escolha_do_meu_instrumento(cat: Catalogo) -> str:
    """"O instrumento que tocas": escolhe-se uma vez (página inicial e página
    Instrumentos) e fica guardado no telemóvel (biblioteca.js). Nas músicas,
    vem escolhido o material desse instrumento."""
    vozes = "".join(
        f'<option value="vozes-{escape(v)}">{escape(n)}</option>' for v, n in VOZ_NOME.items() if v
    )
    instrumentos = "".join(
        f'<option value="{escape(s)}">{escape(n)}</option>' for s, n in cat.instrumentos.items() if s != "vozes"
    )
    return (
        '<div class="meu-instrumento" id="o-meu-instrumento">'
        '<label class="meu-instrumento__rotulo" for="meu-instrumento-escolha">O instrumento que tocas</label>'
        '<select id="meu-instrumento-escolha" class="meu-instrumento__escolha">'
        '<option value="">Ainda não escolhi</option>'
        f'<optgroup label="Vozes">{vozes}</optgroup>'
        f'<optgroup label="Instrumentos">{instrumentos}</optgroup>'
        "</select>"
        '<p class="meu-instrumento__nota" role="status">Nas músicas, vem escolhido o material deste '
        "instrumento; os outros ficam a um toque. Fica guardado neste telemóvel.</p>"
        "</div>"
    )


# Instrumentos de percussão: a tabela "o que leva" da música vai para o painel
# "percussao"; quem toca cajón ou pandeireta cai lá se a música não tiver o seu.
PERCUSSAO_FAMILIA = ("percussao", "cajon", "pandeiretas")


def _e_de_um_instrumento(f: Ficheiro) -> bool:
    return f.tipo == "guia" or (f.tipo in ("partitura", "tablatura") and bool(f.instrumento))


def material_por_instrumento(cat: Catalogo, slug: str, extras: dict[str, list[tuple[str, str]]] | None = None) -> str:
    """'## Por instrumento': um painel por instrumento (ou naipe das vozes) com o
    que é só dele (guias, tablatura, percussão, partituras desse instrumento).

    O biblioteca.js mostra um painel de cada vez: o do instrumento que a pessoa
    toca (escolhido na página inicial), e os outros a um toque. Sem JS vêem-se
    todos. Cada painel tem id ``guias-<chave>`` (ligações da página Instrumentos).
    As vozes ficam todas no painel "vozes", um naipe por baixo do outro, cada
    um com id ``guias-vozes-<naipe>``.

    ``extras``: blocos que não vêm do catálogo, por chave, como
    ``{"bandolim": [("Tablatura {#tablatura}", markdown)]}``; vêm antes das guias.
    """
    m = cat.musicas.get(slug)
    if m is None:
        return ""
    paineis: dict[str, dict] = {}

    def painel(chave: str, nome: str) -> dict:
        return paineis.setdefault(chave, {"nome": nome, "blocos": []})

    for chave, blocos in (extras or {}).items():
        painel(chave, cat.instrumentos.get(chave, chave))["blocos"].extend(blocos)
    # o nome da música e o do instrumento já estão por cima: saem dos títulos
    da_musica = [m.titulo, *m.nomes_alternativos]
    guias = [f for f in m.ficheiros if f.tipo == "guia"]
    naipes = []
    for chave, nome, fs in _grupos_de_guias(cat, guias):
        if chave == "vozes" or chave.startswith("vozes-"):
            naipes.append((chave, nome, fs))
        else:
            painel(chave, nome)["blocos"].append(("Guias", _itens(cat, fs, [*da_musica, nome], "Guia")))
    if naipes:
        # As vozes num só painel, um naipe por baixo do outro, para se ouvirem
        # todos sem trocar de botão; cada naipe tem a sua âncora (#guias-vozes-baixo).
        # "Outras vozes" fica em #guias-vozes-outras: #guias-vozes é o painel.
        conteudo = "\n\n".join(
            f'### {nome} {{#guias-{"vozes-outras" if chave == "vozes" else chave} .naipe data-naipe="{chave}"}}'
            f"\n\n{_itens(cat, fs, [*da_musica, nome], 'Guia')}"
            for chave, nome, fs in naipes
        )
        painel("vozes", cat.instrumentos.get("vozes", "Vozes"))["blocos"].append(("Guias", conteudo))
    titulos = {"partitura": ("Partituras", "Partitura"), "tablatura": ("Tablaturas", "Tablatura")}
    for tipo, (titulo, um) in titulos.items():
        fs = [f for f in m.ficheiros if f.tipo == tipo and f.instrumento]
        for instr, doinstr in _por_instrumento(cat, fs):
            nome = cat.instrumentos.get(instr, instr)
            painel(instr, nome)["blocos"].append((titulo, _itens(cat, doinstr, [*da_musica, nome], um)))
    if not paineis:
        return ""

    ordem_instr = list(cat.instrumentos)

    def posicao(chave: str) -> tuple:
        return (ordem_instr.index(chave) if chave in ordem_instr else len(ordem_instr), chave)

    chaves = sorted(paineis, key=posicao)
    escolha = ""
    if len(chaves) > 1:
        botoes = "".join(
            f'<button type="button" data-instrumento="{escape(c)}" aria-pressed="{"true" if i == 0 else "false"}">'
            f"{escape(paineis[c]['nome'])}</button>"
            for i, c in enumerate(chaves)
        )
        escolha = (
            '<div class="escolha-instrumento" role="group" '
            f'aria-label="Mostrar o material de">{botoes}</div>\n'
        )
    blocos = []
    for c in chaves:
        do_painel = paineis[c]["blocos"]
        if len(do_painel) == 1:
            # um só tipo de material: o botão já diz o que é, o título ("Guias",
            # "Percussão") só repetia. A âncora fica (#percussao, #tablatura).
            titulo, html = do_painel[0]
            ancora = re.search(r"\{#([\w-]+)\}", titulo)
            marca = f'<span id="{ancora.group(1)}"></span>\n' if ancora else ""
            conteudo = f"\n{marca}\n{html}\n"
        else:
            conteudo = "".join(f"\n### {titulo}\n\n{html}\n" for titulo, html in do_painel)
        blocos.append(
            f'<div class="por-instrumento" id="guias-{escape(c)}" data-instrumento="{escape(c)}" '
            f'data-nome="{escape(paineis[c]["nome"], quote=True)}" markdown>\n{conteudo}\n</div>'
        )
    return "## Por instrumento {#por-instrumento}\n\n" + escolha + "\n" + "\n\n".join(blocos) + "\n"


# ------------------------------------------------------------------- vistas


def _link_musica(m: Musica, ctx: Contexto, ancora: str = "") -> str:
    if m.pagina in ctx.paginas:
        return f'<a href="{escape(url_pagina(ctx.raiz_site, m.pagina) + ancora, quote=True)}">{escape(m.titulo)}</a>'
    return escape(m.titulo)


def _ordenadas(cat: Catalogo) -> list[Musica]:
    return sorted(cat.musicas.values(), key=lambda m: slugificar(m.titulo))


def _instrumentos_na_drive(cat: Catalogo, m: Musica) -> set[str]:
    """Instrumentos com guias desta música ainda por ingerir (GUIAS/<Instr>/...)."""
    encontrados = set()
    for d in m.drive:
        partes = d.split("/")
        if len(partes) >= 2 and partes[0].upper() == "GUIAS":
            slug = slugificar(partes[1])
            if slug in cat.instrumentos:
                encontrados.add(slug)
    return encontrados


def indice_musicas(cat: Catalogo, ctx: Contexto, gravadas: frozenset[str] | set[str] = frozenset()) -> str:
    """A lista das músicas: todas por ordem alfabética, um cartão por música.

    Os botões mostram só um tipo (originais, arranjos, …) e a procura filtra
    pelo nome, no browser (biblioteca.js). Cada cartão diz o tipo e o que a
    música tem (cifra, tablatura, partitura, guias, gravação).
    """
    musicas = _ordenadas(cat)
    grupos: dict[str, list[Musica]] = {c: [] for c in CLASSIFICACAO_NOME}
    for m in musicas:
        grupos.setdefault(m.classificacao, []).append(m)

    def etiquetas(m: Musica) -> str:
        pasta = m.pagina.rsplit("/", 1)[0]
        tipos = {f.tipo for f in m.ficheiros}
        guias = {f.instrumento for f in m.ficheiros if f.tipo == "guia"}
        t = []
        if f"{pasta}/cifra.md" in ctx.paginas:
            t.append('<span class="estante__tem estante__tem--cifra">Cifra</span>')
        if f"{pasta}/tablatura.md" in ctx.paginas:
            t.append('<span class="estante__tem">Tablatura</span>')
        if "partitura" in tipos:
            t.append('<span class="estante__tem">Partitura</span>')
        if guias:
            t.append(f'<span class="estante__tem">{len(guias)} {"guia" if len(guias) == 1 else "guias"}</span>')
        if "audio" in tipos or m.slug in gravadas:
            t.append('<span class="estante__tem">Ouvir</span>')
        return "".join(t) or '<span class="estante__nada">Ainda sem material</span>'

    def cartao(m: Musica) -> str:
        procura = " ".join(slugificar(n).replace("-", " ") for n in [m.titulo, *m.nomes_alternativos])
        tom = str((m.ficha or {}).get("tonalidade") or "")
        tipo = CLASSIFICACAO_NOME.get(m.classificacao, "") if m.classificacao else ""
        corpo = (
            (f'<span class="estante__tipo">{escape(tipo)}</span>' if tipo else "")
            + f'<span class="estante__titulo">{escape(m.titulo)}</span>'
            + (f'<span class="estante__tom">em {escape(tom)}</span>' if tom else "")
            + f'<span class="estante__etiquetas">{etiquetas(m)}</span>'
        )
        attrs = (
            f'class="estante__cartao" data-procura="{escape(procura, quote=True)}" '
            f'data-estado="{m.classificacao or "por-classificar"}"'
        )
        if m.pagina in ctx.paginas:
            url = escape(url_pagina(ctx.raiz_site, m.pagina), quote=True)
            return f'<a {attrs} href="{url}">{corpo}</a>'
        return f"<div {attrs}>{corpo}</div>"

    botoes = []
    for c, lista in grupos.items():
        if not lista:
            continue
        chave = c or "por-classificar"
        titulo = CLASSIFICACAO_PLURAL.get(c, CLASSIFICACAO_NOME.get(c, c))
        desc = CLASSIFICACAO_DESCRICAO.get(c, "") or (DESCRICAO_POR_CLASSIFICAR if not c else "")
        botoes.append(
            f'<button type="button" data-estado="{chave}" aria-pressed="false"'
            + (f' data-descricao="{escape(desc, quote=True)}"' if desc else "")
            + f">{escape(titulo)}<small>{len(lista)}</small></button>"
        )
    filtro = (
        '<div class="filtro-musicas">'
        '<input type="search" class="filtro-musicas__texto" placeholder="Procurar uma música" '
        'aria-label="Procurar uma música" autocomplete="off">'
        '<div class="filtro-musicas__estados" role="group" aria-label="Tipo de música">'
        f'<button type="button" data-estado="" aria-pressed="true">Todas<small>{len(musicas)}</small></button>'
        + "".join(botoes)
        + "</div>"
        # o que quer dizer o tipo escolhido (biblioteca.js); antes só no "title",
        # que no telemóvel não se vê
        '<p class="filtro-musicas__descricao" aria-live="polite" hidden></p>'
        '<p class="filtro-musicas__vazio" hidden>Nenhuma música com esse nome. '
        "Experimenta outra palavra ou apaga o filtro.</p>"
        "</div>"
    )
    # Uma só lista, por ordem alfabética; os botões escondem os outros tipos.
    # Fora do índice de pesquisa: cada música tem a sua página, e aqui o texto
    # dos cartões saía todo colado nos resultados («EspinhoPartitura6 guias…»).
    return (
        f'\n{filtro}\n<div class="estante" data-search-exclude><section class="estante__grupo"><div class="estante__grelha">'
        + "".join(cartao(m) for m in musicas)
        + "</div></section></div>\n"
    )

def por_instrumento(cat: Catalogo, ctx: Contexto) -> str:
    """Para cada instrumento, as músicas com guia; cada ligação abre essa guia.

    As vozes vêm separadas por naipe (baixos, médios baixos, médios altos…).
    """
    blocos = []
    musicas = _ordenadas(cat)

    def lista(ms: list[Musica], ancora: str = "") -> str:
        return ", ".join(_link_musica(m, ctx, ancora) for m in ms) or "—"

    def guias(m: Musica, slug: str) -> list[Ficheiro]:
        return [f for f in m.ficheiros if f.tipo == "guia" and f.instrumento == slug]

    for slug, nome in cat.instrumentos.items():
        no_manual = [m for m in musicas if guias(m, slug)]
        so_drive = [m for m in musicas if m not in no_manual and slug in _instrumentos_na_drive(cat, m)]
        em_falta = [m for m in musicas if m not in no_manual and m not in so_drive]

        if slug == "vozes":
            linhas = []
            for voz, nome_voz in VOZ_NOME.items():
                com = [m for m in no_manual if any((f.voz or "") == voz for f in guias(m, slug))]
                if com:
                    chave = f"vozes-{voz}" if voz else "vozes"
                    linhas.append(
                        f'<p class="instrumento__guias"><strong>{escape(nome_voz)}:</strong> '
                        f'{lista(com, f"#guias-{chave}")}</p>'
                    )
            com_guia = "".join(linhas) or "<p><strong>Com guia no manual:</strong> —</p>"
        else:
            com_guia = (
                f'<p class="instrumento__guias"><strong>Com guia no manual:</strong> '
                f'{lista(no_manual, f"#guias-{slug}")}</p>'
            )
        blocos.append(
            f'<details class="instrumento" data-instrumento="{escape(slug)}"><summary>{escape(nome)} '
            f'<span class="contagem">{len(no_manual)} no manual, {len(so_drive)} só na Drive</span>'
            "</summary>"
            f"{com_guia}"
            f"<p><strong>Com guia só na Drive:</strong> {lista(so_drive)}</p>"
            f"<p><strong>Sem guia:</strong> {lista(em_falta)}</p>"
            "</details>"
        )
    return "\n" + "\n".join(blocos) + "\n"

def estado_biblioteca(cat: Catalogo, ctx: Contexto, sem_letra: list[str] | tuple = ()) -> str:
    musicas = _ordenadas(cat)
    com_material = [m for m in musicas if m.ficheiros]
    pendentes = [m for m in musicas if m.drive]
    total_ficheiros = sum(len(m.ficheiros) for m in musicas) + sum(
        len(c.ficheiros) for c in cat.colecoes.values()
    )
    resumo = (
        f"\n- **{len(musicas)}** músicas no catálogo\n"
        f"- **{len(com_material)}** com material no manual "
        f"({total_ficheiros} ficheiros)\n"
        f"- **{len(pendentes)}** com pastas da Drive ainda por ingerir\n"
    )
    letras = ""
    faltam = [cat.musicas[s] for s in sem_letra if s in cat.musicas]
    if faltam:
        nomes = ", ".join(_link_musica(m, ctx) for m in sorted(faltam, key=lambda m: m.titulo.lower()))
        letras = (
            f"\n## Letras em falta\n\n**{len(faltam)}** músicas ainda não têm a letra no manual "
            "(nem na cifra, nem escrita na página). Em cada uma, «Escrever a letra» abre a página "
            "no GitHub. As instrumentais marcam-se com <code>instrumental: true</code> no ficheiro "
            "da música em <code>catalogo/musicas/</code>, e saem desta lista.\n\n"
            f'<p class="letras-em-falta">{nomes}</p>\n'
        )
    if not pendentes:
        return resumo + letras
    linhas = []
    for m in pendentes:
        pastas = "<br>".join(f"<code>{escape(d)}</code>" for d in m.drive)
        linhas.append(
            f"<tr><td>{_link_musica(m, ctx)}</td><td>{len(m.ficheiros)}</td><td>{pastas}</td></tr>"
        )
    return (
        resumo
        + '\n## Por ingerir\n\n<div class="md-typeset__scrollwrap"><div class="md-typeset__table"><table class="estado-biblioteca">\n<thead><tr><th>Música</th>'
        "<th>Ficheiros no manual</th><th>Pastas na Drive</th></tr></thead>\n<tbody>\n"
        + "\n".join(linhas)
        + "\n</tbody>\n</table></div></div>\n"
        + letras
    )


def colecao(cat: Catalogo, slug: str) -> str:
    c = cat.colecoes.get(slug)
    if c is None:
        return _aviso("Colecção em falta no catálogo", f"`{escape(slug)}` não existe em `catalogo/colecoes.yaml`.")
    if not c.ficheiros:
        return '\n!!! info "Ainda sem material no manual"\n'
    grupos = _por_instrumento(cat, c.ficheiros)
    if len(grupos) == 1 and grupos[0][0] == "":
        return "\n" + _itens(cat, c.ficheiros) + "\n"
    blocos = []
    for instr, fs in grupos:
        nome = cat.instrumentos.get(instr, instr or "Geral")
        blocos.append(f"\n### {nome}\n\n{_itens(cat, fs)}\n")
    return "".join(blocos)
