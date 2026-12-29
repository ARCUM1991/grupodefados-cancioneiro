"""A montra da página inicial: as músicas e os festivais em dois blocos grandes,
com os números do catálogo e os cartazes mais recentes."""

from __future__ import annotations

import math
from html import escape
from pathlib import Path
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


def _margem() -> str:
    """A margem de baixo da capa: uma onda irregular que se repete a cada 1200
    (o desenho tem duas cópias, para deslizar sem costura)."""
    pontos = []
    for x in range(0, 2401, 30):
        a = 2 * math.pi * x / 1200
        y = 42 + 20 * math.sin(a) + 9 * math.sin(2 * a + 1.3) + 5 * math.sin(3 * a + 0.4)
        pontos.append(f"{x} {y:.1f}")
    return (
        '<svg class="inicio__margem" viewBox="0 0 2400 80" preserveAspectRatio="none" focusable="false">'
        f'<path d="M0 80V{pontos[0].split()[1]}L{"L".join(pontos[1:])}V80Z"/></svg>'
    )


def miniatura(ident: str, raiz: str) -> str:
    return f"{raiz}/_assets/images/capa/{ident}.jpg"


def gerar_miniaturas(site: Path, destaques: list[dict]) -> None:
    """Cria versões leves só para o fundo decorativo, sem tocar nas galerias."""
    from PIL import Image, ImageOps

    pasta = site / "_assets/images"
    (pasta / "capa").mkdir(parents=True, exist_ok=True)
    for foto in destaques:
        ident = foto["id"]
        with Image.open(pasta / "actuacoes" / f"{ident}.jpg") as original:
            # A coluna tem a proporção 5:7 e usa object-fit: cover.
            thumb = ImageOps.fit(original, (360, 504), method=Image.Resampling.LANCZOS)
            thumb.save(site / miniatura(ident, "").lstrip("/"), quality=72, optimize=True)


def cena_da_capa(cartazes: list[str], colunas: int = 6, por_coluna: int = 5) -> str:
    """O fundo da capa: uma parede com os cartazes mais recentes, em colunas (cada
    uma com os cartazes duas vezes, para subir sem costura), e a margem em onda.
    Decorativo: os cartazes, com nome e ligação, estão na página dos festivais."""
    partes = []
    for c in range(colunas):
        lote = cartazes[c * por_coluna : (c + 1) * por_coluna] or cartazes[:por_coluna]
        imagens = "".join(
            f'<img class="sem-lightbox" src="{escape(src, quote=True)}" alt="" loading="lazy" '
            'fetchpriority="low" decoding="async" width="180" height="252">'
            for src in lote * 2
        )
        partes.append(f'<div class="inicio__coluna">{imagens}</div>')
    parede = f'<div class="inicio__parede">{"".join(partes)}</div>' if cartazes else ""
    return f'<div class="inicio__cena" aria-hidden="true">{parede}{_margem()}</div>'
