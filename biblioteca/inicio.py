"""A montra da página inicial: as músicas e os festivais em dois blocos grandes,
com os números do catálogo e os cartazes mais recentes."""

from __future__ import annotations

from html import escape
from typing import Callable, Optional

from .festivais_dados import Contexto, Festival
from .render import CLASSIFICACAO_PLURAL


def montra(
    musicas_por_classe: dict[str, int],
    festivais: list[Festival],
    ctx: Contexto,
    miniatura: Callable[[Festival], Optional[str]],
) -> str:
    raiz = ctx.raiz.rstrip("/")
    total = sum(musicas_por_classe.values())
    # as classificações com músicas, pela ordem habitual; "por classificar" não é montra
    tipos = "".join(
        f'<li><a href="{raiz}/musicas/#{c}"><strong>{n}</strong> {escape(CLASSIFICACAO_PLURAL[c].lower())}</a></li>'
        for c, n in ((c, musicas_por_classe.get(c, 0)) for c in CLASSIFICACAO_PLURAL if c)
        if n
    )
    musicas = (
        f'<section class="montra__bloco montra__musicas">'
        f'<a class="montra__principal" href="{raiz}/musicas/">'
        f'<span class="montra__numero">{total}</span>'
        '<span class="montra__titulo">músicas</span>'
        '<span class="montra__nota">com cifra, guias de cada naipe, partituras e gravações</span></a>'
        f'<ul class="montra__tipos">{tipos}</ul>'
        "</section>"
    )

    com_cartaz = [(f, miniatura(f)) for f in festivais]
    leque = "".join(
        f'<a href="{escape(ctx.url(f.pagina), quote=True)}" title="{escape(f.nome, quote=True)} ({f.ano})">'
        f'<img class="sem-lightbox" src="{escape(src, quote=True)}" alt="Cartaz: {escape(f.curto, quote=True)} ({f.ano})" '
        'loading="lazy" decoding="async" width="180" height="254"></a>'
        for f, src in [(f, s) for f, s in com_cartaz if s][:5]
    )
    premios = sum(len(f.premios or []) for f in festivais)
    anos = sorted({f.ano for f in festivais})
    festas = (
        '<section class="montra__bloco montra__festivais">'
        f'<div class="montra__leque">{leque}</div>'
        f'<a class="montra__principal" href="{raiz}/actuacoes/festivais/">'
        f'<span class="montra__numero">{len(festivais)}</span>'
        '<span class="montra__titulo">festivais</span>'
        f'<span class="montra__nota">de {anos[0]} a {anos[-1]}, com os cartazes, os alinhamentos e os vídeos</span></a>'
        f'<ul class="montra__tipos"><li><a href="{raiz}/actuacoes/festivais/premios/"><strong>{premios}</strong> prémios no palmarés</a></li></ul>'
        "</section>"
    )
    return f'<div class="montra">{musicas}{festas}</div>'


def cena_da_capa(titulos: list[str]) -> str:
    """O fundo da capa: o foco de luz e seis cordas. Aqui as cordas vão direitas;
    é o biblioteca.js que as põe a vibrar (para quem não pediu menos movimento)."""
    cordas = "".join(f'<path d="M0 {22 + 11 * k}H100"/>' for k in range(6))
    return (
        '<div class="inicio__cena" aria-hidden="true">'
        '<svg class="inicio__cordas" viewBox="0 0 100 100" preserveAspectRatio="none" focusable="false">'
        f"{cordas}</svg></div>"
    )
