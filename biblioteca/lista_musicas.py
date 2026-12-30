"""A página Músicas: a estante de quadrados, com procura, tipos e ordenação.

Uma `Entrada` por música (montadas em main.py com os dados do catálogo, da
discografia e dos festivais). As três ordenações («Mais tocadas», «Por tom»,
«A–Z», esta com uma secção por letra e um navegador à direita) vêm construídas na página e só uma se vê: o CSS mostra a de
`html[data-ordem-musicas]`, que um script no <head> põe antes de a página se
desenhar (overrides/main.html), e biblioteca.js trata da procura e dos botões.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape

from .navegacao import sem_acentos
from .catalogo import CLASSIFICACOES
from .render import CLASSIFICACAO_DESCRICAO, CLASSIFICACAO_NOME, CLASSIFICACAO_PLURAL, DESCRICAO_POR_CLASSIFICAR

ORDENS = ("palco", "tom", "az")
_NOME_ORDEM = {"palco": "Mais tocadas", "tom": "Por tom", "az": "A–Z"}
# Os nomes dos tipos são os do resto do site (render.py). Só as músicas sem
# tipo têm aqui um nome próprio: na lista pública não se fala em «classificar».
SEM_TIPO = "Sem tipo"
_TIPOS = [("", "Todas"), *((k, CLASSIFICACAO_PLURAL[k]) for k in CLASSIFICACOES), ("sem", SEM_TIPO)]
_ROTULO = {**{k: CLASSIFICACAO_NOME[k].upper() for k in CLASSIFICACOES}, "": SEM_TIPO.upper()}


@dataclass
class Entrada:
    slug: str
    titulo: str
    nomes: list[str] = field(default_factory=list)
    tipo: str = ""
    tom: str = ""
    palco: int = 0
    ultima: int = 0
    guias: int = 0
    cifra: bool = False
    capa: str = ""
    url: str = ""


def procura(e: Entrada) -> str:
    """O texto em que a procura procura: o nome e os outros nomes, sem acentos (sem repetidos)."""
    return " ".join(dict.fromkeys(sem_acentos(n) for n in [e.titulo, *e.nomes] if sem_acentos(n)))


def meta(e: Entrada) -> str:
    """A linha de baixo do quadrado."""
    if e.palco:
        return f"{e.palco}× em palco · {e.ultima}"
    partes = (["cifra"] if e.cifra else []) + ([f"{e.guias} {'guia' if e.guias == 1 else 'guias'}"] if e.guias else [])
    return " · ".join(partes) or "por preparar"


def _az(e: Entrada) -> str:
    return sem_acentos(e.titulo)


def seccoes(entradas: list[Entrada], ordem: str) -> list[tuple[str, list[Entrada]]]:
    if ordem == "palco":
        foram = sorted((e for e in entradas if e.palco), key=lambda e: (-e.palco, _az(e)))
        nao = sorted((e for e in entradas if not e.palco), key=_az)
        out = [("Já foram a palco", foram), ("Ainda não foram a palco", nao)]
    elif ordem == "tom":
        por: dict[str, list[Entrada]] = {}
        for e in entradas:
            por.setdefault(e.tom, []).append(e)
        tons = sorted((t for t in por if t), key=lambda t: (-len(por[t]), t))
        out = [(f"Em {t}", sorted(por[t], key=_az)) for t in tons]
        if "" in por:
            out.append(("Sem tom nem cifra", sorted(por[""], key=_az)))
    else:
        # uma secção por letra; o que não começa por letra («1 de Dezembro») vai para «#», no fim
        letras: dict[str, list[Entrada]] = {}
        for e in sorted(entradas, key=_az):
            inicial = _az(e)[:1]
            letras.setdefault(inicial.upper() if inicial.isalpha() else "#", []).append(e)
        out = sorted(letras.items(), key=lambda par: (par[0] == "#", par[0]))
    return [(t, es) for t, es in out if es]


def numeros(entradas: list[Entrada]) -> tuple[int, int, int]:
    return len(entradas), sum(1 for e in entradas if e.palco), sum(1 for e in entradas if e.cifra)


def _quadrado(e: Entrada) -> str:
    tipo = e.tipo or "sem"
    attrs = f'class="lista-musicas__quadrado" data-tipo="{tipo}" data-procura="{escape(procura(e), quote=True)}"'
    corpo = (
        (f'<span class="lista-musicas__tom" aria-hidden="true">{escape(e.tom)}</span>' if e.tom else "")
        + f'<span class="lista-musicas__tipo">{_ROTULO.get(e.tipo, _ROTULO[""])}</span>'
        + f'<span class="lista-musicas__nome">{escape(e.titulo)}</span>'
        + f'<span class="lista-musicas__meta">{escape(meta(e))}</span>'
        + (
            f'<img class="lista-musicas__capa sem-lightbox" src="{escape(e.capa, quote=True)}" alt="" width="28" height="28" loading="lazy">'
            if e.capa
            else ""
        )
    )
    if e.url:
        return f'<a {attrs} href="{escape(e.url, quote=True)}">{corpo}</a>'
    return f"<div {attrs}>{corpo}</div>"


def _ancora(letra: str) -> str:
    return f"letra-{letra.lower() if letra != '#' else 'num'}"


def _vista(entradas: list[Entrada], ordem: str) -> str:
    az = ordem == "az"
    partes = []
    grupos = seccoes(entradas, ordem)
    for titulo, es in grupos:
        n = f"{len(es)} {'música' if len(es) == 1 else 'músicas'}"
        ident = f' id="{_ancora(titulo)}"' if az else ""
        nome = (f'Em <span data-nota="{escape(es[0].tom, quote=True)}">{escape(es[0].tom)}</span>'
                if ordem == "tom" and es[0].tom else escape(titulo))
        partes.append(
            f'<section class="lista-musicas__seccao"{ident}><h2>{nome} <small>{n}</small></h2>'
            f'<div class="lista-musicas__grelha">{"".join(_quadrado(e) for e in es)}</div></section>'
        )
    if az and grupos:
        # o navegador rápido, à direita: uma ligação por letra que existe
        partes.append(
            '<nav class="lista-musicas__letras" aria-label="Ir para a letra">'
            + "".join(f'<a href="#{_ancora(t)}">{escape(t)}</a>' for t, _ in grupos)
            + "</nav>"
        )
    return f'<div class="lista-musicas__vista" data-ordem="{ordem}">{"".join(partes)}</div>'


def _caixa(onde: str) -> str:
    atalho = '<kbd aria-hidden="true">/</kbd>' if onde == "faixa" else ""
    exemplo = "Procurar música, sem acentos" if onde == "faixa" else "Procurar música"
    return (
        f'<label class="lista-musicas__procura lista-musicas__procura--{onde}">'
        '<svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg>'
        f'<input type="search" placeholder="{exemplo}" aria-label="Procurar uma música" '
        f'autocomplete="off">{atalho}</label>'
    )


def pagina(entradas: list[Entrada], capas: list[str]) -> str:
    """A página inteira: a faixa (com o título), a barra presa e as três vistas."""
    total, em_palco, com_cifra = numeros(entradas)
    # sem-lightbox: não são fotografias para ampliar (glightbox, mkdocs.yml)
    # o CSS dispõe três capas em leque: ficam as dos três álbuns mais recentes
    leque = "".join(f'<img class="sem-lightbox" src="{escape(c, quote=True)}" alt="">' for c in capas[-3:])
    faixa = (
        '<div class="lista-musicas__faixa">'
        # o título da página vem da navegação (mkdocs.yml): o h1 pode viver aqui dentro
        '<p class="lista-musicas__sobre">Repertório da Tuna</p><h1 class="lista-musicas__titulo">Músicas</h1>'
        f'<span class="lista-musicas__total" aria-hidden="true">{total}</span>'
        + (f'<div class="lista-musicas__leque" aria-hidden="true">{leque}</div>' if capas else "")
        + _caixa("faixa")
        + '<dl class="lista-musicas__numeros">'
        f"<div><dt>No manual</dt><dd>{total}</dd></div>"
        f"<div><dt>Em palco</dt><dd>{em_palco}</dd></div>"
        f"<div><dt>Com cifra</dt><dd>{com_cifra}</dd></div>"
        "</dl></div>"
    )
    ordens = "".join(
        f'<button type="button" data-ordem="{k}" aria-pressed="{"true" if k == "palco" else "false"}">{_NOME_ORDEM[k]}</button>'
        for k in ORDENS
    )
    tipos = []
    for k, nome in _TIPOS:
        n = len(entradas) if k == "" else sum(1 for e in entradas if (e.tipo or "sem") == k)
        if k and not n:  # um tipo sem músicas não leva botão
            continue
        desc = DESCRICAO_POR_CLASSIFICAR if k == "sem" else CLASSIFICACAO_DESCRICAO.get(k, "")
        tipos.append(
            f'<button type="button" data-tipo="{k}" aria-pressed="{"true" if k == "" else "false"}"'
            + (f' data-descricao="{escape(desc, quote=True)}"' if desc else "")
            + ">"
            + ("" if k == "" else '<span class="lista-musicas__cor" aria-hidden="true"></span>')
            + f"{nome}<small>{n}</small></button>"
        )
    barra = (
        '<div class="lista-musicas__barra">'
        + _caixa("barra")
        + f'<div class="lista-musicas__ordens" role="group" aria-label="Ordenar">{ordens}</div>'
        + "</div>"
        # os tipos ficam fora da barra presa: com eles, no telemóvel a barra ocuparia um quinto do ecrã
        + f'<div class="lista-musicas__tipos" role="group" aria-label="Tipo">{"".join(tipos)}</div>'
    )
    return (
        '\n<div class="lista-musicas" data-search-exclude>'
        + faixa
        + barra
        + '<p class="lista-musicas__descricao" aria-live="polite"></p>'
        + '<p class="lista-musicas__resultado md-visually-hidden" role="status"></p>'
        + "".join(_vista(entradas, k) for k in ORDENS)
        + '<p class="lista-musicas__vazio" hidden>Nenhuma música com esse nome. Experimenta outro nome ou escolhe «Todas».</p>'
        + "</div>\n"
    )
