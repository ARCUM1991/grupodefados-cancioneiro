"""O cabeçalho da página de uma música.

De cima para baixo, dentro da faixa vermelha: a classificação em sobrescrito,
o título, os créditos, a gravação (o disco, com o botão de ouvir) e até três
factos (tom, tempo, estreia, vezes em palco…). O tom aparece também em letras
gigantes de contorno, ao fundo.

O título continua a ser o primeiro ``# …`` da página (é daí que o MkDocs tira
o nome da página): o sobrescrito e o tom gigante vão em atributos ``data-`` do
título e são desenhados pelo CSS. O resto da faixa é um bloco HTML de uma só
linha, e a capa acaba sempre em ``<div class="musica-capa__fim"></div>``, que é
por onde ``pagina_musica`` e ``discografia`` lhe encontram o fim.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import escape

import markdown as _markdown

_PRIMEIRO_H1 = re.compile(r"^# (.+)$", re.M)
# um acorde entre parênteses rectos: a fundamental e o resto (até à digitação ou ao baixo)
_ACORDE = re.compile(r"\[([A-G][#b]?)((?:maj|dim|sus|add|aug|m|[0-9°+#b()])*)(?=[\]|/])")
_ANO = re.compile(r"\b(?:1[89]|20)\d\d\b")
_BPM = re.compile(r"(\d{2,3})\s*(?:bpm)?", re.I)

_SOBRESCRITO = {
    "original": "Original da Tuna",
    "arranjo": "Arranjo",
    "versao": "Versão",
    "terceira-parte": "Terceira parte",
    "lab": "Lab",
}
_CREDITOS = [("musica", "música"), ("letra", "letra"), ("arranjo", "arranjo")]


@dataclass
class Gravacao:
    album: str
    ano: int
    faixa: int  # número da faixa no álbum, a contar de 1
    spotify: str  # identificador da faixa
    capa: str = ""  # endereço da capa do álbum no site; sem ela, a capa é desenhada
    audio: str = ""


@dataclass
class DadosCapa:
    classificacao: str = ""
    ficha: dict = field(default_factory=dict)
    tom: str = ""  # já legível: "B♭m"
    rotulo_tom: str = ""  # "Tom" (do catálogo) ou "Cifra em" (o primeiro acorde da cifra)
    gravacao: Gravacao | None = None
    anos_em_palco: list[int] = field(default_factory=list)  # um ano por actuação


def legivel(acorde: str) -> str:
    """'Bbm' → 'B♭m', 'F#m' → 'F♯m'."""
    return re.sub(r"^([A-G])([#b])", lambda m: m.group(1) + ("♯" if m.group(2) == "#" else "♭"), acorde)


def tom_da_cifra(cifra_md: str) -> str:
    """O primeiro acorde da cifra, só com a fundamental e o modo ('Am7/G' → 'Am').

    É um palpite e não o tom verdadeiro (uma música pode começar noutro acorde):
    por isso a capa lhe chama «Cifra em» e não «Tom».
    """
    m = _ACORDE.search(cifra_md)
    if not m:
        return ""
    resto = m.group(2)
    return m.group(1) + ("m" if resto.startswith("m") and not resto.startswith("maj") else "")


def tom(ficha: dict, cifra_md: str | None) -> tuple[str, str]:
    """(tom legível, rótulo): o do catálogo, ou, na falta dele, o da cifra."""
    do_catalogo = str(ficha.get("tonalidade") or "").strip()
    if do_catalogo:
        return legivel(do_catalogo), "Tom"
    da_cifra = tom_da_cifra(cifra_md or "")
    return (legivel(da_cifra), "Cifra em") if da_cifra else ("", "")


def titulo_curto(titulo: str) -> bool:
    """Títulos que aguentam a letra grande a 320 px sem partir nem sair da faixa."""
    return len(titulo) <= 16 and all(len(p) <= 9 for p in titulo.split())


def sobrescrito(classificacao: str) -> str:
    """«Por classificar» é informação de manutenção: não aparece."""
    return _SOBRESCRITO.get(classificacao, "")


def _numa_linha(valor: str) -> str:
    """Markdown de uma linha (pode ter ligações) em HTML, sem o parágrafo de fora."""
    html = _markdown.markdown(valor).strip()
    if html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
        html = html[3:-4]
    return html


def creditos(ficha: dict) -> str:
    """«Música, letra e arranjo: Fulano» ou «Música: X · Letra: Y» ('' sem nenhum)."""
    grupos: list[tuple[list[str], str]] = []
    for campo, rotulo in _CREDITOS:
        valor = str(ficha.get(campo) or "").strip()
        if not valor:
            continue
        for rotulos, v in grupos:
            if v == valor:
                rotulos.append(rotulo)
                break
        else:
            grupos.append(([rotulo], valor))
    if not grupos:
        return ""

    def nomes(rotulos: list[str]) -> str:
        junto = rotulos[0] if len(rotulos) == 1 else ", ".join(rotulos[:-1]) + " e " + rotulos[-1]
        return junto[0].upper() + junto[1:]

    partes = " · ".join(f"{nomes(r)}: {_numa_linha(v)}" for r, v in grupos)
    return f'<p class="musica-capa__creditos">{partes}</p>'


def factos(dados: DadosCapa) -> list[tuple[str, str]]:
    """Até três (tom, estreia, vezes em palco…), por esta ordem e só os que
    existirem; os BPM, quando a ficha os tem, são um quarto, a seguir ao tom."""
    f = dados.ficha or {}
    lista: list[tuple[str, str]] = []
    if dados.tom:
        lista.append((dados.rotulo_tom or "Tom", dados.tom))
    estreia = _ANO.search(str(f.get("estreia") or ""))
    if estreia:
        lista.append(("Estreia", estreia.group(0)))
    anos = dados.anos_em_palco
    if anos:
        lista.append(("Em palco", "1 vez" if len(anos) == 1 else f"{len(anos)} vezes"))
        if not estreia and min(anos) != max(anos):
            lista.append(("Desde", str(min(anos))))
        lista.append(("Última vez", str(max(anos))))
    lista = lista[:3]
    tempo = str(f.get("tempo") or "").strip()
    if tempo:
        bpm = _BPM.fullmatch(tempo)
        # «160bpm» → BPM 160; um andamento por palavras («Allegro») fica como está
        lista.insert(1 if dados.tom else 0, ("BPM", bpm.group(1)) if bpm else ("Tempo", tempo))
    return lista


def _disco(g: Gravacao) -> str:
    if g.audio:
        imagem = f'<img class="musica-capa__disco-capa sem-lightbox" src="{escape(g.capa, quote=True)}" alt="" width="64" height="64">' if g.capa else ''
        return (f'<div class="musica-capa__disco musica-capa__disco--com-capa">{imagem}'
                f'<a href="#audio">Ouvir a gravação</a><span>Faixa {g.faixa} de {escape(g.album)} ({g.ano})</span></div>')
    ident = escape(g.spotify, quote=True)
    if g.capa:
        # a capa verdadeira (guardada no site: nada do Spotify carrega antes do toque)
        abre = (
            f'<div class="musica-capa__disco musica-capa__disco--com-capa" data-search-exclude data-id="{ident}">'
            # sem-lightbox: não é uma fotografia para ampliar (ver glightbox no mkdocs.yml)
            f'<img class="musica-capa__disco-capa sem-lightbox" src="{escape(g.capa, quote=True)}" alt="" width="64" height="64">'
        )
    else:
        # a capa desenhada tem 64 px: o nome do álbum só lá vai se couber (fica sempre na legenda)
        album = escape(g.album, quote=True) if all(len(p) <= 9 for p in g.album.split()) else ""
        abre = f'<div class="musica-capa__disco" data-search-exclude data-id="{ident}" data-album="{album}" data-ano="{g.ano}">'
    return (
        abre
        + f'<a href="https://open.spotify.com/track/{ident}">Ouvir no Spotify</a>'
        + f"<span>Faixa {g.faixa} de {escape(g.album)} ({g.ano})</span></div>"
    )


def _factos_html(lista: list[tuple[str, str]]) -> str:
    if not lista:
        return ""
    itens = "".join(
        (f'<div><dt>Tom estimado</dt><dd><span data-nota="{escape(v)}">{escape(v)}</span></dd></div>'
         if r == "Cifra em" else f"<div><dt>{escape(r)}</dt><dd>{escape(v)}</dd></div>")
        for r, v in lista
    )
    return f'<dl class="musica-capa__factos" data-search-exclude>{itens}</dl>'


def _atributo(valor: str) -> str:
    # dentro de { … } do attr_list: sem aspas nem chavetas
    return re.sub(r'["{}]', "", valor)


def capa(markdown: str, dados: DadosCapa) -> str:
    """Troca o primeiro '# Título' pelo cabeçalho inteiro (sem título, nada muda)."""
    m = _PRIMEIRO_H1.search(markdown)
    if not m:
        return markdown
    titulo = re.sub(r"\s*\{[^}]*\}\s*$", "", m.group(1))
    atributos = [".musica-capa__titulo"]
    if titulo_curto(titulo):
        atributos.append(".musica-capa__titulo--curto")
    sobre = sobrescrito(dados.classificacao)
    if sobre:
        atributos.append(f'data-sobre="{_atributo(sobre)}"')
    if dados.tom:
        atributos.append(f'data-tom="{_atributo(dados.tom)}"')
    resto = (
        creditos(dados.ficha or {})
        + (_disco(dados.gravacao) if dados.gravacao else "")
        + _factos_html(factos(dados))
    )
    bloco = f"# {titulo} {{ {' '.join(atributos)} }}\n\n"
    if resto:
        bloco += f'<div class="musica-capa__resto">{resto}</div>\n'
    bloco += '<div class="musica-capa__fim"></div>\n'
    return markdown[: m.start()] + bloco + markdown[m.end() :]
